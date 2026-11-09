"""Bounded method-local responsibility clues, not a semantic ownership verdict."""
from __future__ import annotations

import hashlib
import re

from .source_clues import TOKENS
from .sql_problem_features import identifier_parts


def implementation_evidence(text: str, clues: list[dict], features: dict) -> list[dict]:
    code = TOKENS.sub(lambda match: re.sub(r'[^\n]', ' ', match.group()), text)
    lines = code.splitlines(keepends=True)
    records = []
    seen = set()
    for clue in clues:
        if clue['kind'] != 'function_definition' or (clue['term'], clue['line']) in seen:
            continue
        seen.add((clue['term'], clue['line']))
        start = sum(map(len, lines[:clue['line'] - 1]))
        name = re.search(r'\b' + re.escape(clue['term']) + r'\s*\(', code[start:start + 4096])
        if not name:
            continue
        opening = code.find('{', start + name.end(), start + 4096)
        if opening < 0 or ';' in code[start + name.end():opening]:
            continue
        depth = 1
        end = opening + 1
        while end < min(len(code), opening + 8192) and depth:
            depth += (code[end] == '{') - (code[end] == '}')
            end += 1
        if depth:
            records.append({'symbol': clue['term'], 'line': clue['line'], 'status': 'body_deferred_budget'})
            continue
        body = code[opening:end]
        tokens = set()
        for word in re.findall(r'\b[A-Za-z_][A-Za-z0-9_]*\b', body):
            parts = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', word).lower().split('_')
            tokens.update(''.join(parts[i:j]) for i in range(len(parts)) for j in range(i + 1, min(len(parts), i + 3) + 1))
        types = sorted(set(features['conversion_target_types']) & tokens)
        operations = [item['id'] for item in features['operations']
                      if set(item['symbol_tokens']) & identifier_parts(clue['term'])]
        calls = sorted(set(re.findall(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*\(', body)) - {'if', 'for', 'while', 'switch', 'catch'})
        records.append({'symbol': clue['term'], 'line': clue['line'],
                        'end_line': code.count('\n', 0, end) + 1, 'status': 'body_inspected',
                        'body_sha256': hashlib.sha256(text[opening:end].encode()).hexdigest(),
                        'conversion_target_types': types, 'operation_ids': operations,
                        'call_references': calls[:16], 'call_references_truncated': len(calls) > 16,
                        'confidence': 'method_local_text_only'})
    return records[:16]
