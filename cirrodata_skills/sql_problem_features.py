"""Conservative SQL feature projection; not a SQL parser or semantic verdict."""
from __future__ import annotations

import re

from .source_clues import SQL_TOKENS

AS_TYPE = re.compile(r"\bAS\s+([A-Za-z][A-Za-z0-9_]*)", re.I)


def identifier_parts(value: str) -> set[str]:
    split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    return {part.lower() for part in re.split(r"[^A-Za-z0-9]+", split) if part}


def project_problem(text: str, policy: dict, raw_terms: list[str]) -> dict:
    masked = SQL_TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)
    sql_context = bool(re.search(r"\b(?:select\b|create\s+table\b|alter\s+table\b|insert\s+into\b|load\s+data\b)", masked, re.I))
    excluded_calls = set(policy["non_function_calls"]) | set(policy["sql_types"])
    calls = []
    call_offsets = []
    for match in re.finditer(r"\b([A-Za-z][A-Za-z0-9_]{0,79})\s*\(", masked):
        name = match.group(1).lower()
        prefix = masked[max(0, match.start() - 40):match.start()]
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
        if not active:
            continue
        for name, start in call_offsets:
            if name not in active:
                continue
            depth = 1
            cursor = start
            while cursor < min(len(masked), start + 4096) and depth:
                char = masked[cursor]
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                if depth == 1:
                    target = AS_TYPE.match(masked, cursor)
                    if target and target.group(1).lower() in policy["sql_types"]:
                        conversion_types.add(target.group(1).lower())
                cursor += 1
        context = [word for word in operation["context_tokens"] if re.search(r"\b" + re.escape(word) + r"\b", masked, re.I)]
        operations.append({"id": operation["id"], "calls": active,
                           "symbol_tokens": operation["symbol_tokens"], "context_tokens": context})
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
            "projection_limits": ["not_a_sql_parser", "AS_target_types_only", "call_scan_limit_4096_chars"],
            "function_calls": named_calls, "operations": operations,
            "conversion_target_types": sorted(conversion_types), "direct_terms": direct,
            "excluded_background_identifiers": sorted(set(raw_terms) - set(direct) - operation_calls),
            "semantic_correctness": "not_evaluated"}
