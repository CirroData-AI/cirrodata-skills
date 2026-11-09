"""Unreviewed literal SQL/expected-error pairs; not golden or test authority."""
import hashlib
import re

from .sql_assertion_evidence import TOKENS, LITERAL


PAIR = re.compile(r'\s*sql\s+(?P<query>' + LITERAL + r')\s*;?\s*exception\s+'
                  r'(?P<message>' + LITERAL + r')\s*;?\s*')


def payload(raw):
    quote = raw[:3] if raw.startswith(('"""', "'''")) else raw[:1]
    value = raw[len(quote):-len(quote)]
    if '\\' in value or ('"' in quote and '$' in value) or len(value) > 8192:
        return None
    return value


def exception_test_clues(text, predicate, *, limit=8):
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('expected-error clues require a 1..8 candidate limit')
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    comments_masked = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                if m.lastgroup == 'comment' else m.group(), text)
    rows = []
    for start in re.finditer(r'(?m)^[ \t]*test\s*\{', code):
        opening = start.end() - 1
        depth, end = 1, opening + 1
        while end < min(len(code), opening + 8192) and depth:
            depth += (code[end] == '{') - (code[end] == '}')
            end += 1
        if depth:
            continue
        pair = PAIR.fullmatch(comments_masked[opening + 1:end - 1])
        if not pair:
            continue
        query, expected = payload(pair['query']), payload(pair['message'])
        if query is None or expected is None or not predicate(query):
            continue
        rows.append({'line': text.count('\n', 0, start.start()) + 1,
            'query_sha256': hashlib.sha256(query.encode()).hexdigest(),
            'expected_exception_sha256': hashlib.sha256(expected.encode()).hexdigest(),
            'block_sha256': hashlib.sha256(text[start.start():end].encode()).hexdigest(),
            'status': 'literal_expected_exception_candidate', 'framework_semantics': 'not_verified',
            'control_flow': 'not_evaluated', 'golden_binding': False,
            'defect_coverage': 'unreviewed', 'required_test_authority': False})
    return {'candidates': rows[:limit], 'truncated': len(rows) > limit}
