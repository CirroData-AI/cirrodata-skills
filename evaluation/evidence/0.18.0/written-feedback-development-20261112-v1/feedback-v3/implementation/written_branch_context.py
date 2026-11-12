"""Bounded lexical if/else regions, not execution or dominance analysis."""
import hashlib
import re


def _close(code, opening, left, right, end):
    depth = 1
    for offset in range(opening + 1, min(end, opening + 8193)):
        depth += (code[offset] == left) - (code[offset] == right)
        if not depth:
            return offset
    return None


def branch_regions(code, start, end, *, limit=16):
    """Code must already have comments/strings masked preserving offsets.

    Only complete, braced branches are mapped. Unbraced statements and else-if
    chains remain explicit gaps rather than being treated as unconditional.
    """
    if not 0 <= start <= end <= len(code) or not 1 <= limit <= 16:
        raise ValueError('bounded written branch range required')
    regions, gaps = [], []
    for match in re.finditer(r'\bif\s*\(', code[start:end]):
        opening = start + match.end() - 1
        closing = _close(code, opening, '(', ')', end)
        if closing is None:
            gaps.append('condition_incomplete_or_over_budget')
            continue
        condition = code[opening + 1:closing]
        item = {'condition_line': code.count('\n', 0, opening) + 1,
            'condition_sha256': hashlib.sha256(condition.encode()).hexdigest(),
            'condition_identifiers': sorted(set(re.findall(r'\b[A-Za-z_]\w*\b', condition)))[:32],
            'condition_start': opening + 1, 'condition_end': closing,
            'execution_verified': False}
        body = re.match(r'\s*\{', code[closing + 1:end])
        if body is None:
            gaps.append('unbraced_branch_extent_unresolved')
            continue
        body_open = closing + body.end()
        body_end = _close(code, body_open, '{', '}', end)
        if body_end is None:
            gaps.append('branch_body_incomplete_or_over_budget')
            continue
        regions.append({**item, 'arm': 'then', 'start': body_open + 1, 'end': body_end})
        alternate = re.match(r'\s*else\s*\{', code[body_end + 1:end])
        if alternate:
            alternate_open = body_end + alternate.end()
            alternate_end = _close(code, alternate_open, '{', '}', end)
            if alternate_end is None:
                gaps.append('else_body_incomplete_or_over_budget')
            else:
                regions.append({**item, 'arm': 'else', 'start': alternate_open + 1, 'end': alternate_end})
        elif re.match(r'\s*else\b', code[body_end + 1:end]):
            gaps.append('else_branch_extent_unresolved')
        if len(regions) > limit:
            gaps.append('written_branch_region_limit')
            break
    return regions[:limit], sorted(set(gaps))


def call_context(regions, offset):
    """Enclosure in source text alone does not establish reachability."""
    contexts, seen = [], set()
    for region in regions:
        position = ('condition' if region['condition_start'] <= offset < region['condition_end']
                    else region['arm'] if region['start'] <= offset < region['end'] else None)
        key = (region['condition_start'], position)
        if position is None or key in seen:
            continue
        seen.add(key)
        contexts.append({key: region[key] for key in
            ('condition_line', 'condition_sha256', 'condition_identifiers', 'execution_verified')}
            | {'position': position, 'binding': 'written_enclosure_not_dominance_or_execution'})
    return contexts[:8]
