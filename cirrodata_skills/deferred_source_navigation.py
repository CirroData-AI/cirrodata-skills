"""Metadata-only follow-ups to written dependencies from already-read bodies."""
from pathlib import PurePosixPath

from .fragment_requests import LINE_VERSION


def deferred_type_requests(entries, tree_blob, *, limit=8, helper_entries=(), declarations=None):
    """No body read, extra search, permission or necessary-role inference.

    The caller supplies exact tree metadata under the same baseline. The fixed
    question budget is not enlarged; these are explicit second-stage actions.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('deferred navigation requires a 1..8 request limit')
    groups, gaps = [], []
    for entry in entries:
        local = {m['symbol'] for m in entry['methods'] if m.get('local_depth', 0) > 0}
        candidates = [r for r in entry.get('deferred_type_candidates', []) if r['source_method'] in local]
        if candidates:
            groups.append((entry, list(candidates)))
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
                    output.append({'path': path, 'blob_id': blob, 'anchor_line': line,
                        'evidence_kind': 'written_dependency_target_body_not_read',
                        'written_dependency': {'source_path': entry['path'], 'source_blob_id': entry['blob_id'],
                            'source_member': record['source_method'], 'source_line': record['source_line'],
                            'target_qualified_name': record['expected_qualified_name'],
                            'target_symbol': symbol, 'runtime_dispatch_verified': False,
                            'binding': record.get('target_binding', 'written_declared_type_not_runtime_dispatch'),
                            'query_sha256': record.get('query_sha256', []),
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
