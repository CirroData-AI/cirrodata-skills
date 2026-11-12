"""Exact read Groovy body/call evidence, not receiver dispatch or execution."""
import hashlib
import re

from .helper_declarations import masked_code, RESERVED
from .helper_call_evidence import arguments
from .java_written_types import formal_types


def declaration_facts(text, symbol, line):
    if not symbol.isidentifier() or type(line) is not int or line < 1:
        raise ValueError('exact declaration symbol and line required')
    code = masked_code(text, '.groovy')
    candidates = []
    for match in re.finditer(r'(?m)^[ \t]*(?:(?:public|private|protected|static|final|synchronized)\s+)*'
            r'(?:<[^;{}()]{1,256}>\s*)?[A-Za-z_][\w.<>?, \[\]]*?\s+'
            r'(' + re.escape(symbol) + r')\s*\(', code):
        if text.count('\n', 0, match.start(1)) + 1 != line or match.group().lstrip().split()[0] in RESERVED:
            continue
        parsed = arguments(text, match.end() - 1)
        if parsed is None:
            continue
        parameters, closing = parsed
        following = re.match(r'\s*(?:throws\s+[\w., ]+)?\s*\{', code[closing + 1:])
        if following:
            candidates.append((match, parameters, closing + 1 + following.end() - 1))
    if len(candidates) != 1:
        return {'status': 'declaration_missing_or_ambiguous', 'required_test_authority': False}
    match, parameters, opening = candidates[0]
    depth, end = 1, None
    for pos in range(opening + 1, min(len(code), opening + 8193)):
        if code[pos] == '{': depth += 1
        elif code[pos] == '}':
            depth -= 1
            if not depth:
                end = pos
                break
    if end is None:
        return {'status': 'declaration_body_truncated_or_over_budget', 'required_test_authority': False}
    body = code[opening + 1:end]
    calls = []
    for call in re.finditer(r'(?<![\w.$])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*){0,2})\s*\(', body):
        name = call[1].rsplit('.', 1)[-1]
        if name in RESERVED:
            continue
        at = opening + 1 + call.end() - 1
        parsed = arguments(text, at)
        if parsed is None or parsed[1] > end:
            continue
        spans, _ = parsed
        calls.append({'written_name': call[1], 'symbol': name,
            'line': text.count('\n', 0, opening + 1 + call.start()) + 1,
            'argument_count': len(spans),
            'argument_identifiers': [text[a:b].strip() if text[a:b].strip().isidentifier() else None for a, b in spans],
            'argument_sha256': [hashlib.sha256(text[a:b].strip().encode()).hexdigest() for a, b in spans],
            'binding': 'written_call_not_receiver_or_overload_resolution'})
    branches = [{'kind': m[1], 'line': text.count('\n', 0, opening + 1 + m.start()) + 1}
                for m in re.finditer(r'\b(if|else|while|for|switch|catch|throw|return)\b', body)]
    return {'status': 'exact_read_declaration_body', 'symbol': symbol, 'line': line,
        'signature_sha256': hashlib.sha256(text[match.start():opening].encode()).hexdigest(),
        'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
        'formal_parameters': formal_types(text[match.start():opening]),
        'formal_binding': 'fixed_written_types_only_defaults_and_varargs_unresolved',
        'calls': calls[:16], 'calls_truncated': len(calls) > 16,
        'control_branches': branches[:16], 'control_branches_truncated': len(branches) > 16,
        'branch_execution': 'not_verified', 'value_flow': 'not_verified',
        'golden_binding': False, 'required_test_authority': False}
