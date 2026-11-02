"""Lexical registration anchors shared by repository index and investigation.

These are declarations/navigation candidates, never semantic ownership or edit scope.
"""
from __future__ import annotations

import re
import json
from pathlib import Path
from .index_binding import validate_index, RELATION_SCHEMA, IndexBindingError
from .source_clues import TOKENS


def navigation_keys(problem: str) -> list[str]:
    """Literal input anchors only; no issue-specific paths or root-cause hints."""
    routes = re.findall(r'(/api/(?:[A-Za-z0-9_{}:.-]+/)*[A-Za-z0-9_{}:.-]+)', problem)
    grammar = [''.join(match).lower() for match in re.findall(
        r'\b(CREATE|ALTER|DROP|SHOW|TRUNCATE)\s+(TABLE|DATABASE|VIEW|USER|ROLE|RESOURCE)\b', problem, re.I)]
    return sorted(set(routes + grammar))[:32]


def route_matches(template: str, actual: str) -> bool:
    """Compare explicit route segments; preserve every matching registration."""
    if not template.startswith('/api/') or not actual.startswith('/api/'):
        return False
    left, right = template.split('/'), actual.split('/')
    return len(left) == len(right) and all(
        a == b or (re.fullmatch(r'\{\w+\}|:\w+', a) is not None and bool(b))
        for a, b in zip(left, right))


def extract_anchors(path: str, text: str, blob_id: str, *, complete: bool) -> list[dict]:
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()) if m.lastgroup == 'comment' else m.group(), text)
    records = []
    def emit(kind, key, offset, symbol):
        records.append({'kind': kind, 'key': key if kind == 'http_route' else key.lower(), 'path': path, 'line': code.count('\n', 0, offset)+1,
                        'blob_id': blob_id, 'symbol': symbol, 'confidence': 'lexical', 'source_complete': complete})
    if path.endswith('.java'):
        for m in re.finditer(r'\bscalar\s*\(\s*([\w.]+)\.class\s*,([^)]{1,1000})\)', code):
            for name in re.findall(r'"([a-zA-Z_][\w]*)"', m[2]):
                emit('function_registration', name, m.start(), m[1])
        for m in re.finditer(r'@ExecFunction\s*\(\s*name\s*=\s*"([\w]+)"', code):
            emit('function_fold', m[1], m.start(), m[1])
        for m in re.finditer(r'\bvisit([A-Z]\w*)\s*\(', code):
            emit('grammar_visitor', m[1], m.start(), 'visit'+m[1])
        constants = {m[1]: (m[2], m.start()) for m in re.finditer(r'\bString\s+(\w+)\s*=\s*"([\w.]+)"', code)}
        for m in re.finditer(r'@VarAttr\s*\(\s*name\s*=\s*(\w+)', code):
            if m[1] in constants:
                emit('session_variable', constants[m[1]][0], m.start(), m[1])
    if path.endswith(('.cpp', '.h', '.hpp', '.cc')):
        for m in re.finditer(r'\bstatic\s+constexpr\s+(?:auto|(?:const\s+)?char\s*\*)\s+name\s*=\s*"(\w+)"', code):
            emit('function_execution', m[1], m.start(), m[1])
        for m in re.finditer(r'\bregister_handler\s*\(\s*[^,\n]+,\s*"([^"\n]+)"\s*,\s*([\w.>\-]+)', code):
            emit('http_route', m[1], m.start(), m[2])
    if path.endswith('.g4'):
        for m in re.finditer(r'#\s*(\w+)', code):
            emit('grammar_label', m[1], m.start(), m[1])
    if path.endswith(('.proto', '.thrift')):
        for m in re.finditer(r'\b(?:message|struct|service|enum)\s+(\w+)\s*\{', code):
            emit('protocol_declaration', m[1], m.start(), m[1])
    return sorted(records, key=lambda r: (r['kind'], r['key'], r['line']))


def resolve_anchors(records: list[dict]) -> list[dict]:
    partners = {'function_registration': {'function_fold', 'function_execution'},
                'function_fold': {'function_registration', 'function_execution'},
                'function_execution': {'function_registration', 'function_fold'},
                'grammar_label': {'grammar_visitor'}, 'grammar_visitor': {'grammar_label'}}
    by_key = {}
    for record in records:
        by_key.setdefault(record['key'], []).append(record)
    result = []
    for record in records:
        kinds = partners.get(record['kind'], set())
        targets = [r for r in by_key[record['key']] if r['kind'] in kinds] if kinds else []
        result.append({**record, 'targets': [{'path': r['path'], 'line': r['line'], 'blob_id': r['blob_id'],
                                             'kind': r['kind'], 'symbol': r['symbol']} for r in targets],
                       'resolution': 'lexical_candidates' if targets else 'unresolved',
                       'semantic_resolution': 'not_evaluated'})
    return result


def query_relations(repo: Path, index: Path, baseline: str, keys: list[str]) -> tuple[list[dict], dict]:
    binding = validate_index(repo, index, baseline)
    if binding['schema_version'] != RELATION_SCHEMA:
        raise IndexBindingError('RELATION_INDEX_MISSING: rebuild the shared index with relation extraction')
    path = index / 'relations.jsonl'
    if path.stat().st_size > 33554432:
        raise IndexBindingError('RELATION_INDEX_BUDGET: relation file exceeds 32 MiB')
    wanted = {key if key.startswith('/api/') else key.lower() for key in keys}
    records = [json.loads(line) for line in path.read_text().splitlines() if line]
    hits = []
    for record in records:
        if record['kind'] == 'inspection_gap':
            continue
        exact = sorted(key for key in wanted if key == record['key'])
        routes = sorted(key for key in wanted if record['kind'] == 'http_route' and route_matches(record['key'], key))
        if exact or routes:
            hits.append({**record, 'query_matches': exact or routes,
                         'match_basis': 'exact_anchor' if exact else 'literal_route_template'})
    after = validate_index(repo, index, baseline)
    if after != binding:
        raise IndexBindingError('RELATION_INDEX_DRIFT: index changed during query')
    return hits, {'binding_schema': RELATION_SCHEMA,
                  'relations_sha256': binding['index_files_sha256']['relations.jsonl'],
                  'inspection_gaps': sum(r['kind'] == 'inspection_gap' for r in records)}
