"""Metadata-only follow-ups to written dependencies from already-read bodies."""
from pathlib import PurePosixPath

from .fragment_requests import LINE_VERSION


def deferred_type_requests(entries, tree_blob, *, limit=8, helper_entries=(), declarations=None,
                           written_companions=(), read_paths=()):
    """No body read, extra search, permission or necessary-role inference.

    The caller supplies exact tree metadata under the same baseline. The fixed
    question budget is not enlarged; these are explicit second-stage actions.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('deferred navigation requires a 1..8 request limit')
    groups, gaps = [], []
    bound_members = {entry['path']: {method['symbol'] for method in entry['methods']} for entry in entries}
    for entry in entries:
        local = {m['symbol'] for m in entry['methods'] if m.get('local_depth', 0) > 0}
        read_members = {m['symbol'] for m in entry['methods']}
        candidates = [r for r in entry.get('deferred_type_candidates', []) if r['source_method'] in local
                      or r.get('deferred_reason') == 'thrown_constructor_not_business_target'
                      and r['source_method'] in read_members]
        # A selected factory-return target can lose either the shared body
        # budget or the two-hop member-inspection budget. Preserve a later
        # explicit read, not a larger first pass or a false "unread blob" claim.
        for record in written_companions:
            if (record['source_path'] != entry['path']
                    or record.get('receiver_binding') != 'written_factory_declared_return_not_runtime_type'
                    or record['source_method'] not in read_members):
                continue
            if record.get('target_type_status') == 'qualified_type_mismatch':
                gaps.append({'path': record['path'], 'status': 'factory_return_target_type_rejected',
                             'symbol': record['symbol']})
                continue
            needed = [name for name in record.get('referenced_members', []) if name.isidentifier()
                      and name not in bound_members.get(record['path'], set())]
            if not needed:
                continue
            for member in needed[:4]:
                anchors = [row for row in (declarations or {}).get(member, []) if row['path'] == record['path']]
                candidate = {**record, 'target_initial_read_status':
                    'inspected_lexically_member_not_bound' if record['path'] in read_paths else 'not_read',
                    'target_binding': 'written_factory_return_and_indexed_member_not_runtime_dispatch'}
                if len(anchors) == 1:
                    candidate.update(symbol=member, target_line=anchors[0]['line'])
                else:
                    gaps.append({'path': record['path'], 'status': 'factory_target_member_missing_or_ambiguous', 'symbol': member})
                candidates.append(candidate)
        if candidates:
            groups.append((entry, list(candidates)))
        user_candidates = []
        users = entry.get('signature_user_candidates', [])
        if entry.get('signature_user_candidates_truncated'):
            gaps.append({'path': entry['path'], 'status': 'reverse_type_fanout_requires_discriminator',
                         'symbol': entry.get('inspected_owner_type'), 'retained_metadata_candidates': len(users)})
            users = []
        for user in users:
            user_candidates.append({**user,
                'source_method': entry.get('inspected_owner_type', user['type_name']),
                'source_line': entry['methods'][0]['line'] if entry['methods'] else 1,
                'expected_qualified_name': None,
                'target_binding': 'indexed_formal_or_return_type_not_import_or_runtime_resolution',
                'type_reference_evidence': {'written_type_name': user['type_name'],
                    'source_qualified_type': entry.get('inspected_owner_type'),
                    'indexed_signature': user['signature'], 'roles': user['reference_roles'],
                    'qualified_type_verified': False}})
        if user_candidates:
            groups.append((entry, user_candidates))
    for entry in helper_entries:
        by_helper = {}
        for clue in entry['candidates']:
            by_helper.setdefault(clue['helper'], []).append(clue['query_sha256'])
        candidates = []
        for name, query_hashes in by_helper.items():
            named = (declarations or {}).get(name, [])
            # A Groovy bare helper call does not bind an unrelated Java method
            # of the same name. Cross-language imports/receivers need their own
            # evidence; do not spend the bounded question budget guessing.
            matches = [target for target in named if target['path'] == entry['path']
                       or PurePosixPath(target['path']).suffix == PurePosixPath(entry['path']).suffix]
            if len(matches) != len(named) or not matches:
                gaps.append({'path': entry['path'], 'status': 'helper_receiver_or_language_binding_unresolved',
                             'symbol': name, 'excluded_cross_language_declarations': len(named) - len(matches)})
            for target in matches[:4]:
                candidates.append({'path': target['path'], 'symbol': name, 'target_line': target['line'],
                    'source_method': name, 'source_line': next(c['line'] for c in entry['candidates'] if c['helper'] == name),
                    'expected_qualified_name': None, 'query_sha256': query_hashes[:8],
                    'target_binding': 'indexed_helper_name_not_receiver_or_overload_resolution'})
            if len(matches) > 4:
                gaps.append({'path': entry['path'], 'status': 'helper_declaration_candidates_truncated', 'symbol': name})
        if candidates:
            groups.append((entry, candidates))
    output, seen, lookups = [], set(), 0
    while groups and lookups < limit:
        remaining = []
        for entry, records in groups:
            if not records:
                continue
            if lookups == limit:
                remaining.append((entry, records))
                continue
            record = records.pop(0)
            path, symbol, line = record['path'], record['symbol'], record['target_line']
            key = (path, symbol, line)
            if key not in seen:
                seen.add(key)
                lookups += 1
                blob = tree_blob(path)
                if blob is None:
                    gaps.append({'path': path, 'status': 'exact_tree_file_unavailable'})
                else:
                    read_status = record.get('target_initial_read_status',
                        'inspected_lexically_member_not_bound' if path in read_paths else 'not_read')
                    output.append({'path': path, 'blob_id': blob, 'anchor_line': line,
                        'evidence_kind': ('written_dependency_target_body_not_read' if read_status == 'not_read'
                                          else 'written_dependency_target_member_not_reviewed'),
                        'written_dependency': {'source_path': entry['path'], 'source_blob_id': entry['blob_id'],
                            'source_member': record['source_method'], 'source_line': record['source_line'],
                            'target_qualified_name': record['expected_qualified_name'],
                            'target_symbol': symbol, 'runtime_dispatch_verified': False,
                            'binding': record.get('target_binding', 'written_declared_type_not_runtime_dispatch'),
                            'query_sha256': record.get('query_sha256', []),
                            **({'type_reference_evidence': record['type_reference_evidence']}
                               if 'type_reference_evidence' in record else {}),
                            'referenced_members': record.get('referenced_members', []),
                            'target_initial_read_status': read_status,
                            'necessary_companion': False},
                        'request': {'schema_version': LINE_VERSION, 'fragments': [{'path': path,
                            'line_start': line, 'blob_id': blob, 'anchor_symbol': symbol,
                            'length': 8192, 'terms': [symbol]}]}})
            if records:
                remaining.append((entry, records))
        groups = remaining
    return output, {'metadata_tree_lookups': lookups, 'metadata_tree_lookup_limit': limit,
                    'body_bytes_read': 0, 'candidates_truncated': bool(groups), 'gaps': gaps,
                    'automatic_execution': False, 'necessary_companions_inferred': False}
