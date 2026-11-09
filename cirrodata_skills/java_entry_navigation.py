"""Written receiver types in inspected override bodies; not dynamic dispatch."""
import re
import hashlib

from .java_navigation import java_layout
from .java_member_navigation import METHOD, direct_owner, fields, qualified_type
from .java_local_calls import local_bodies


def entry_evidence(text, indexed_type, *, max_methods=8, member_names=(), include_overrides=True):
    if type(max_methods) is not int or not 1 <= max_methods <= 8:
        raise ValueError('entry navigation requires a 1..8 method limit')
    layout = java_layout(text)
    owners = [t for t in layout['types'] if t['name'] == indexed_type]
    if len(owners) != 1:
        return {'methods': [], 'receivers': [], 'parents': [], 'gaps': ['indexed_type_missing_or_ambiguous']}
    owner = owners[0]
    methods, receivers, gaps = [], [], []
    declarations = [m for m in METHOD.finditer(layout['code']) if direct_owner(layout, m.start()) is owner]
    counts = {m[2]: sum(other[2] == m[2] for other in declarations) for m in declarations}
    bodies, local_edges, local_gaps = local_bodies(layout, owner, member_names,
        include_overrides=include_overrides, limit=max_methods)
    gaps.extend(local_gaps)
    for method in bodies:
        opening, end = method['opening'], method['end']
        body = layout['code'][opening + 1:end]
        signature = layout['code'][method['start']:opening]
        methods.append({'symbol': method['symbol'], 'line': text.count('\n', 0, method['symbol_offset']) + 1,
                        'body_start': opening + 1, 'body_end': end,
                        'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
                        'local_depth': method['depth'], 'parent_symbol': method['parent_symbol'],
                        'annotation': 'written_entry_or_local_call_not_resolved_dispatch'})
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
                'receiver': call[1], 'member': call[2], 'source_method': method['symbol'],
                'line': text.count('\n', 0, opening + 1 + call.start(2)) + 1,
                'receiver_binding': 'written_declaration' if names else 'explicit_imported_type',
                'dispatch_verified': False, 'necessary_companion': False})
        for constructed in re.finditer(r'\bnew\s+([A-Z][\w.]*)\s*(?:<[^;{}]{0,128}>)?\s*\(', body):
            target = qualified_type(constructed[1], layout['imports'])
            if target is None or any(t['qualified_name'] == target for t in layout['types']):
                continue
            receivers.append({'target_qualified_name': target, 'target_type': target.rsplit('.', 1)[-1],
                'receiver': constructed[1], 'member': '<init>', 'source_method': method['symbol'],
                'line': text.count('\n', 0, opening + 1 + constructed.start()) + 1,
                'receiver_binding': 'explicit_constructed_imported_type',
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
            'referenced_members': sorted(set(member_names) | {m['symbol'] for m in methods
                if m['local_depth'] == 0 and m['symbol'] != '<init>'}),
            'dispatch_verified': False, 'necessary_companion': False})
    return {'methods': methods, 'receivers': ordered[:16], 'parents': parents,
            'local_calls': local_edges, 'gaps': sorted(set(gaps))}
