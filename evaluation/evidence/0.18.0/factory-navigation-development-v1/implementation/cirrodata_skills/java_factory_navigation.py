"""Written fluent-call return declarations, not return-value or runtime solving."""
import re

from .java_member_navigation import METHOD, direct_owner, qualified_type


def fluent_member(code, after_opening):
    # One direct written hop with flat arguments only. Nested expressions,
    # method references and longer chains are deliberately not type-resolved.
    match = re.match(r'[^(){};]{0,128}\)\s*\.\s*([A-Za-z_]\w*)\s*\(', code[after_opening:])
    return match[1] if match else None


def return_receivers(layout, owner, bodies, requests):
    """Use a unique selected factory declaration and its explicit return type."""
    if not isinstance(requests, dict) or len(requests) > 8 or any(
            not isinstance(name, str) or not name.isidentifier() or len(name) > 80 or not isinstance(members, list)
            or not 1 <= len(members) <= 8 or any(not isinstance(m, str) or not m.isidentifier() or len(m) > 80 for m in members)
            for name, members in requests.items()):
        raise ValueError('factory continuation requires at most eight bounded written member requests')
    declarations = {}
    for match in METHOD.finditer(layout['code']):
        if direct_owner(layout, match.start()) is owner:
            declarations.setdefault(match[2], []).append(match)
    selected = {method['symbol'] for method in bodies}
    rows, gaps = [], []
    for name, members in requests.items():
        choices = declarations.get(name, [])
        if len(choices) != 1 or name not in selected:
            gaps.append('factory_member_missing_overloaded_or_unread:' + name)
            continue
        declaration = choices[0]
        returned = declaration[1]
        # A type variable, generic, array or primitive is not a resolvable
        # receiver class. Do not erase generic arguments and guess ownership.
        if not re.fullmatch(r'(?:[a-z_]\w*\.)*[A-Z]\w+', returned) or len(returned.rsplit('.', 1)[-1]) == 1:
            gaps.append('factory_return_type_not_explicit_class:' + name)
            continue
        owner_header = layout['code'][owner['start']:owner['opening']]
        boundary = max(layout['code'].rfind(char, owner['opening'], declaration.start()) for char in ';{}')
        method_prefix = layout['code'][boundary + 1:declaration.start()]
        if '<' in owner_header or '<' in method_prefix:
            gaps.append('generic_factory_owner_or_method_not_resolved:' + name)
            continue
        target = qualified_type(returned, layout['imports'])
        if target is None:
            gaps.append('factory_return_qualified_type_unknown:' + name)
            continue
        for member in sorted(set(members)):
            rows.append({'target_qualified_name': target, 'target_type': target.rsplit('.', 1)[-1],
                'receiver': name + '()', 'member': member, 'source_method': name,
                'line': layout['code'].count('\n', 0, declaration.start(2)) + 1,
                'receiver_binding': 'written_factory_declared_return_not_runtime_type',
                'returned_member_requests': {}, 'dispatch_verified': False, 'necessary_companion': False})
    return rows[:16], sorted(set(gaps + (['factory_return_receiver_limit'] if len(rows) > 16 else [])))
