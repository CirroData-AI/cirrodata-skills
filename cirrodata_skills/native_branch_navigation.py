"""Lexical navigation from a signed SQL operand to a written BE branch."""
import operator
import re

from .helper_declarations import CPP_METHOD
from .sql_problem_features import SQL_TOKENS, bounded_call_ends, sql_statements
from .switch_native_navigation import NATIVE_TYPE, unambiguous_native_code
from .test_assertion_links import body_at


IDENT = r'[A-Za-z_]\w*'
ASSIGNMENT = re.compile(
    rf'(?m)^[ \t]*(?:(?:const[ \t]+)?(?P<type>{IDENT})[ \t]*[*&]?[ \t]+(?P<local>{IDENT})'
    rf'|std::tie\(\s*(?P<tied>{IDENT})\s*,\s*{IDENT}\s*\))\s*=\s*(?P<value>[^;{{}}]{{1,384}});'
)
SIGNED = re.compile(r'[+-]\s*[1-9][0-9]{0,2}')
SQL_BRANCH_TOKENS = re.compile(SQL_TOKENS.pattern + r'|(?P<quoted_name>`(?:``|[^`])*`)')
COMPARISON = re.compile(rf'(?m)^[ \t]*if\s*\(\s*(?P<left>0|{IDENT})\s*'
                        rf'(?P<op><=|>=|<|>)\s*(?P<right>0|{IDENT})\s*\)\s*\{{')
OPERATORS = {'<': operator.lt, '<=': operator.le, '>': operator.gt, '>=': operator.ge}
# This is Doris's execution-interface slot, shared by all registered executors.
EXECUTION_CALLBACK = 'execute_impl'
SIGNED_FORMAL = re.compile(
    rf'\s*(?:const\s+)?(?:int|signed(?:\s+int)?|short(?:\s+int)?|long(?:\s+long)?(?:\s+int)?'
    rf'|(?:std::)?int(?:8|16|32|64)_t)\s+(?P<name>{IDENT})\s*'
)
SIMPLE_FORMAL = re.compile(rf'\s*{IDENT}(?:::{IDENT})*(?:[ \t]+{IDENT}(?:::{IDENT})*)*'
                           rf'[\s*&]+{IDENT}\s*')


def signed_argument(sql, name):
    """Require one explicit, invariant signed literal across the written SELECT calls."""
    def mask(token):
        whitespace = re.sub(r'[^\n]', ' ', token.group())
        return whitespace if token.lastgroup == 'comment' else 'x' + whitespace[1:]

    code = SQL_BRANCH_TOKENS.sub(mask, sql)
    statements = [line for line in sql_statements(code).split(';') if re.match(r'\s*select\b', line, re.I)]
    code = ';'.join(statements)
    matches = list(re.finditer(rf'(?<![\w.`]){re.escape(name)}\s*\(', code, re.I))
    if not 1 <= len(matches) <= 32:
        return None
    starts = [(name, match.end()) for match in matches]
    ends = bounded_call_ends(code, starts)
    if len(ends) != len(starts):
        return None
    arguments = []
    for _, start in starts:
        depth, begin = 0, start
        parts = []
        for offset in range(start, ends[start]):
            char = code[offset]
            depth += (char == '(') - (char == ')')
            if char == ',' and depth == 0:
                parts.append(code[begin:offset].strip())
                begin = offset + 1
        parts.append(code[begin:ends[start]].strip())
        arguments.append(parts)
    if len({len(parts) for parts in arguments}) != 1:
        return None
    signed = []
    for index, values in enumerate(zip(*arguments)):
        if all(SIGNED.fullmatch(value) for value in values):
            numbers = {int(re.sub(r'\s+', '', value)) for value in values}
            if len(numbers) == 1 and abs(next(iter(numbers))) <= 127:
                signed.append((index, numbers.pop(), len(arguments[0])))
    return signed[0] if len(signed) == 1 else None


def _scope_end(code, offset):
    depth = 0
    for cursor in range(offset - 1, -1, -1):
        if code[cursor] == '{' and depth == 0:
            return body_at(code, cursor) or offset
        depth += (code[cursor] == '}') - (code[cursor] == '{')
    return len(code)


def _writes(method, aliases):
    return re.findall(rf'(?<![\w.>])(?:\+\+|--)\s*(?:{aliases})\b|\b(?:{aliases})\s*'
                      r'(?:[+\-*/%&|^]=|<<=|>>=|=(?!=)|\+\+|--)|'
                      rf'\bstd::tie\s*\(\s*(?:{aliases})\s*,', method)


