"""Single local SQL-parameter -> qt sink evidence, not execution or coverage."""
import hashlib
import re

from .helper_declarations import GROOVY_METHOD, GROOVY_CLOSURE, RESERVED, masked_code
from .sql_assertion_evidence import TOKENS


def local_qt_forwarder(text, helper, call_offset):
    """Accept only one local declaration containing exactly a direct qt call.

    No evaluation, receiver dispatch, arbitrary substitution, assertions or
    conditional flow is inferred. Even a bound sink still needs human review.
    """
    code = masked_code(text, '.groovy')
    declarations = [match for pattern in (GROOVY_METHOD, GROOVY_CLOSURE)
                    for match in pattern.finditer(code) if match['name'] == helper
                    and match.group().lstrip().split()[0] not in RESERVED]
    if len(declarations) != 1:
        return {'status': 'local_helper_missing_or_ambiguous'}, None
    declaration = declarations[0]
    def scope_at(position):
        stack = []
        for offset, char in enumerate(code[:position]):
            if char == '{':
                stack.append(offset)
            elif char == '}' and stack:
                stack.pop()
        return stack
    # Equal lexical scope is required; a same-named class method or another
    # closure's local definition cannot bind a bare suite call by spelling.
    if scope_at(declaration.start('name')) != scope_at(call_offset):
        return {'status': 'helper_declaration_and_call_scope_mismatch'}, None
    header = code[declaration.start():declaration.end()]
    closure = '->' in header
    opening = code.find('{', declaration.start(), declaration.end())
    if closure:
        raw_parameter = code[opening + 1:declaration.end() - 2].strip()
        body_start = declaration.end()
    else:
        raw_parameter = header[header.index('(') + 1:header.index(')')].strip()
        body_start = opening + 1
    parameter = re.fullmatch(r'(?:(?:String|def)\s+)?([A-Za-z_]\w*)', raw_parameter)
    if parameter is None:
        return {'status': 'helper_parameter_not_single_simple_name'}, None
    # Strings/comments are masked, so braces cannot be borrowed from literals.
    depth, closing = 1, None
    for offset in range(opening + 1, min(len(code), body_start + 8193)):
        if code[offset] == '{':
            depth += 1
        elif code[offset] == '}':
            depth -= 1
            if depth == 0:
                closing = offset
                break
    if closing is None or closing - body_start > 8192:
        return {'status': 'helper_body_missing_or_over_budget'}, None
    sink = re.fullmatch(r'\s*((?:order_)?qt_[A-Za-z0-9_]+)\s*(?:\(\s*'
                        + re.escape(parameter[1]) + r'\s*\)|\s+'
                        + re.escape(parameter[1]) + r')\s*;?\s*', code[body_start:closing])
    if sink is None:
        return {'status': 'helper_not_single_direct_qt_parameter_forwarder'}, None
    # Count all code references, not just relevant literal calls. An unparsed,
    # dynamic, qualified or repeated invocation prevents a unique golden binding.
    references = len(re.findall(r'\b' + re.escape(helper) + r'\b', code))
    tag = re.sub(r'^(?:order_)?qt_', '', sink[1])
    tags = [re.sub(r'^(?:order_)?qt_', '', token.group()) for token in TOKENS.finditer(text)
            if token.lastgroup == 'qt']
    unique = references == 2 and tags.count(tag) == 1
    origin = {'status': 'single_local_qt_parameter_forwarder',
              'declaration_line': text.count('\n', 0, declaration.start('name')) + 1,
              'sink_line': text.count('\n', 0, body_start + sink.start(1)) + 1,
              'body_sha256': hashlib.sha256(text[body_start:closing].encode()).hexdigest(),
              'parameter': parameter[1], 'tag': tag,
              'tag_unique_after_helper_expansion': unique,
              'control_flow': 'not_evaluated', 'coverage': 'unreviewed',
              'required_test_authority': False}
    return origin, {'tag': tag, 'line': origin['sink_line'], 'tag_unique_in_source': unique}
