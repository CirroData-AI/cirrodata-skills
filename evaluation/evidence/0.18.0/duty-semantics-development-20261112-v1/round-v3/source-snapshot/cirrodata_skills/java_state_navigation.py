"""Same-declared-field read/write evidence, not lifecycle ownership or execution."""
import hashlib
import re

from .java_member_navigation import METHOD, direct_owner
from .java_written_types import formal_types


READS = {'get', 'containsKey', 'contains', 'values', 'entrySet', 'keySet', 'size', 'isEmpty'}
WRITES = {'put', 'putIfAbsent', 'remove', 'clear', 'replace', 'replaceAll',
          'compute', 'computeIfAbsent', 'computeIfPresent', 'merge', 'add', 'addAll'}
FIELD = re.compile(r'\b(?:(?:private|public|protected|static|final|volatile|transient)\s+)*'
                   r'([A-Z][\w.]*(?:<[^;={}()]{1,512}>)?)\s+(\w+)\s*(?=[;=])')


def state_peers(layout, owner, inspected_bodies, *, limit=8):
    """Use only already charged source. Do not search filename siblings.

    Member spellings suggest container operations, not verified library/runtime
    effects. Exact fields, method bodies and later key/guard review are retained.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('state peers require a 1..8 limit')
    code, text = layout['code'], layout['text']
    fields = {m[2]: m for m in FIELD.finditer(code) if direct_owner(layout, m.start()) is owner}
    selected = {m['symbol_offset']: m for m in inspected_bodies}
    accesses, gaps = [], []
    for method in METHOD.finditer(code):
        if direct_owner(layout, method.start()) is not owner:
            continue
        opening = method.end() - 1
        end = layout['ends'].get(opening)
        if end is None or end - opening > 8192:
            continue
        body = code[opening + 1:end]
        formals = formal_types(code[method.start():opening])
        if formals is None:
            continue
        shadows = {p['name'] for p in formals}
        shadows.update(m[2] for m in FIELD.finditer(body))
        nested = [(m.start(), layout['ends'].get(opening + m.end(), end) - opening - 1)
                  for m in re.finditer(r'\b(?:class|interface|enum)\s+\w+[^;{}]*\{|'
                                       r'\bnew\s+[\w.<>?, ]+\([^;{}]*\)\s*\{', body)]
        for call in re.finditer(r'(?<![\w.$])(?:(this)\s*\.\s*)?(\w+)\s*\.\s*(\w+)\s*\(', body):
            field, operation = call[2], call[3]
            if (field not in fields or operation not in READS | WRITES
                    or not call[1] and field in shadows or any(a <= call.start() < b for a, b in nested)):
                continue
            accesses.append({'field': field, 'field_line': text.count('\n', 0, fields[field].start(2)) + 1,
                'declaring_type': owner['qualified_name'], 'written_field_type': fields[field][1],
                'member': operation, 'operation_role': 'candidate_read' if operation in READS else 'candidate_write',
                'method': method[2], 'method_line': text.count('\n', 0, method.start(2)) + 1,
                'call_line': text.count('\n', 0, opening + 1 + call.start()) + 1,
                'method_offset': method.start(2),
                'body_sha256': hashlib.sha256(text[opening + 1:end].encode()).hexdigest(),
                'inspected_entry_body': method.start(2) in selected,
                'binding': 'same_declared_field_not_key_alias_guard_or_library_semantics'})
    seeds = [r for r in accesses if r['inspected_entry_body'] and r['operation_role'] == 'candidate_read']
    peers, seen = [], set()
    for source in seeds:
        for target in accesses:
            key = (source['method_line'], target['method_line'], source['field'])
            if (target['field'] != source['field'] or target['operation_role'] != 'candidate_write'
                    or target['inspected_entry_body'] or key in seen):
                continue
            seen.add(key)
            peers.append({'symbol': target['method'], 'target_line': target['method_line'],
                'source_method': source['method'], 'source_line': source['call_line'],
                'state_relation_evidence': {'source_access': source, 'target_access': target,
                    'same_key_verified': False, 'guard_reachability_verified': False,
                    'runtime_effect_verified': False},
                'necessary_companion': False})
    if len(peers) > limit:
        gaps.append('state_peer_candidate_limit')
    return peers[:limit], gaps
