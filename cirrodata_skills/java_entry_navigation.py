"""Written receiver types in inspected override bodies; not dynamic dispatch."""
import re

from .java_navigation import java_layout
from .java_member_navigation import METHOD, direct_owner, fields, qualified_type


def entry_evidence(text, indexed_type, *, max_methods=8):
    layout = java_layout(text)
    owners = [t for t in layout['types'] if t['name'] == indexed_type]
    if len(owners) != 1:
        return {'methods': [], 'receivers': [], 'gaps': ['indexed_type_missing_or_ambiguous']}
    owner = owners[0]
    methods, receivers, gaps = [], [], []
    for method in METHOD.finditer(layout['code']):
        if direct_owner(layout, method.start()) is not owner:
            continue
        prefix = layout['code'][max(owner['opening'] + 1, method.start() - 128):method.start()]
        if not re.search(r'@Override\s*$', prefix):
            continue
        if len(methods) == max_methods:
            gaps.append('override_method_limit')
            break
        opening = method.end() - 1
        end = layout['ends'].get(opening)
        if end is None or end - opening > 8192:
            gaps.append('override_body_missing_or_exceeds_8192_chars')
            continue
        body = layout['code'][opening + 1:end]
        signature = layout['code'][method.start():opening]
        methods.append({'symbol': method[2], 'line': text.count('\n', 0, method.start(2)) + 1,
                        'annotation': 'written_override_not_resolved_dispatch'})
        declared = {}
        for match in re.finditer(r'\b([A-Z][\w.]*)\s+(\w+)\s*(?=[,)=;])', signature + '\n' + body):
            declared.setdefault(match[2], []).append(match[1])
        for field, field_owner in fields(layout):
            if field_owner is owner and field[2] not in declared:
                declared[field[2]] = [field[1]]
        for call in re.finditer(r'(?<![\w.])(\w+)\.(\w+)\s*\(', body):
            names = declared.get(call[1], [])
            if len(names) > 1:
                gaps.append('ambiguous_or_shadowed_receiver:' + call[1])
                continue
            target = qualified_type(names[0] if names else call[1], layout['imports'])
            if target is None:
                continue
            receivers.append({'target_qualified_name': target, 'target_type': target.rsplit('.', 1)[-1],
                'receiver': call[1], 'member': call[2], 'source_method': method[2],
                'line': text.count('\n', 0, opening + 1 + call.start(2)) + 1,
                'receiver_binding': 'written_declaration' if names else 'explicit_imported_type',
                'dispatch_verified': False, 'necessary_companion': False})
    unique = {(r['target_qualified_name'], r['member'], r['source_method']): r for r in receivers}
    ordered = sorted(unique.values(), key=lambda r: (r['line'], r['target_qualified_name'], r['member']))
    if len(ordered) > 16:
        gaps.append('typed_receiver_limit')
    return {'methods': methods, 'receivers': ordered[:16], 'gaps': sorted(set(gaps))}
