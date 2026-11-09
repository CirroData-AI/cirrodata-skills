"""Bounded written same-owner calls; never a Java call graph or dispatch proof."""
import re

from .java_member_navigation import METHOD, direct_owner
from .sql_problem_features import identifier_parts


def local_bodies(layout, owner, member_names=(), *, include_overrides=True, limit=8, override_focus_terms=()):
    """Resolve unique written local names, keeping overloads and depth gaps explicit.

    Constructors are entry candidates only for the already selected type. A
    method reference is evidence of a written dependency, not its execution.
    No enclosing/sibling class, inherited member or arbitrary lambda is solved.
    """
    code = layout['code']
    declarations = []
    for match in METHOD.finditer(code):
        if direct_owner(layout, match.start()) is owner:
            declarations.append((match[2], match.start(), match.start(2), match.end() - 1))
    constructor = re.compile(r'\b' + re.escape(owner['name'])
                             + r'\s*\([^(){};]{0,512}\)\s*(?:throws\s+[\w., ]+)?\s*\{')
    for match in constructor.finditer(code):
        if direct_owner(layout, match.start()) is owner:
            declarations = [d for d in declarations if d[2] != match.start()]
            declarations.append(('<init>', match.start(), match.start(), match.end() - 1))
    declarations.sort(key=lambda d: d[1])
    by_name = {}
    for item in declarations:
        by_name.setdefault(item[0], []).append(item)
    seeds, gaps, edges = [], [], []
    constructed = any(not owner['opening'] <= match.start() <= owner['end']
        for match in re.finditer(r'\bnew\s+' + re.escape(owner['name']) + r'\s*\(', code))
    for name, start, symbol, opening in declarations:
        prefix = code[max(owner['opening'] + 1, start - 128):start]
        override = bool(re.search(r'@Override\s*(?:(?:public|protected|private|static|final)\s+)*$', prefix))
        focused = True
        if override_focus_terms:
            end = layout['ends'].get(opening)
            body = code[opening + 1:end] if end is not None and end - opening <= 8192 else ''
            tokens = set().union(set(), *(identifier_parts(re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', word))
                                          for word in re.findall(r'\b\w+\b', body)))
            focused = bool(set(override_focus_terms) & tokens)
            if override and not focused:
                gaps.append('override_body_has_no_explicit_focus:' + name)
        if name in member_names or include_overrides and focused and (override or name == '<init>' and constructed):
            seeds.append((name, 0, None))
    queue, result, seen = list(seeds), [], set()
    while queue:
        name, depth, parent = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        choices = by_name.get(name, [])
        if len(choices) != 1:
            if choices:
                gaps.append('overloaded_entry_member_not_resolved:' + name)
            continue
        _, start, symbol, opening = choices[0]
        end = layout['ends'].get(opening)
        if end is None or end - opening > 8192:
            gaps.append('override_body_missing_or_exceeds_8192_chars')
            continue
        if len(result) == limit:
            gaps.append('entry_method_limit')
            break
        result.append({'symbol': name, 'start': start, 'symbol_offset': symbol,
                       'opening': opening, 'end': end, 'depth': depth,
                       'parent_symbol': parent})
        body = code[opening + 1:end]
        calls = [(m.start(), m[1]) for m in re.finditer(r'(?<![\w.$])(?:this\.)?(\w+)\s*\(', body)
                 if not re.search(r'\bnew\s*$', body[max(0, m.start() - 16):m.start()])]
        calls += [(m.start(), m[1]) for m in re.finditer(
            r'(?<![\w.$])(?:this|' + re.escape(owner['name']) + r')\s*::\s*(\w+)', body)]
        for offset, target in sorted(calls):
            if target not in by_name:
                continue
            edges.append({'source_member': name, 'target_member': target,
                          'offset': opening + 1 + offset, 'depth': depth + 1,
                          'execution_verified': False})
            if target not in seen:
                if depth == 2:
                    gaps.append('local_call_depth_limit:' + target)
                else:
                    queue.append((target, depth + 1, name))
    return result, edges[:32], sorted(set(gaps + (['local_edge_limit'] if len(edges) > 32 else [])))
