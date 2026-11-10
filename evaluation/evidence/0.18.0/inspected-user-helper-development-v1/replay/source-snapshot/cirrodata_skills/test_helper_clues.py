"""Literal SQL handed to a helper is a clue, never an assertion/golden proof."""
import hashlib
import re

from .sql_assertion_evidence import TOKENS


def literal_helper_queries(text, predicate, *, limit=8):
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('helper clues require a 1..8 candidate limit')
    literals = {token.start(): token for token in TOKENS.finditer(text) if token.lastgroup == 'string'}
    comments_masked = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                if m.lastgroup == 'comment' else m.group(), text)
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    rows, forwarded = [], []
    from .helper_assertion_navigation import local_qt_forwarder
    for call in re.finditer(r'(?m)^[ \t]*([A-Za-z_]\w*)\s*\(', code):
        helper = call[1]
        if helper in ('sql', 'assert', 'assertEquals') or helper.startswith(('qt_', 'order_qt_')):
            continue
        literal_start = re.match(r'\s*', comments_masked[call.end():]).end() + call.end()
        literal = literals.get(literal_start)
        if literal is None:
            continue
        raw = literal.group()
        quote = raw[:3] if raw.startswith(('"""', "'''")) else raw[:1]
        query = raw[len(quote):-len(quote)]
        if ('\\' in query or ('"' in quote and '$' in query) or len(query) > 8192
                or not re.match(r'\s*\)[ \t]*;?[ \t]*(?:\r?\n|$|//)', comments_masked[literal.end():])
                or not predicate(query)):
            continue
        origin, sink = (local_qt_forwarder(text, helper, call.start(1)) if len(rows) < limit
                        else ({'status': 'helper_candidate_limit'}, None))
        rows.append({'helper': helper, 'line': text.count('\n', 0, call.start()) + 1,
            'query_sha256': hashlib.sha256(query.encode()).hexdigest(),
            'status': 'literal_sql_helper_candidate', 'helper_definition': 'not_bound',
            'written_argument_count': 1, 'query_argument_index': 0,
            'receiver': None, 'invocation_form': 'written_method',
            'assertion_semantics': 'not_verified', 'control_flow': 'not_evaluated',
            'golden_binding': False, 'coverage': 'unreviewed', 'required_test_authority': False,
            'local_qt_forwarding': origin})
        if sink is not None and len(rows) <= limit:
            forwarded.append({**sink, 'query': query,
                'query_sha256': hashlib.sha256(query.encode()).hexdigest(),
                '_helper_call_line': text.count('\n', 0, call.start()) + 1})
    from .helper_call_evidence import complex_helper_queries
    complex_rows = complex_helper_queries(text, predicate, limit=limit)
    rows.extend(complex_rows['candidates'])
    rows.sort(key=lambda row: (row['line'], row.get('query_argument_index', 0)))
    selected_calls = {(row['query_sha256'], row['line']) for row in rows[:limit]}
    return {'candidates': rows[:limit], 'truncated': len(rows) > limit or complex_rows['truncated'],
            'static_qt_queries': [{key: value for key, value in row.items() if key != '_helper_call_line'}
                for row in forwarded if (row['query_sha256'], row['_helper_call_line']) in selected_calls]}
