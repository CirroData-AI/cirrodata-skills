"""Written helper arguments and local sinks, not Groovy execution or coverage."""
import hashlib
import re

from .helper_declarations import GROOVY_METHOD, GROOVY_CLOSURE, RESERVED, masked_code
from .sql_assertion_evidence import TOKENS


def written_parameters(signature):
    """Simple fixed metadata formals only; no default/generic/vararg guessing."""
    if '->' in signature:
        raw = signature[signature.find('{') + 1:signature.find('->')]
    elif '(' in signature and ')' in signature:
        raw = signature[signature.find('(') + 1:signature.find(')')]
    else:
        return None
    if not raw.strip():
        return []
    params = []
    for chunk in raw.split(','):
        formal = re.fullmatch(r'\s*(?:(?:String|def|Object|int|boolean|long|double|float)\s+)?([A-Za-z_]\w*)\s*', chunk)
        if not formal or formal[1] in params or len(params) == 16:
            return None
        params.append(formal[1])
    return params


def arguments(text, opening):
    """Balanced bounded arguments with exact source spans; no expression evaluation."""
    if not 0 <= opening < len(text) or text[opening] != '(':
        return None
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    stack, chunks, start = [], [], opening + 1
    for offset in range(start, min(len(code), opening + 8193)):
        char = code[offset]
        if char in '([{':
            stack.append(char)
        elif char in ')]}':
            if char == ')' and not stack:
                if text[start:offset].strip():
                    chunks.append((start, offset))
                elif chunks:
                    return None
                return (chunks, offset) if len(chunks) <= 16 else None
            if not stack or (stack.pop(), char) not in (('(', ')'), ('[', ']'), ('{', '}')):
                return None
        elif char == ',' and not stack:
            if not text[start:offset].strip():
                return None
            chunks.append((start, offset)); start = offset + 1
    return None


def _local_body(text, helper, offset, *, declaration_line=None):
    code = masked_code(text, '.groovy')
    choices = [match for pattern in (GROOVY_METHOD, GROOVY_CLOSURE)
               for match in pattern.finditer(code) if match['name'] == helper
               and match.group().lstrip().split()[0] not in RESERVED]
    if declaration_line is not None:
        choices = [m for m in choices if text.count('\n', 0, m.start('name')) + 1 == declaration_line]
    if len(choices) != 1:
        return {'status': 'local_declaration_missing_or_ambiguous'}
    declaration = choices[0]
    def scope(at):
        stack = []
        for pos, char in enumerate(code[:at]):
            if char == '{': stack.append(pos)
            elif char == '}' and stack: stack.pop()
        return stack
    if declaration_line is None and scope(declaration.start('name')) != scope(offset):
        return {'status': 'local_declaration_scope_mismatch'}
    opening = code.find('{', declaration.start(), declaration.end())
    header = code[declaration.start():declaration.end()]
    if '->' in header:
        raw = code[opening + 1:declaration.end() - 2]
        body_start = declaration.end()
    else:
        raw = header[header.find('(') + 1:header.rfind(')')]
        body_start = opening + 1
    params = written_parameters('def helper(' + raw + ')')
    if params is None:
        return {'status': 'local_parameters_unsupported'}
    depth, end = 1, None
    for pos in range(opening + 1, min(len(code), body_start + 8193)):
        if code[pos] == '{': depth += 1
        elif code[pos] == '}':
            depth -= 1
            if not depth: end = pos; break
    if end is None or end - body_start > 8192:
        return {'status': 'local_body_missing_or_over_budget'}
    body = code[body_start:end]
    branches = [{'kind': match[1], 'line': text.count('\n', 0, body_start + match.start()) + 1}
                for match in re.finditer(r'\b(if|else|switch|case|for|while|try|catch)\b', body)]
    calls, call_spans, assignments = [], [], []
    for match in re.finditer(r'\b((?:order_)?qt_\w+|sql|assertEquals|assertTrue|assertFalse)\s*\(', body):
        parsed = arguments(text, body_start + match.end() - 1)
        if parsed is None:
            continue
        spans, closing = parsed
        start = body_start + match.start()
        calls.append({'symbol': match[1], 'line': text.count('\n', 0, body_start + match.start()) + 1,
                      'byte_offset': len(text[:start].encode()),
                      'argument_parameters': [text[a:b].strip() if text[a:b].strip() in params else None
                                              for a, b in spans],
                      'written_argument_identifiers': [text[a:b].strip() if text[a:b].strip().isidentifier() else None
                                                       for a, b in spans],
                      'branch_execution': 'not_evaluated', 'assertion_semantics': 'not_verified'})
        call_spans.append((start, closing + 1, spans))
        assigned = re.search(r'\b(?:def|Object|String|int|boolean)\s+(\w+)\s*=\s*$', body[:match.start()])
        if assigned:
            assignments.append({'variable': assigned[1], 'call_symbol': match[1],
                'line': calls[-1]['line'], 'source_byte_offset': calls[-1]['byte_offset'],
                'value_flow': 'written_assignment_only_not_verified'})
    for index, (_, _, spans) in enumerate(call_spans):
        nested = []
        for argument_index, (a, b) in enumerate(spans):
            for other, (start, end, _) in enumerate(call_spans):
                if other != index and a <= start < end <= b:
                    nested.append({'argument_index': argument_index, 'symbol': calls[other]['symbol'],
                        'byte_offset': calls[other]['byte_offset'], 'binding': 'syntactic_nesting_not_value_flow'})
        calls[index]['nested_argument_calls'] = nested[:8]
        calls[index]['nested_argument_calls_truncated'] = len(nested) > 8
    uses = []
    for assignment in assignments:
        for call in calls:
            if call['byte_offset'] <= assignment['source_byte_offset']:
                continue
            for argument_index, identifier in enumerate(call['written_argument_identifiers']):
                if identifier == assignment['variable']:
                    uses.append({'variable': identifier, 'assignment_line': assignment['line'],
                        'consumer_symbol': call['symbol'], 'consumer_line': call['line'],
                        'argument_index': argument_index,
                        'binding': 'written_identifier_use_not_scope_reassignment_or_value_flow_proof'})
    return {'status': 'local_written_body_not_assertion_proof', 'parameters': params,
            'declaration_line': text.count('\n', 0, declaration.start('name')) + 1,
            'body_sha256': hashlib.sha256(text[body_start:end].encode()).hexdigest(),
            'calls': calls[:8], 'calls_truncated': len(calls) > 8,
            'written_result_assignments': assignments[:8], 'written_result_assignments_truncated': len(assignments) > 8,
            'written_result_uses': uses[:8], 'written_result_uses_truncated': len(uses) > 8,
            'branches': branches[:8], 'branches_truncated': len(branches) > 8,
            'control_flow': 'not_evaluated', 'golden_binding': False}


