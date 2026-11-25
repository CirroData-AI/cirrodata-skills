"""Written receiver types in inspected override bodies; not dynamic dispatch."""
import re
import hashlib

from .java_navigation import java_layout
from .java_member_navigation import METHOD, direct_owner, fields, qualified_type
from .java_local_calls import local_bodies
from .java_call_arity import argument_count
from .java_written_types import formal_types


def entry_evidence(text, indexed_type, *, max_methods=8, member_names=(), include_overrides=True,
                   override_focus_terms=(), returned_member_requests=None, member_arities=None):
    if type(max_methods) is not int or not 1 <= max_methods <= 8:
        raise ValueError('entry navigation requires a 1..8 method limit')
    if len(override_focus_terms) > 4 or any(not isinstance(term, str) or not term.isidentifier()
                                          or len(term) > 80 for term in override_focus_terms):
        raise ValueError('entry focus requires at most four explicit identifier terms')
    if member_arities is not None and (not isinstance(member_arities, dict) or len(member_arities) > 8
            or any(not isinstance(name, str) or not name.isidentifier() or not isinstance(values, list)
                   or not 1 <= len(values) <= 8 or any(type(n) is not int or not 0 <= n <= 32 for n in values)
                   for name, values in member_arities.items())):
        raise ValueError('entry argument counts require bounded explicit member/count lists')
    layout = java_layout(text)
    layout['text'] = text
    owners = [t for t in layout['types'] if t['name'] == indexed_type]
    if len(owners) != 1:
        return {'methods': [], 'receivers': [], 'parents': [], 'gaps': ['indexed_type_missing_or_ambiguous']}
    owner = owners[0]
    methods, receivers, gaps = [], [], []
    declarations = [m for m in METHOD.finditer(layout['code']) if direct_owner(layout, m.start()) is owner]
    local_names = {m[2] for m in declarations}
    # Abstract/interface declarations still own their names even without a
    # body. Do not mislabel this.doRun() as inherited just because METHOD
    # deliberately indexes only inspectable implementations.
    abstract = re.compile(r'\b(?:(?:public|protected|private|static|final|abstract)\s+)*'
                          r'[\w.<>,?\[\]]+\s+(\w+)\s*\([^(){};]{0,512}\)\s*'
                          r'(?:throws\s+[\w., ]+)?\s*;')
    local_names.update(m[1] for m in abstract.finditer(layout['code']) if direct_owner(layout, m.start()) is owner)
    bodies, local_edges, local_gaps = local_bodies(layout, owner, member_names,
        include_overrides=include_overrides, limit=max_methods, override_focus_terms=override_focus_terms,
        member_arities=member_arities)
    gaps.extend(local_gaps)
    super_calls = []
    for method in bodies:
        opening, end = method['opening'], method['end']
        body = layout['code'][opening + 1:end]
        signature = layout['code'][method['start']:opening]
        methods.append({'symbol': method['symbol'], 'line': text.count('\n', 0, method['symbol_offset']) + 1,
                        'body_start': opening + 1, 'body_end': end,
                        'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
                        'local_depth': method['depth'], 'parent_symbol': method['parent_symbol'],
                        'written_argument_counts': method['written_argument_counts'],
                        'declaration_parameter_count': method['declaration_parameter_count'],
                        'annotation': 'written_entry_or_local_call_not_resolved_dispatch'})
        declared = {}
        formals = formal_types(signature)
        for formal in formals or []:
            declared.setdefault(formal['name'], []).append(formal['outer_type'])
        # Do not silently treat generic type parameters as same-package classes.
        type_variables = set()
        type_header = layout['code'][owner['start']:owner['opening']]
        method_prefix = layout['code'][max(owner['opening'] + 1, method['start'] - 256):method['start']]
        for generic in (re.search(r'\b(?:class|interface)\s+\w+\s*<([^<>]{1,256})>', type_header),
                        re.search(r'<([^<>]{1,256})>\s*$', method_prefix)):
            if generic:
                type_variables.update(re.findall(r'(?:^|,)\s*(\w+)', generic[1]))
        for match in re.finditer(r'\b([A-Z][\w.]*)\s+(\w+)\s*(?=[,)=;:])', body):
            declared.setdefault(match[2], []).append(match[1])
        declared_fields = {}
        for field, field_owner in fields(layout):
            if field_owner is owner:
                declared_fields.setdefault(field[2], []).append(field[1])
                if field[2] not in declared:
                    declared[field[2]] = [field[1]]
        for call in re.finditer(r'(?<![\w.])(?:this\.)?(\w+)\.(\w+)\s*\(', body):
            names = (declared_fields if call.group().startswith('this.') else declared).get(call[1], [])
            if len(names) > 1:
                gaps.append('ambiguous_or_shadowed_receiver:' + call[1])
                continue
            written_type = names[0] if names else call[1]
            if written_type in type_variables:
                gaps.append('generic_receiver_type_unresolved:' + written_type)
                continue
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
            from .java_factory_navigation import fluent_member
            next_member = fluent_member(body, call.end())
            arity = argument_count(text, opening + 1 + call.end() - 1)
            receivers.append({'target_qualified_name': target, 'target_type': target.rsplit('.', 1)[-1],
                'receiver': call[1], 'member': call[2], 'source_method': method['symbol'],
                'line': text.count('\n', 0, opening + 1 + call.start(2)) + 1,
                'receiver_binding': 'written_declaration' if names else 'explicit_imported_type',
                'referenced_member_arities': {call[2]: [arity]} if arity is not None and arity <= 32 else {},
                'returned_member_requests': {call[2]: [next_member]} if next_member else {},
                'dispatch_verified': False, 'necessary_companion': False})
        for call in re.finditer(r'\bsuper\.(\w+)\s*\(', body):
            super_calls.append({'member': call[1],
                'line': text.count('\n', 0, opening + 1 + call.start(1)) + 1,
                'written_argument_count': argument_count(text, opening + 1 + call.end() - 1),
                'source_method': method['symbol'], 'dispatch_verified': False})
        for constructed in re.finditer(r'\bnew\s+([A-Z][\w.]*)\s*(?:<[^;{}]{0,128}>)?\s*\(', body):
            target = qualified_type(constructed[1], layout['imports'])
            if target is None or any(t['qualified_name'] == target for t in layout['types']):
                continue
            receivers.append({'target_qualified_name': target, 'target_type': target.rsplit('.', 1)[-1],
                'receiver': constructed[1], 'member': '<init>', 'source_method': method['symbol'],
                'line': text.count('\n', 0, opening + 1 + constructed.start()) + 1,
                'receiver_binding': 'explicit_constructed_imported_type',
                'construction_role': ('thrown_value' if re.search(r'\bthrow\s*$', body[:constructed.start()])
                                      else 'ordinary_constructed_value'),
                'dispatch_verified': False, 'necessary_companion': False})
    from .java_factory_navigation import return_receivers
    returned, return_gaps = return_receivers(layout, owner, bodies, returned_member_requests or {})
    receivers.extend(returned)
    gaps.extend(return_gaps)
    from .java_inherited_calls import inherited_call_candidates
    inherited, inherited_gaps = inherited_call_candidates(layout, owner, bodies, local_names)
    gaps.extend(inherited_gaps)
    from .java_state_navigation import state_peers
    state_candidates, state_gaps = state_peers(layout, owner, bodies)
    gaps.extend(state_gaps)
    unique = {}
    for row in receivers:
        key = (row['target_qualified_name'], row['member'], row['source_method'])
        if key not in unique:
            unique[key] = row
            continue
        previous = unique[key]
        bindings = set(previous.get('receiver_binding_evidence', [previous['receiver_binding']]))
        bindings.add(row['receiver_binding'])
        if len(bindings) > 1:
            # Keep the original call location, but retain stronger written
            # receiver evidence when another call shares this type/member.
            previous['receiver_binding_evidence'] = sorted(bindings)
        counts = previous.get('referenced_member_arities', {})
        for name in list(counts):
            if name not in row.get('referenced_member_arities', {}):
                counts.pop(name)
            else:
                merged = sorted(set(counts[name]) | set(row['referenced_member_arities'][name]))
                if len(merged) > 8:
                    counts.pop(name)
                    gaps.append('written_argument_count_limit:' + name)
                else:
                    counts[name] = merged
        combined = {name: set(members) for name, members in previous.get('returned_member_requests', {}).items()}
        for name, members in row.get('returned_member_requests', {}).items():
            combined.setdefault(name, set()).update(members)
        previous['returned_member_requests'] = {name: sorted(members)[:8] for name, members in combined.items()}
        if any(len(members) > 8 for members in combined.values()):
            gaps.append('factory_return_member_limit')
    ordered = sorted(unique.values(), key=lambda r: (r['line'], r['target_qualified_name'], r['member']))
    if len(ordered) > 16:
        gaps.append('typed_receiver_limit')
    parents, inherited_parents = [], []
    for record in layout['records']:
        if record['kind'] != 'java_inheritance' or record['owner_type'] != owner['qualified_name']:
            continue
        # A call to an explicitly written member is not permission to inspect
        # every lifecycle/serialization override or the entire parent hierarchy.
        target = record['target_qualified_name']
        if target is None:
            package = owner['qualified_name'].removesuffix(owner['local_name']).rstrip('.')
            if (package and not layout['imports'].get(record['target_key'])
                    and not re.search(r'\bimport\s+[\w.]+\.\*\s*;', layout['code'])):
                target = package + '.' + record.get('written_target_name', record['target_key'])
        if target is None:
            gaps.append('declared_parent_qualified_type_unknown:' + record['target_key'])
            continue
        if inherited:
            inherited_parents.append({'target_qualified_name': target, 'target_type': record['target_key'],
                'line': text.count('\n', 0, record['offset']) + 1,
                'source_method': inherited[0]['source_method'],
                'referenced_members': sorted({call['member'] for call in inherited}),
                'inherited_call_candidates': inherited,
                'deferred_reason': 'inherited_member_ownership_not_resolved',
                'referenced_member_arities': {name: sorted({call['written_argument_count'] for call in inherited
                    if call['member'] == name}) for name in {call['member'] for call in inherited}
                    if all(type(call['written_argument_count']) is int and call['written_argument_count'] <= 32
                           for call in inherited if call['member'] == name)},
                'dispatch_verified': False, 'necessary_companion': False})
        if not include_overrides and set(member_names) & local_names and not super_calls:
            continue
        parents.append({'target_qualified_name': target, 'target_type': record['target_key'],
            'line': text.count('\n', 0, record['offset']) + 1,
            **({'deferred_reason': 'interface_declaration_not_business_implementation',
                'source_method': methods[0]['symbol'] if methods else owner['name']}
               if record['link_basis'] == 'explicit_implements' else {}),
            'referenced_members': (sorted({call['member'] for call in super_calls}) if super_calls else
                sorted(set(member_names) | {m['symbol'] for m in methods
                    if m['local_depth'] == 0 and m['symbol'] != '<init>'})),
            'explicit_super_calls': super_calls,
            'referenced_member_arities': {name: sorted({call['written_argument_count'] for call in super_calls
                if call['member'] == name}) for name in {call['member'] for call in super_calls}
                if all(type(call['written_argument_count']) is int and call['written_argument_count'] <= 32
                       for call in super_calls if call['member'] == name)},
            'dispatch_verified': False, 'necessary_companion': False})
    return {'methods': methods, 'receivers': ordered[:16], 'parents': parents,
            'local_calls': local_edges, 'gaps': sorted(set(gaps)),
            'inherited_call_candidates': inherited,
            'inherited_parent_candidates': inherited_parents,
            'state_peer_candidates': state_candidates,
            'inspected_owner_type': owner['qualified_name']}
