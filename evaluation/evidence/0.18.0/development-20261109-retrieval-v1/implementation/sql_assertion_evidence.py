"""Static literal Doris qt evidence; never execute Groovy or certify coverage."""
from __future__ import annotations

from collections import Counter
import hashlib
import re
from pathlib import PurePosixPath

from .sql_problem_features import project_problem

LITERAL = r'"""[\s\S]*?"""|\x27\x27\x27[\s\S]*?\x27\x27\x27|"(?:\\.|[^"\\\n])*"|\x27(?:\\.|[^\x27\\\n])*\x27'
TOKENS = re.compile(r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<string>' + LITERAL
                    + r')|(?P<slashy>\$/[\s\S]*?/\$|(?<=[=~(,])\s*/(?![/*])(?:\\.|[^/\\])*/)'
                    + r'|(?P<qt>\b(?:order_)?qt_[A-Za-z0-9_]+\b)')
MARKER = re.compile(r'^-- !([^\r\n]+?) --\r?$', re.M)


def literal_queries(text: str, *, max_queries: int = 8, predicate=None,
                    prefer_unique: bool = False) -> dict:
    """Only direct, standalone literal calls. Dynamic/escaped SQL is unresolved."""
    tokens = list(TOKENS.finditer(text))
    calls = [token for token in tokens if token.lastgroup == 'qt']
    tags = Counter(re.sub(r'^(?:order_)?qt_', '', call.group()) for call in calls)
    queries = []
    unresolved = 0
    for call in calls:
        prefix = text[text.rfind('\n', 0, call.start()) + 1:call.start()]
        if prefix.strip():
            unresolved += 1
            continue
        start = re.match(r'\s*(\()?\s*', text[call.end():])
        offset = call.end() + start.end()
        literal = re.match(LITERAL, text[offset:])
        if not literal:
            unresolved += 1
            continue
        raw = literal.group()
        quote = raw[:3] if raw.startswith(('"""', "'''")) else raw[0]
        payload = raw[len(quote):-len(quote)]
        end = offset + literal.end()
        tail = text[end:]
        if start.group(1):
            closing = re.match(r'\s*\)', tail)
            if not closing:
                unresolved += 1
                continue
            tail = tail[closing.end():]
        # Reject concatenation, interpolation and all escape decoding, rather than
        # hashing a query that differs from the string the harness will execute.
        if (len(payload) > 8192 or '\\' in payload or ('"' in quote and '$' in payload)
                or not re.match(r'[ \t]*(?:;[ \t]*)?(?:\r?\n|$|//)', tail)):
            unresolved += 1
            continue
        tag = re.sub(r'^(?:order_)?qt_', '', call.group())
        if predicate is not None and not predicate(payload):
            continue
        queries.append({'tag': tag, 'line': text.count('\n', 0, call.start()) + 1,
                        'query': payload, 'query_sha256': hashlib.sha256(payload.encode()).hexdigest(),
                        'tag_unique_in_source': tags[tag] == 1})
    # Selection happens after the bounded source has been scanned and source
    # tag multiplicity counted. Filtering must not make duplicate tags unique.
    if prefer_unique:
        queries.sort(key=lambda query: not query['tag_unique_in_source'])
    return {'queries': queries[:max_queries], 'unresolved_calls': unresolved,
            'queries_truncated': len(queries) > max_queries}


def relevant_query(query: str, features: dict, policy: dict) -> bool:
    candidate = project_problem(query, policy, [])
    calls = set(features['function_calls'])
    operations = {item['id'] for item in features['operations'] if item.get('retrieval_priority', 0) == 0}
    types = (set(features['conversion_target_types']) if any(
        item.get('retrieval_priority', 0) == 0 and item.get('calls')
        and set(item['calls']) & {'cast', 'try_cast', 'convert'}
        for item in features['operations']) else set())
    # Compatibility for older feature projections without a calls field.
    if any('calls' not in item and item.get('retrieval_priority', 0) == 0
           for item in features['operations']):
        types = set(features['conversion_target_types'])
    return bool(calls or operations) and candidate['sql_context'] and (
        calls <= set(candidate['function_calls'])
        and operations <= {item['id'] for item in candidate['operations']}
        and types <= set(candidate['conversion_target_types']))


def golden_path(suite: str) -> str | None:
    path = PurePosixPath(suite)
    if path.parts[:2] != ('regression-test', 'suites') or path.suffix != '.groovy':
        return None
    return str(PurePosixPath('regression-test', 'data', *path.parts[2:]).with_suffix('.out'))


def bind_golden(query: dict, text: str) -> dict:
    markers = list(MARKER.finditer(text))
    matches = [index for index, marker in enumerate(markers) if marker.group(1).strip() == query['tag']]
    if not query['tag_unique_in_source'] or len(matches) > 1:
        return {'status': 'ambiguous_tag'}
    if not matches:
        return {'status': 'tag_missing'}
    index = matches[0]
    marker = markers[index]
    end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
    return {'status': 'bound_static', 'block_line': text.count('\n', 0, marker.start()) + 1,
            'block_sha256': hashlib.sha256(text[marker.start():end].encode()).hexdigest()}