def inspected_helper_body(text, helper, declaration_line):
    """Inspect one exact declaration in an already charged UTF-8 fragment.

    The caller binds its blob/excerpt and absolute line. A missing closing body
    never borrows another fragment, a same-name method or a larger read budget.
    Receiver dispatch and argument values remain unproven across files.
    """
    if (not isinstance(helper, str) or not helper.isidentifier()
            or type(declaration_line) is not int or declaration_line < 1):
        raise ValueError('helper body requires an exact symbol and positive line')
    evidence = _local_body(text, helper, 0, declaration_line=declaration_line)
    if evidence.get('status') == 'local_written_body_not_assertion_proof':
        evidence['status'] = 'inspected_written_body_not_assertion_proof'
    return evidence


def complex_helper_queries(text, predicate, *, limit=8):
    """Preserve relevant literals at any argument; never produce static qt queries.

    Cross-file receiver/framework targets remain explicit unresolved names for
    the existing deferred reader. Only a local declaration may carry body facts.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('complex helper clues require a 1..8 limit')
    code = masked_code(text, '.groovy')
    literals = {m.start(): m for m in TOKENS.finditer(text) if m.lastgroup == 'string'}
    rows = []
    for call in re.finditer(r'(?m)^[ \t]*([A-Za-z_]\w*(?:\.[A-Za-z_]\w*){0,2})\s*\(', code):
        words = call[1].split('.')
        closure_call = words[-1] == 'call' and len(words) > 1
        helper = words[-2] if closure_call else words[-1]
        receiver = '.'.join(words[:-2] if closure_call else words[:-1]) or None
        if helper in RESERVED or helper in ('sql', 'assertEquals', 'assertTrue', 'assertFalse') or helper.startswith(('qt_', 'order_qt_')):
            continue
        parsed = arguments(text, call.end() - 1)
        if parsed is None:
            continue
        spans, closing = parsed
        if not re.match(r'[ \t]*;?[ \t]*(?:\r?\n|$|//)', text[closing + 1:]):
            continue
        # Keep the old single bare literal path authoritative for that subset.
        if len(spans) == 1 and receiver is None and not closure_call:
            continue
        evidence, queries = [], []
        for index, (start, end) in enumerate(spans):
            raw = text[start:end].strip()
            at = start + len(text[start:end]) - len(text[start:end].lstrip())
            literal = literals.get(at)
            item = {'index': index, 'expression_sha256': hashlib.sha256(raw.encode()).hexdigest(),
                    'kind': 'identifier' if raw.isidentifier() else 'unevaluated_expression'}
            if literal is not None and literal.end() == at + len(raw):
                quote = raw[:3] if raw.startswith(('"""', "'''")) else raw[:1]
                value = raw[len(quote):-len(quote)]
                item['kind'] = 'literal_string'
                if not ('\\' in value or ('"' in quote and '$' in value)) and len(value) <= 8192 and predicate(value):
                    queries.append((index, value))
            if raw.isidentifier(): item['identifier'] = raw
            evidence.append(item)
        if not queries:
            continue
        local = _local_body(text, helper, call.start(1)) if receiver is None else {'status': 'receiver_framework_not_bound'}
        for index, query in queries:
            rows.append({'helper': helper, 'line': text.count('\n', 0, call.start()) + 1,
                'query_sha256': hashlib.sha256(query.encode()).hexdigest(),
                'status': 'literal_sql_complex_helper_candidate',
                'receiver': receiver, 'invocation_form': 'explicit_call' if closure_call else 'written_method',
                'query_argument_index': index, 'written_argument_count': len(spans),
                'arguments': evidence, 'helper_body_evidence': local,
                'parameter_mapping_status': ('written_position_only_not_flow_proof'
                    if len(local.get('parameters', [])) == len(spans) else 'unresolved'),
                'helper_definition': 'not_bound', 'assertion_semantics': 'not_verified',
                'control_flow': 'not_evaluated', 'golden_binding': False, 'coverage': 'unreviewed',
                'required_test_authority': False})
    return {'candidates': rows[:limit], 'truncated': len(rows) > limit}