def _read_argument(method, parameter, index):
    """Follow the written slot through ordinary column extraction and a signed element read."""
    rows = [(m['local'] or m['tied'], ' '.join(m['value'].split()), m.start(), m['type'])
            for m in ASSIGNMENT.finditer(method)]
    slot = (rf'{IDENT}\.get_by_position\(\s*{re.escape(parameter)}\s*'
            rf'\[\s*{index}\s*\]\s*\)\.column')
    slots = [row for row in rows if re.fullmatch(rf'(?:{slot}|unpack_if_const\(\s*{slot}\s*\))', row[1])]
    if len(slots) != 1:
        return None
    source, _, source_offset, _ = slots[0]
    cast = rf'assert_cast<\s*const\s+ColumnInt(?:8|16|32|64|128)\s*\*\s*>\(\s*{source}\.get\(\s*\)\s*\)'
    columns = [row for row in rows if row[2] > source_offset and re.fullmatch(cast, row[1])]
    if len(columns) != 1:
        return None
    column, _, column_offset, _ = columns[0]
    access = rf'{column}\s*->\s*get_element\([^;{{}}]{{1,256}}\)'
    scalars = [row for row in rows if row[2] > column_offset and row[3] in
               {'auto', 'int', 'int8_t', 'int16_t', 'int32_t', 'int64_t'} and re.fullmatch(access, row[1])]
    if len(scalars) != 1:
        return None
    scalar, _, scalar_offset, _ = scalars[0]
    aliases = '|'.join(map(re.escape, (source, column, scalar)))
    declarations = list(re.finditer(
        rf'(?m)^[ \t]*(?:const\s+)?{IDENT}[ \t]*[*&]?[ \t]+({aliases})\s*(?=[=;{{])', method))
    if len(_writes(method, aliases)) != 3 or len(declarations) != 3 or {m[1] for m in declarations} != {source, column, scalar}:
        return None
    local_start = {m[1]: m.start() for m in declarations}
    if not (local_start[source] <= source_offset <= local_start[column] == column_offset
            < local_start[scalar] == scalar_offset):
        return None
    if column_offset >= min(_scope_end(method, local_start[source]), _scope_end(method, source_offset)):
        return None
    if scalar_offset >= _scope_end(method, column_offset):
        return None
    return scalar, scalar_offset, _scope_end(method, scalar_offset)


def _read_formal(method, formal):
    """Require the written value parameter to have no competing local binding."""
    if formal is None:
        return None
    name = formal['name']
    if (_writes(method, name)
            or re.search(rf'\b{IDENT}[ \t]+{name}\s*[;{{=,)]|(?<!&)\&\s*{name}\b', method)):
        return None
    return name, 0, len(method)


def _test_guard(method, guards, variable, value):
    def matches(guard):
        left, right = (value, 0) if guard['left'] == variable else (0, value)
        return OPERATORS[guard['op']](left, right)

    if len(guards) == 1:
        return guards[0], matches(guards[0])
    if len(guards) != 2 or _scope_end(method, guards[0].start()) != _scope_end(method, guards[1].start()):
        return None
    for guard in guards:
        end = body_at(method, guard.end() - 1)
        if end is None or re.match(r'\s*else\b', method[end + 1:]):
            return None
    taken = [guard for guard in guards if matches(guard)]
    return (taken[0], True) if len(taken) == 1 else None


def _direct_members(code, opening, closing, pattern):
    for match in pattern.finditer(code, opening, closing):
        prefix = code[opening:match.start()]
        if prefix.count('{') == prefix.count('}'):
            yield match


def _callback(code, owner, closing):
    name = re.escape(EXECUTION_CALLBACK)
    declarations = list(_direct_members(code, owner.end(), closing, re.compile(rf'\b{name}\s*\(')))
    if len(declarations) != 1:
        return None
    before = declarations[0].start()
    access = list(_direct_members(code, owner.end(), before,
                                  re.compile(r'(?m)^[ \t]*(public|private|protected)\s*:')))
    default_public = bool(re.search(rf'\bstruct\s+{owner["owner"]}\b', owner.group()))
    if not (access[-1][1] == 'public' if access else default_public):
        return None
    return next((m for m in _direct_members(code, owner.end(), closing, CPP_METHOD)
                 if m['name'] == EXECUTION_CALLBACK and m.start('name') == before), None)


