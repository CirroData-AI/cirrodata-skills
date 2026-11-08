"""One explicit HTTP target-body hop, never runtime dispatch or value evaluation."""
from __future__ import annotations

import re

from .java_member_navigation import METHOD, direct_owner, fields, qualified_type
from .java_navigation import java_layout

BODY_REFERENCE_LIMIT = 8
CONTINUATION_LIMIT = 32


def body_references(text, member):
    """Read only the exact previously resolved declaration, not other methods."""
    layout = java_layout(text)
    code = layout['code']
    declarations = [m for m in METHOD.finditer(code)
                    if m[2] == member['symbol'] and m.start(2) == member['offset']]
    if len(declarations) != 1:
        return [], False
    method = declarations[0]
    owner = direct_owner(layout, method.start())
    opening = method.end() - 1
    end = layout['ends'].get(opening)
    if not owner or owner['qualified_name'] != member['owner_type'] or end is None:
        return [], False
    body = code[opening + 1:end]
    declared = [(f, o) for f, o in fields(layout) if o is owner]
    references = []

    def emit(kind, at, target, referenced, gap='', **extra):
        references.append({'kind': kind, 'key': member['symbol'].lower(),
            'symbol': member['symbol'], 'offset': member['offset'],
            'owner_type': member['owner_type'], 'referenced_member': referenced,
            'target_key': target.rsplit('.', 1)[-1] if target else '',
            'target_qualified_name': target, 'target_gap': gap,
            'reference_byte_offset': len(text[:at].encode()),
            'reference_line': text.count('\n', 0, at) + 1,
            'body_continuation_depth': 1,
            'link_basis': 'explicit_resolved_method_body_not_runtime_path', **extra})

    for guard in re.finditer(r'\bif\s*\(([^;{}]{1,512}?)\)', body):
        for ref in re.finditer(r'\b([\w.]+)\.(\w+)\b(?!\s*\()', guard[1]):
            target = qualified_type(ref[1], layout['imports'])
            if not target:
                continue
            shadowed = '.' not in ref[1] and bool(re.search(
                r'\b[\w.<>\[\]]+\s+' + re.escape(ref[1]) + r'\b(?=\s*[,)=;])',
                code[method.start():end]))
            emit('java_method_guard_reference', opening + 1 + guard.start(1) + ref.start(2),
                 None if shadowed else target, ref[2], 'shadowed_type_receiver' if shadowed else '',
                 guard_expression=guard[1].strip(), configuration_status='not_evaluated')
    for call in re.finditer(r'(?<![\w.])(this\.)?(\w+)\.(\w+)\s*\(', body):
        named = [(f, o) for f, o in declared if f[2] == call[2]]
        target = (qualified_type(named[0][0][1], layout['imports']) if len(named) == 1 else
                  qualified_type(call[2], layout['imports']) if not named and not call[1] else None)
        if not named and target is None and not call[1]:
            continue
        shadowed = not call[1] and bool(re.search(
            r'\b[\w.<>\[\]]+\s+' + re.escape(call[2]) + r'\b(?=\s*[,)=;])',
            code[method.start():end]))
        emit('java_method_delegation', opening + 1 + call.start(3),
             None if shadowed else target, call[3],
             'shadowed_receiver' if shadowed else 'receiver_type_unknown' if not target else '',
             receiver_kind='declared_field' if named or call[1] else 'explicit_static_type')
    references.sort(key=lambda r: (r['reference_byte_offset'], r['kind']))
    return references[:BODY_REFERENCE_LIMIT], len(references) > BODY_REFERENCE_LIMIT
