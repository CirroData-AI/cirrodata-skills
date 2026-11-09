"""Written receiver types in inspected override bodies; not dynamic dispatch."""
import re
import hashlib

from .java_navigation import java_layout
from .java_member_navigation import METHOD, direct_owner, fields, qualified_type


def entry_evidence(text, indexed_type, *, max_methods=8, member_names=(), include_overrides=True):
    layout = java_layout(text)
    owners = [t for t in layout['types'] if t['name'] == indexed_type]
    if len(owners) != 1:
        return {'methods': [], 'receivers': [], 'parents': [], 'gaps': ['indexed_type_missing_or_ambiguous']}
    owner = owners[0]
    methods, receivers, gaps = [], [], []
    declarations = [m for m in METHOD.finditer(layout['code']) if direct_owner(layout, m.start()) is owner]
    counts = {m[2]: sum(other[2] == m[2] for other in declarations) for m in declarations}
    for method in declarations:
        if direct_owner(layout, method.start()) is not owner:
            continue
        prefix = layout['code'][max(owner['opening'] + 1, method.start() - 128):method.start()]
        override = bool(re.search(r'@Override\s*$', prefix))
        if not (override and include_overrides) and method[2] not in member_names:
            continue
        if counts[method[2]] != 1:
            gaps.append('overloaded_entry_member_not_resolved:' + method[2])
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
                        'body_start': opening + 1, 'body_end': end,
                        'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
                        'annotation': 'written_override_not_resolved_dispatch' if override else
                                      'explicit_referenced_member_not_resolved_dispatch'})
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
            written_type = names[0] if names else call[1]
            target = qualified_type(written_type, layout['imports'])
            # A declared type in the current named package is only a candidate;
            # the target blob must contain this exact qualified declaration.
            # Never guess a wildcard import or a receiver's runtime type.
            package = owner['qualified_name'].removesuffix(owner['local_name']).rstrip('.')
            if (target is None and names and package and written_type.isidentifier()
                    and not layout['imports'].get(written_type)
                    and not re.search(r'\bimport\s+[\w.]+\.\*\s*;', layout['code'])):
                target = package + '.' + written_type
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
    parents = []
    for record in layout['records']:
        if record['kind'] != 'java_inheritance' or record['owner_type'] != owner['qualified_name']:
            continue
        # A call to an explicitly written member is not permission to inspect
        # every lifecycle/serialization override or the entire parent hierarchy.
        if not include_overrides and set(member_names) & set(counts):
            continue
        target = record['target_qualified_name']
        if target is None:
            package = owner['qualified_name'].removesuffix(owner['local_name']).rstrip('.')
            if (package and not layout['imports'].get(record['target_key'])
                    and not re.search(r'\bimport\s+[\w.]+\.\*\s*;', layout['code'])):
                target = package + '.' + record['target_key']
        if target is None:
            gaps.append('declared_parent_qualified_type_unknown:' + record['target_key'])
            continue
        parents.append({'target_qualified_name': target, 'target_type': record['target_key'],
            'line': text.count('\n', 0, record['offset']) + 1,
            'referenced_members': sorted(set(member_names) | {m['symbol'] for m in methods}),
            'dispatch_verified': False, 'necessary_companion': False})
    return {'methods': methods, 'receivers': ordered[:16], 'parents': parents, 'gaps': sorted(set(gaps))}