def _direct_dispatch_matches(code, owner_name, arity, index):
    """Existing owner-qualified calls must agree with the written callback and slot."""
    owner = re.escape(owner_name)
    calls = list(re.finditer(rf'\b{owner}\s*(?:::\s*|(?:\(\s*\)|\{{\s*\}})\s*\.\s*)'
                             rf'(?P<member>{IDENT})\s*\(', code))
    if not calls:
        return True
    if len(calls) != 1 or calls[0]['member'] != EXECUTION_CALLBACK:
        return False
    call = calls[0]
    arguments = re.match(r'([^();{}]{0,512})\)', code[call.end():])
    if arguments is None:
        return False
    actual = [p.strip() for p in arguments[1].split(',')]
    if len(actual) != arity or not all(re.fullmatch(IDENT, p) for p in actual):
        return False
    wrappers = []
    for match in CPP_METHOD.finditer(code, 0, call.start()):
        end = body_at(code, match.end() - 1)
        if end is not None and call.end() + arguments.end() < end:
            wrappers.append(match)
    if len(wrappers) != 1:
        return False
    header = wrappers[0].group().partition('(')[2].rpartition(')')[0]
    formals = header.split(',')
    if len(formals) != arity or not all(SIMPLE_FORMAL.fullmatch(p) for p in formals):
        return False
    formal = SIGNED_FORMAL.fullmatch(formals[index])
    names = [re.search(rf'{IDENT}$', p.strip()).group() for p in formals]
    return bool(formal and actual == names and _read_formal(code[wrappers[0].end():call.start()], formal))


def native_branch(sql, name, text, registration_offset):
    """Return an exact lexical anchor in already-read bytes, or the caller's normal fallback."""
    selected = signed_argument(sql, name)
    if selected is None:
        return None
    registration = re.match(rf'static\s+constexpr\s+(?:auto|(?:const\s+)?char\s*\*)\s+name\s*='
                            rf'\s*"{re.escape(name)}"\s*;', text[registration_offset:], re.I)
    code = unambiguous_native_code(text)
    if not registration or not code.startswith('static', registration_offset):
        return None
    owners = []
    for owner in NATIVE_TYPE.finditer(code, 0, registration_offset):
        close = body_at(code, owner.end() - 1)
        if close is not None and registration_offset < close:
            prefix = code[owner.end():registration_offset]
            if prefix.count('{') == prefix.count('}'):
                owners.append((owner, close))
    if len(owners) != 1:
        return None
    owner, closing = owners[0]
    index, value, arity = selected
    callback = _callback(code, owner, closing)
    if callback is None:
        return None
    header = callback.group().partition('(')[2]
    parameters, _, suffix = header.rpartition(')')
    slots = re.findall(rf'\bconst\s+ColumnNumbers\s*&\s*({IDENT})\s*(?=,|$)', parameters)
    start, end = callback.end(), body_at(code, callback.end() - 1)
    if end is None or end >= closing:
        return None
    method = code[start:end]
    if len(slots) == 1 and re.search(r'\boverride\b', suffix):
        binding = _read_argument(method, slots[0], index)
    else:
        formals = parameters.split(',')
        if (len(formals) != arity or not all(SIMPLE_FORMAL.fullmatch(item) for item in formals)
                or not _direct_dispatch_matches(code, owner['owner'], arity, index)):
            return None
        binding = _read_formal(method, SIGNED_FORMAL.fullmatch(formals[index]))
    if binding is None:
        return None
    variable, assigned_at, scope_end = binding
    guards = [m for m in COMPARISON.finditer(method, assigned_at, scope_end)
              if {m['left'], m['right']} == {variable, '0'}]
    branch = _test_guard(method, guards, variable, value)
    if branch is None:
        return None
    guard, take_if = branch
    branch_start, branch_opening = guard.start(), guard.end() - 1
    if not take_if:
        close = body_at(method, branch_opening)
        other = re.match(r'\s*(?P<else>else)\s*\{', method[close + 1:]) if close is not None else None
        if other is None:
            return None
        branch_start, branch_opening = close + 1 + other.start('else'), close + other.end()
    branch_close = body_at(method, branch_opening)
    if branch_close is None:
        return None
    offset = text.rfind('\n', 0, start + branch_start) + 1
    return {'offset': len(text[:offset].encode()), 'variable': variable, 'argument_index': index,
            'literal': value, 'arm': 'if' if take_if else 'else', 'line': text.count('\n', 0, offset) + 1,
            'guard_line': text.count('\n', 0, start + guard.start()) + 1,
            'guard': ' '.join((guard['left'], guard['op'], guard['right']))}
