"""Exact indexed declaration questions for deferred operation candidates, not ownership."""
from pathlib import PurePosixPath

from .fragment_requests import LINE_VERSION
from .sql_problem_features import identifier_parts


def deferred_operation_requests(paths, proposals, declarations, tree_blob, *, budget):
    if type(budget) is not int or not 0 <= budget <= 8:
        raise ValueError('deferred operation metadata budget must be 0..8')
    queues = []
    for path in paths:
        proposal = proposals.get(path, {})
        if proposal.get('retrieval_priority', 0) != 0 or not proposal.get('operation_tokens'):
            continue
        # A bare filename/prose co-occurrence is not a typed implementation
        # anchor. Keep that direction unknown rather than inventing a method.
        if not proposal.get('type_references'):
            continue
        tokens = set(proposal['operation_tokens'])
        stem = identifier_parts(PurePosixPath(path).stem)
        candidates = []
        for row in declarations.get(path, []):
            if not row['name'].isidentifier() or len(row['name']) > 80:
                continue
            matched = identifier_parts(row['name']) & tokens
            if not matched or not row.get('signature', '').rstrip().endswith('{'):
                continue
            candidates.append((row, matched, len(identifier_parts(row['name']) & stem)))
        candidates.sort(key=lambda item: (-item[2], item[0]['line'], item[0]['name']))
        selected, covered = [], set()
        for row, matched, _ in candidates:
            if matched - covered:
                selected.append(row); covered.update(matched)
            if len(selected) == 2:
                break
        if selected:
            queues.append((path, proposal, selected))
    rows, lookups, seen = [], 0, set()
    while queues and lookups < budget:
        remaining = []
        for path, proposal, records in queues:
            if lookups == budget:
                remaining.append((path, proposal, records)); continue
            row = records.pop(0)
            key = (path, row['name'], row['line'])
            if key not in seen:
                seen.add(key); lookups += 1
                blob = tree_blob(path)
                if blob:
                    rows.append({'path': path, 'blob_id': blob, 'anchor_line': row['line'],
                        'evidence_kind': 'indexed_operation_body_not_read',
                        'indexed_operation': {'operation_id': proposal['operation_id'],
                            'symbol': row['name'], 'type_references': proposal['type_references'],
                            'extraction_method': row['extraction_method'], 'body_inspected': False},
                        'request': {'schema_version': LINE_VERSION, 'fragments': [{
                            'path': path, 'blob_id': blob, 'line_start': row['line'],
                            'anchor_symbol': row['name'], 'length': 8192, 'terms': [row['name']]}]}})
            if records:
                remaining.append((path, proposal, records))
        queues = remaining
    return rows, {'metadata_tree_lookups': lookups, 'metadata_tree_lookup_limit': budget,
                  'body_bytes_read': 0, 'candidates_truncated': bool(queues),
                  'semantic_responsibility': 'unreviewed', 'automatic_execution': False}
