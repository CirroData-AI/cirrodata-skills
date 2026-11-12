"""Metadata-only follow-ups to written dependencies from already-read bodies."""
from pathlib import PurePosixPath
import re

from .fragment_requests import LINE_VERSION


def deferred_type_requests(entries, tree_blob, *, limit=8, helper_entries=(), declarations=None,
                           written_companions=(), read_paths=()):
    """No body read, extra search, permission or necessary-role inference.

    The caller supplies exact tree metadata under the same baseline. The fixed
    question budget is not enlarged; these are explicit second-stage actions.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('deferred navigation requires a 1..8 request limit')
    groups, gaps, already_read = [], [], []
    bound_members, body_anchors = {}, {}
    for entry in entries:
        bound_members.setdefault(entry['path'], set()).update(method['symbol'] for method in entry['methods'])
        for method in entry['methods']:
            # An exact, unique observed body anchor is required. Same spelling,
            # whole-file reads and another overload do not prove this body read.
            if (type(method.get('line')) is int and method['line'] > 0
                    and isinstance(method.get('body_sha256'), str)
                    and re.fullmatch('[0-9a-f]{64}', method.get('body_sha256', ''))
                    and isinstance(entry.get('blob_id'), str)
                    and re.fullmatch('[0-9a-f]{40}', entry.get('blob_id', ''))):
                key = (entry['path'], method['symbol'], method['line'])
                body_anchors.setdefault(key, set()).add((entry['blob_id'], method['body_sha256']))
    for entry in entries:
        local = {m['symbol'] for m in entry['methods'] if m.get('local_depth', 0) > 0}
        read_members = {m['symbol'] for m in entry['methods']}
        candidates = [r for r in entry.get('deferred_type_candidates', []) if r['source_method'] in local
                      or r.get('deferred_reason') in ('thrown_constructor_not_business_target',
                                                     'inherited_member_ownership_not_resolved',
                                                     'interface_declaration_not_business_implementation')
                      and r['source_method'] in read_members]
        expanded = []
        for record in candidates:
            if record.get('deferred_reason') not in ('inherited_member_ownership_not_resolved',
                                                    'interface_declaration_not_business_implementation'):
                expanded.append(record)
                continue
            interface = record.get('deferred_reason') == 'interface_declaration_not_business_implementation'
            for member in record.get('referenced_members', [])[:8]:
                anchors = [r for r in (declarations or {}).get(member, []) if r['path'] == record['path']]
                if len(anchors) != 1:
                    gaps.append({'path': record['path'], 'symbol': member,
                                 'status': ('interface_member_missing_or_overloaded' if interface else
                                            'inherited_member_missing_or_overloaded')})
                    continue
                from .java_call_arity import parameter_count
                counts = record.get('referenced_member_arities', {}).get(member)
                formal_count = parameter_count(anchors[0].get('signature', ''))
                if counts is not None and formal_count is not None and formal_count not in counts:
                    gaps.append({'path': record['path'], 'symbol': member,
                                 'status': 'inherited_member_written_argument_count_mismatch'})
                    continue
                observed = body_anchors.get((record['path'], member, anchors[0]['line']), set())
                if len(observed) == 1:
                    blob, body_sha = next(iter(observed))
                    already_read.append({'path': record['path'], 'symbol': member,
                        'line': anchors[0]['line'], 'blob_id': blob, 'body_sha256': body_sha,
                        'status': 'body_already_inspected_inherited_ownership_still_unreviewed',
                        'necessary_companion': False})
                    continue
                expanded.append({**record, 'symbol': member, 'target_line': anchors[0]['line'],
                    'target_binding': ('written_interface_member_not_business_implementation' if interface else
                                       'written_unresolved_call_and_parent_member_not_dispatch')})
        candidates = expanded
        for peer in entry.get('state_peer_candidates', []):
            observed = body_anchors.get((entry['path'], peer['symbol'], peer['target_line']), set())
            if len(observed) == 1:
                blob, body_sha = next(iter(observed))
                already_read.append({'path': entry['path'], 'symbol': peer['symbol'],
                    'line': peer['target_line'], 'blob_id': blob, 'body_sha256': body_sha,
                    'status': 'state_peer_body_already_inspected_role_still_unreviewed',
                    'necessary_companion': False})
                continue
            candidates.append({**peer, 'path': entry['path'], 'expected_qualified_name': entry.get('inspected_owner_type'),
                'target_binding': 'same_declared_state_field_not_lifecycle_or_permission_ownership'})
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
            anchor = body_anchors.get((user['path'], user['symbol'], user['target_line']), set())
            indexed = [r for r in (declarations or {}).get(user['symbol'], [])
                       if r['path'] == user['path'] and r['line'] == user['target_line']]
            if len(anchor) == 1 and len(indexed) == 1:
                blob, body_sha = next(iter(anchor))
                already_read.append({'path': user['path'], 'symbol': user['symbol'],
                    'line': user['target_line'], 'blob_id': blob, 'body_sha256': body_sha,
                    'status': 'body_already_inspected_role_and_type_still_unreviewed',
                    'source_type': entry.get('inspected_owner_type'), 'necessary_companion': False})
                continue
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
        by_helper, invocations = {}, {}
        for clue in entry['candidates']:
            by_helper.setdefault(clue['helper'], []).append(clue['query_sha256'])
            invocations.setdefault(clue['helper'], []).append({key: clue[key] for key in
                ('line', 'query_sha256', 'written_argument_count', 'query_argument_index', 'receiver', 'invocation_form')
                if key in clue})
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
            from .helper_call_evidence import written_parameters
            calls = invocations[name]
            counts = {r['written_argument_count'] for r in calls if type(r.get('written_argument_count')) is int}
            all_counts_known = all(type(r.get('written_argument_count')) is int for r in calls)
            retained = []
            for target in matches:
                params = written_parameters(target.get('signature', ''))
                if all_counts_known and params is not None and len(params) not in counts:
                    gaps.append({'path': target['path'], 'symbol': name,
                        'status': 'helper_written_argument_count_mismatch',
                        'formal_count': len(params), 'written_counts': sorted(counts)})
                else:
                    retained.append(target)
            matches = retained
            for target in matches[:4]:
                candidates.append({'path': target['path'], 'symbol': name, 'target_line': target['line'],
                    'source_method': name, 'source_line': next(c['line'] for c in entry['candidates'] if c['helper'] == name),
                    'expected_qualified_name': None, 'query_sha256': query_hashes[:8],
                    'helper_invocations': calls[:8],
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
                            **({'helper_invocations': record['helper_invocations']}
                               if 'helper_invocations' in record else {}),
                            **({'inherited_call_candidates': record['inherited_call_candidates']}
                               if 'inherited_call_candidates' in record else {}),
                            **({'state_relation_evidence': record['state_relation_evidence']}
                               if 'state_relation_evidence' in record else {}),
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
                    'already_inspected_targets': already_read[:16],
                    'already_inspected_targets_truncated': len(already_read) > 16,
                    'automatic_execution': False, 'necessary_companions_inferred': False}
