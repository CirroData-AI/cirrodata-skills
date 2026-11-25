"""Exact read Groovy body/call evidence, not receiver dispatch or execution."""
import hashlib
import re

from .helper_declarations import masked_code, RESERVED
from .helper_call_evidence import arguments
from .java_written_types import formal_types


def _headers(text, code, symbol, line=None):
    for match in re.finditer(r'(?m)^[ \t]*(?:(?:public|private|protected|static|final|synchronized)\s+)*'
            r'(?:<[^;{}()]{1,256}>\s*)?[A-Za-z_][\w.<>?, \[\]]*?\s+'
            r'(' + re.escape(symbol) + r')\s*\(', code):
        if ((line is not None and text.count('\n', 0, match.start(1)) + 1 != line)
                or match.group().lstrip().split()[0] in RESERVED):
            continue
        parsed = arguments(text, match.end() - 1)
        if parsed is None:
            continue
        parameters, closing = parsed
        following = re.match(r'\s*(?:throws\s+[\w., ]+)?\s*\{', code[closing + 1:])
        if following:
            yield match, parameters, closing + 1 + following.end() - 1


def declaration_locations(text, symbol):
    """At most 65 lexical headers in already charged Groovy text; no dispatch."""
    from itertools import islice
    code = masked_code(text, '.groovy')
    return [{'header_start': match.start(), 'symbol_start': match.start(1),
             'formal_parameters': formal_types(text[match.start():opening])}
            for match, _, opening in islice(_headers(text, code, symbol), 65)]


def declaration_facts(text, symbol, line, *, language='.groovy'):
    if not symbol.isidentifier() or type(line) is not int or line < 1:
        raise ValueError('exact declaration symbol and line required')
    if language not in ('.groovy', '.java'):
        raise ValueError('written method facts require Java or Groovy source')
    code = masked_code(text, language)
    candidates = list(_headers(text, code, symbol, line))
    if len(candidates) != 1:
        return {'status': 'declaration_missing_or_ambiguous', 'required_test_authority': False}
    declaration, parameters, opening = candidates[0]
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
    from .written_branch_context import branch_regions, call_context
    regions, branch_gaps = branch_regions(code, opening + 1, end)
    calls = []
    direct = list(re.finditer(r'(?<![\w.$])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*){0,7})\s*\(', body))
    shapes = [(m.start(), m.end(), m[1], False) for m in direct]
    for match in re.finditer(r'\.\s*([A-Za-z_]\w*)\s*\(', body):
        if not any(m.start() <= match.start() < m.end() for m in direct):
            shapes.append((match.start(), match.end(), '.' + match[1], True))
    for call_start, call_end, written_name, fluent in sorted(shapes):
        name = written_name.rsplit('.', 1)[-1]
        if name in RESERVED or name == 'def':
            continue
        at = opening + 1 + call_end - 1
        parsed = arguments(text, at)
        if parsed is None or parsed[1] > end:
            continue
        spans, _ = parsed
        call_at = opening + 1 + call_start
        prefix = code[code.rfind('\n', 0, call_at) + 1:call_at]
        assignment = re.search(r'(?<![\w.])([A-Za-z_]\w*)\s*=\s*$', prefix)
        variable = assignment[1] if assignment else None
        conditions = [r['condition_line'] for r in regions if variable
                      and variable in r.get('condition_identifiers', []) and r['condition_start'] > call_at]
        calls.append({'written_name': written_name, 'symbol': name,
            'line': text.count('\n', 0, opening + 1 + call_start) + 1,
            'argument_count': len(spans),
            'argument_identifiers': [text[a:b].strip() if text[a:b].strip().isidentifier() else None for a, b in spans],
            'argument_sha256': [hashlib.sha256(text[a:b].strip().encode()).hexdigest() for a, b in spans],
            'written_branch_context': call_context(regions, opening + 1 + call_start),
            'written_result_identifier': variable, 'later_condition_lines': sorted(set(conditions))[:4],
            'result_condition_binding': 'written_identifier_only_not_scope_or_runtime_value_flow',
            'receiver_binding': 'fluent_receiver_unresolved' if fluent else 'written_name_only_not_type_resolution',
            'binding': 'written_call_not_receiver_or_overload_resolution'})
    branches = [{'kind': m[1], 'line': text.count('\n', 0, opening + 1 + m.start()) + 1}
                for m in re.finditer(r'\b(if|else|while|for|switch|catch|throw|return)\b', body)]
    return {'status': 'exact_read_declaration_body', 'symbol': symbol, 'line': line,
        'signature_sha256': hashlib.sha256(text[declaration.start():opening].encode()).hexdigest(),
        'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
        'formal_parameters': formal_types(text[declaration.start():opening]),
        'formal_binding': 'fixed_written_types_only_defaults_and_varargs_unresolved',
        'calls': calls[:16], 'calls_truncated': len(calls) > 16,
        'written_name_parts_limit': 8,
        'control_branches': branches[:16], 'control_branches_truncated': len(branches) > 16,
        'written_branch_regions': regions, 'written_branch_gaps': branch_gaps,
        'branch_context_scope': 'braced_if_else_only_other_control_flow_unresolved',
        'branch_execution': 'not_verified', 'value_flow': 'not_verified',
        'golden_binding': False, 'required_test_authority': False}
