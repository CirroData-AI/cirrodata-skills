"""Conservative SQL feature projection; not a SQL parser or semantic verdict."""
from __future__ import annotations

import re

from .source_clues import SQL_TOKENS

AS_TYPE = re.compile(r"\bAS\s+([A-Za-z][A-Za-z0-9_]*)", re.I)
SQL_START = re.compile(r"\b(?:select\b|create\s+(?:table|user|role)\b|alter\s+table\b|insert\s+into\b|load\s+data\b|grant\b|revoke\b|begin\b|commit\b|rollback\b)", re.I)


def sql_statements(masked: str) -> str:
    """Keep lexical statement spans, excluding leading/trailing metadata prose.

    Tokens have already been masked, so semicolons in strings/comments do not
    terminate a span. This is conservative extraction, not a SQL parser.
    """
    result = list(re.sub(r"[^\n]", " ", masked))
    end = 0
    for start in SQL_START.finditer(masked):
        if start.start() < end:
            continue
        stop = masked.find(';', start.start())
        end = len(masked) if stop < 0 else stop + 1
        result[start.start():end] = masked[start.start():end]
    return ''.join(result)


def identifier_parts(value: str) -> set[str]:
    split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    return {part.lower() for part in re.split(r"[^A-Za-z0-9]+", split) if part}


def project_problem(text: str, policy: dict, raw_terms: list[str], *, sql_text: str | None = None) -> dict:
    masked = SQL_TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)
    source = masked if sql_text is None else SQL_TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), sql_text)
    sql_context = bool(SQL_START.search(source))
    call_source = sql_statements(source) if sql_context else source
    excluded_calls = set(policy["non_function_calls"]) | set(policy["sql_types"])
    calls = []
    call_offsets = []
    for match in re.finditer(r"\b([A-Za-z][A-Za-z0-9_]{0,79})\s*\(", call_source):
        name = match.group(1).lower()
        prefix = call_source[max(0, match.start() - 40):match.start()]
        if name in excluded_calls or re.search(r"\b(?:table|index|key|into|partition)\s*$", prefix, re.I):
            continue
        if name == "hash" and re.search(r"\bdistributed\s+by\s*$", prefix, re.I):
            continue
        if name == "range" and re.search(r"\bpartition\s+by\s*$", prefix, re.I):
            continue
        calls.append(name)
        call_offsets.append((name, match.end()))
    operations = []
    conversion_types = set()
    for operation in policy["operations"]:
        active = sorted(set(calls) & set(operation["sql_calls"]))
        keyword_match = False
        if sql_context and operation.get('sql_keywords_all'):
            for statement in call_source.split(';'):
                words = re.findall(r'\b[A-Za-z_][A-Za-z0-9_]*\b', statement.lower())
                if (set(operation['sql_keywords_all']) <= set(words)
                        and (not operation.get('sql_keywords_any') or set(operation['sql_keywords_any']) & set(words))
                        and words.count('select') >= operation.get('min_selects', 1)):
                    keyword_match = True
                    break
        if not active and not keyword_match:
            continue
        for name, start in call_offsets:
            if name not in active:
                continue
            depth = 1
            cursor = start
            while cursor < min(len(call_source), start + 4096) and depth:
                char = call_source[cursor]
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                if depth == 1:
                    target = AS_TYPE.match(call_source, cursor)
                    if target and target.group(1).lower() in policy["sql_types"]:
                        conversion_types.add(target.group(1).lower())
                cursor += 1
        context = [word for word in operation["context_tokens"] if re.search(r"\b" + re.escape(word) + r"\b", masked, re.I)]
        projected = {"id": operation["id"], "calls": active,
                     "symbol_tokens": operation["symbol_tokens"], "context_tokens": context}
        projected['retrieval_context_tokens'] = operation['context_tokens']
        if operation.get('require_all_symbols'):
            projected['require_all_symbols'] = True
        operations.append(projected)
    operation_calls = {call for operation in operations for call in operation["calls"]}
    named_calls = sorted(set(calls) - operation_calls)
    sql_context = sql_context or bool(operations)
    if sql_context:
        symbols = [term for term in raw_terms if term[0].isupper() and any(char.islower() for char in term)
                   and sum(char.isupper() for char in term) >= 2
                   and re.search(r"\b" + re.escape(term) + r"\b", masked)]
        direct = sorted(set(symbols + named_calls), key=lambda value: (value.lower(), value))
    else:
        direct = sorted({term for term in raw_terms if term.lower() not in operation_calls}, key=lambda value: (value.lower(), value))
    return {"projection": "conservative_sql_features", "sql_context": sql_context,
            "projection_limits": ["not_a_sql_parser", "statement_spans_not_full_grammar", "AS_target_types_only", "call_scan_limit_4096_chars"],
            "function_calls": named_calls, "operations": operations,
            "conversion_target_types": sorted(conversion_types), "direct_terms": direct,
            "excluded_background_identifiers": sorted(set(raw_terms) - set(direct) - operation_calls),
            "semantic_correctness": "not_evaluated"}
