"""Bounded Java declaration/annotation navigation, deliberately not type resolution."""
from __future__ import annotations

import json
import re

from .source_clues import TOKENS

MAPPING = re.compile(r'@(RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping)\s*\(([^()]{0,2048})\)')
LITERAL = r'"(?:\\.|[^"\\])*"'
ARRAY = r'\{\s*'+LITERAL+r'(?:\s*,\s*'+LITERAL+r')*\s*\}'


def _paths(arguments: str) -> list[str] | None:
    """Accept only whole literal values; concatenation/constants stay unknown."""
    named = re.search(r'\b(?:path|value)\s*=\s*('+ARRAY+'|'+LITERAL+r')\s*(?=,|$)', arguments)
    if named:
        value = named[1]
    else:
        positional = re.fullmatch(r'\s*('+ARRAY+'|'+LITERAL+r')\s*', arguments)
        if not positional:
            return None
        value = positional[1]
    literals = re.findall(LITERAL, value)
    remainder = re.sub(LITERAL, '', value)
    if not literals or len(literals) > 8 or remainder.strip(' \t\r\n,{}'):
        return None
    try:
        paths = [json.loads(item) for item in literals]
    except ValueError:
        return None
    if any(not path.startswith('/') or '?' in path or '\\' in path for path in paths):
        return None
    return sorted(set(paths))


def java_layout(text: str) -> dict:
    """Lexical scopes only; shared by declarations and explicit-member navigation."""
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    comments_only = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()) if m.lastgroup == 'comment' else m.group(), text)
    stack, ends = [], {}
    for offset, char in enumerate(code):
        if char == '{':
            stack.append(offset)
        elif char == '}' and stack:
            ends[stack.pop()] = offset
    package = re.search(r'\bpackage\s+([\w.]+)\s*;', code)
    package = package[1] if package else ''
    imports = {}
    for item in re.finditer(r'\bimport\s+(?!static\b)([\w.]+)\s*;', code):
        imports.setdefault(item[1].rsplit('.', 1)[-1], []).append(item[1])
    types, records = [], []
    for item in re.finditer(r'\b(?:class|interface)\s+(\w+)([^{};]{0,1024})\{', code):
        opening = item.end()-1
        if opening not in ends:
            continue
        enclosing = [t for t in types if t['opening'] < item.start() < t['end']]
        names = ([enclosing[-1]['local_name']] if enclosing else []) + [item[1]]
        local_name = '.'.join(names)
        qualified = '.'.join(part for part in (package, local_name) if part)
        value = {'name':item[1], 'start':item.start(), 'opening':opening, 'end':ends[opening],
                 'local_name':local_name, 'qualified_name':qualified, 'bases':['']}
        types.append(value)
        records.append({'kind':'java_type_definition','key':item[1],'symbol':item[1],
                        'offset':item.start(1),'qualified_name':qualified})
        from .java_written_types import declared_bases
        parents, parent_gap = declared_bases(code[item.start():opening], item[1])
        if parent_gap:
            records.append({'kind': 'java_mapping_gap', 'key': item[1], 'symbol': item[1],
                            'offset': item.start(1), 'owner_type': qualified, 'reason': parent_gap})
        for parent in parents:
            name = parent['written_type']
            outer, _, suffix = name.partition('.')
            explicit = (name if outer[:1].islower() else
                        imports[outer][0] + ('.' + suffix if suffix else '') if len(imports.get(outer, [])) == 1 else None)
            records.append({'kind':'java_inheritance','key':item[1],'symbol':item[1],
                            'offset':item.start(1),'owner_type':qualified,
                            'target_key':name.rsplit('.',1)[-1], 'target_qualified_name':explicit,
                            'written_target_name': name,
                            'link_basis':'explicit_' + parent['relation']})
    return dict(code=code, comments_only=comments_only, ends=ends, imports=imports,
                types=types, records=records)


def java_anchors(text: str) -> list[dict]:
    """Return literal source offsets and explicit links, with ambiguity retained."""
    layout = java_layout(text)
    code, comments_only, types, records = (layout[k] for k in ('code','comments_only','types','records'))
    mappings = []
    for item in MAPPING.finditer(comments_only):
        if code[item.start():item.start()+1] != '@':
            continue
        paths = _paths(item[2])
        # Class-level annotations must be immediately before the declaration,
        # apart from ordinary annotations/modifiers. Never borrow another class's prefix.
        following = next((t for t in types if item.end() <= t['start']), None)
        if following:
            between = code[item.end():following['start']]
            between = re.sub(r'@\w+(?:\([^()]*\))?', ' ', between)
            if re.fullmatch(r'\s*(?:(?:public|protected|private|static|abstract|final|sealed)\s+)*', between):
                following['bases'] = paths
                continue
        owners = [t for t in types if t['opening'] < item.start() < t['end']]
        if not owners:
            continue
        owner = owners[-1]
        tail = code[item.end():min(item.end()+2048,owner['end'])]
        tail = re.sub(r'@\w+(?:\([^()]*\))?', lambda m: ' ' * len(m[0]), tail)
        method = re.match(r'\s*(?:(?:public|protected|private|static|final|synchronized)\s+)*'
                          r'[\w.<>,?\[\] ]+\s+(\w+)\s*\([^;{}]{0,512}\)\s*'
                          r'(?:throws\s+[\w., ]+)?\s*\{', tail)
        if method:
            opening = item.end() + method.end() - 1
            mappings.append((item,owner,method[1],paths,opening,layout['ends'].get(opening)))
        else:
            records.append({'kind':'java_mapping_gap','key':owner['name'],'symbol':owner['name'],
                            'offset':item.start(),'owner_type':owner['qualified_name'],
                            'reason':'method_declaration_not_resolved'})
    for item,owner,method,paths,opening,end in mappings:
        bases = owner['bases']
        if paths is None or bases is None or len(paths)*len(bases)>64:
            records.append({'kind':'java_mapping_gap','key':owner['name'],'symbol':method,
                            'offset':item.start(),'owner_type':owner['qualified_name'],
                            'reason':'nonliteral_or_over_budget_mapping'})
            continue
        for base in bases:
            for path in paths:
                route = base.rstrip('/')+'/'+path.lstrip('/')
                records.append({'kind':'http_route','key':route,'symbol':method,'offset':item.start(),
                                'owner_type':owner['qualified_name'],'link_basis':'literal_java_mapping',
                                'http_method':item[1].removesuffix('Mapping').upper() if item[1]!='RequestMapping' else 'UNSPECIFIED'})
    from .java_member_navigation import member_use_anchors
    records.extend(member_use_anchors(layout, mappings))
    return records
