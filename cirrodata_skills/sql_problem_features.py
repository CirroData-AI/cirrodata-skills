"""Conservative SQL feature projection; not a SQL parser or semantic verdict."""
from __future__ import annotations

import re

from .source_clues import SQL_TOKENS

AS_TYPE = re.compile(r"\bAS\s+([A-Za-z][A-Za-z0-9_]*)", re.I)
SQL_START = re.compile(r"\b(?:select\b|create\s+(?:table|user|role)\b|alter\s+table\b|insert\s+into\b|load\s+data\b|grant\b|revoke\b|begin\b|commit\b|rollback\b)", re.I)
OBJECT_DECLARATION = re.compile(
    r'\b(?:create\s+(?:or\s+replace\s+)?(?:table|dictionary|view|index)\s+'
    r'(?:if\s+not\s+exists\s+)?|insert\s+into\s+)'
    r'(?P<name>`?\w+`?(?:\s*\.\s*`?\w+`?){0,2})\s*\(', re.I)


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


def bounded_call_ends(source: str, offsets: list[tuple[str, int]]) -> dict[int, int]:
    """Balanced lexical spans only; an incomplete/oversize call stays unknown."""
    ends = {}
    for _, start in offsets:
        depth = 1
        for cursor in range(start, min(len(source), start + 4096)):
            depth += (source[cursor] == '(') - (source[cursor] == ')')
            if depth == 0:
                ends[start] = cursor
                break
    return ends


def project_problem(text: str, policy: dict, raw_terms: list[str], *, sql_text: str | None = None,
                    focus_text: str | None = None) -> dict:
    masked = SQL_TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)
    source = masked if sql_text is None else SQL_TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), sql_text)
    sql_context = bool(SQL_START.search(source))
    call_source = sql_statements(source) if sql_context else source
    excluded_calls = set(policy["non_function_calls"]) | set(policy["sql_types"])
    calls = []
    call_offsets = []
    object_spans = [match.span('name') for match in OBJECT_DECLARATION.finditer(call_source)]
    for match in re.finditer(r"\b([A-Za-z][A-Za-z0-9_]{0,79})\s*\(", call_source):
        name = match.group(1).lower()
        # A schema-qualified object followed by its column list is not a scalar
        # function, including IF NOT EXISTS forms. Do not suppress the same
        # spelling in SELECT or a table-valued function in FROM.
        if any(start <= match.start(1) < end for start, end in object_spans):
            continue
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
    focus = identifier_parts(focus_text or '')
    focus |= {token[:-1] for token in focus if len(token) > 4 and token.endswith('s')}
    for operation in policy["operations"]:
        active = sorted(set(calls) & set(operation["sql_calls"]))
        keyword_match = False
        statement_kinds = set()
        for statement in call_source.split(';'):
            words = re.findall(r'\b[A-Za-z_][A-Za-z0-9_]*\b', statement.lower())
            keyword_hit = (sql_context and operation.get('sql_keywords_all')
                          and set(operation['sql_keywords_all']) <= set(words)
                        and (not operation.get('sql_keywords_any') or set(operation['sql_keywords_any']) & set(words))
                          and words.count('select') >= operation.get('min_selects', 1))
            call_hit = any(re.search(r'\b' + re.escape(name) + r'\s*\(', statement, re.I) for name in active)
            if keyword_hit or call_hit:
                keyword_match = keyword_match or bool(keyword_hit)
                if words:
                    statement_kinds.add(words[0])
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
        projected['statement_kinds'] = sorted(statement_kinds)
        symbol_focus = (set(operation['symbol_tokens']) <= focus if operation.get('require_all_symbols')
                        else bool(focus & set(operation['symbol_tokens'])))
        projected['description_focus_match'] = bool(symbol_focus or focus & set(
            operation['context_tokens'] + operation['sql_calls']))
        projected['retrieval_priority'] = 0
        if operation.get('require_all_symbols'):
            projected['require_all_symbols'] = True
        operations.append(projected)
    # A CREATE statement may only prepare a later failing query. Demote, never
    # discard, its operation only when a distinct non-CREATE operation is
    # explicitly supported by the frozen description and CREATE is not.
    # This is a lexical priority hint, not a conclusion about responsibility.
    focused_non_create = any(row['description_focus_match'] and
        set(row['statement_kinds']) - {'create'} for row in operations)
    call_ends = bounded_call_ends(call_source, call_offsets)
    for row in operations:
        if focused_non_create and row['statement_kinds'] == ['create'] and not row['description_focus_match']:
            row['retrieval_priority'] = 1
            row['statement_role_hint'] = 'possible_setup_retained_not_excluded'
        # A conversion inside a distinct function's arguments is still evidence,
        # but is not by itself a reason to inspect thousands of conversion
        # implementations before that function. Never demote a top-level call,
        # an incomplete span, or a description explicitly focused on conversion.
        occurrences = [(name, start) for name, start in call_offsets if name in row['calls']]
        parents = []
        for _, start in occurrences:
            enclosing = [(name, opening) for name, opening in call_offsets
                         if name not in row['calls'] and opening < start
                         and start in call_ends and call_ends.get(opening, -1) > call_ends[start]]
            if not enclosing:
                break
            parents.append(max(enclosing, key=lambda item: item[1])[0])
        if occurrences and len(parents) == len(occurrences) and not row['description_focus_match']:
            row['retrieval_priority'] = 1
            row['statement_role_hint'] = 'possible_argument_operation_retained_not_excluded'
            row['argument_parent_calls'] = sorted(set(parents))
    operations.sort(key=lambda row: row['retrieval_priority'])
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
            "description_name_hints": sorted(set(re.findall(
                r'\b(?:[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)+|[A-Z]{2,}[A-Z0-9]*|[A-Z][a-z]+(?:[A-Z][A-Za-z0-9]*)+)\b',
                focus_text or '')))[:16],
            "observed_route": bool(re.search(r'(?<![\w])/[A-Za-z_][A-Za-z0-9_/-]*(?:[?\s]|$)', focus_text or '')),
            "statement_heads": [list(match.groups()) for match in re.finditer(
                r'(?:\A|;)\s*(show|explain|create|alter|drop)\s+([a-z_][a-z0-9_]*)\b',
                source.lower())][:16],
            "conversion_target_types": sorted(conversion_types), "direct_terms": direct,
            "excluded_background_identifiers": sorted(set(raw_terms) - set(direct) - operation_calls),
            "semantic_correctness": "not_evaluated"}
