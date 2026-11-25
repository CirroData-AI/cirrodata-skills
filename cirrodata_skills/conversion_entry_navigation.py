"""Exact conversion entries and bounded metadata continuations, never body proof."""
from pathlib import PurePosixPath

from .file_roles import is_test_path
from .sql_problem_features import identifier_parts


def primary_calls(features):
    return sorted({call.lower() for op in features['operations']
                   if op['id'] == 'type_conversion' and op.get('retrieval_priority', 0) == 0
                   for call in op.get('calls', [])})


def candidates(features, anchors, declarations, indexed_files, literal_includes=None):
    calls = set(primary_calls(features))
    types = set(features['conversion_target_types'][:4])
    if not calls or not types:
        return {}, {'status': 'not_primary_typed_conversion', 'source_bytes_read': 0}
    roots = {}
    for anchor in anchors:
        if (anchor['kind'] == 'function_execution' and anchor['key'] in calls
                and not is_test_path(anchor['path'])):
            roots.setdefault(anchor['path'], []).append({'symbol': anchor['symbol'],
                'line': anchor['line'], 'kind': 'literal_execution_name', 'blob_id': anchor['blob_id']})
    for path, rows in declarations.items():
        if path.endswith('.java') and not is_test_path(path):
            for row in rows:
                if row['kind'] == 'class' and row['name'].lower() in calls:
                    roots.setdefault(path, []).append({'symbol': row['name'], 'line': row['line'],
                        'kind': 'exact_operation_type', 'extraction_method': row['extraction_method']})
    ordered = sorted(roots)
    result = {}
    for path in ordered[:4]:
        result[path] = {'operation_id': 'type_conversion', 'operation_tokens': sorted(calls),
            'retrieval_priority': 0, 'score': 0, 'conversion_navigation_rank': 0,
            'confidence': 'exact_indexed_operation_entry_not_body_proof',
            'indexed_operation_entries': roots[path][:4], 'body_inspected': False,
            'operation_entries_truncated': len(roots[path]) > 4,
            'indexed_declarations': [],
            'runtime_dispatch_resolved': False}
    # Already-loaded file tokens are a lexical index, not observed calls. Only
    # unique out-of-line definition paths can become candidates; overload and
    # receiver resolution stay unknown. Generic methods without a target type
    # token (e.g. to_string) cannot donate navigation priority.
    qualified = {}
    for path, rows in declarations.items():
        if not path.endswith(('.cpp', '.cc')) or is_test_path(path):
            continue
        for row in rows:
            if row['kind'] in ('function', 'method') and '::' in row['name']:
                member = row['name'].rsplit('::', 1)[-1]
                if identifier_parts(member) & types:
                    qualified.setdefault(member, {}).setdefault(path, []).append(row)
    continued, ambiguous, include_gaps = {}, [], []
    for source in ordered[:4]:
        tokens = set(indexed_files.get(source, {}).get('tokens', []))
        included = {}
        for include in (literal_includes or {}).get(source, []):
            name = include['literal_path']
            part = PurePosixPath(name)
            if part.is_absolute() or '..' in part.parts or '\\' in name:
                continue
            local = str(PurePosixPath(source).parent / part)
            matches = ([local] if local in indexed_files else sorted(
                path for path in indexed_files if path == name or path.endswith('/' + name)))
            if len(matches) == 1:
                included[PurePosixPath(matches[0]).with_suffix('')] = {
                    'literal_path': name, 'header_path': matches[0],
                    'source_line': include['line']}
            else:
                include_gaps.append({'source_path': source, 'include': name,
                    'status': 'missing_or_ambiguous_indexed_include', 'candidate_count': len(matches)})
        for member, paths in sorted(qualified.items()):
            if member not in tokens:
                continue
            targets = [path for path in paths if path != source
                       and PurePosixPath(path).with_suffix('') in included]
            if len(targets) != 1:
                if targets:
                    ambiguous.append({'source_path': source, 'member': member,
                        'status': 'ambiguous_indexed_definition', 'candidate_count': len(targets),
                        'candidate_paths': sorted(targets)[:4]})
                continue
            path = targets[0]
            for row in paths[path][:4]:
                continued.setdefault(path, []).append({'source_path': source,
                    'indexed_token': member, 'symbol': row['name'], 'line': row['line'],
                    'indexed_include': included[PurePosixPath(path).with_suffix('')],
                    'extraction_method': row['extraction_method']})
    for path in sorted(continued)[:4]:
        if path in result:
            continue
        result[path] = {'operation_id': 'type_conversion', 'operation_tokens': sorted(calls),
            'retrieval_priority': 0, 'score': 0, 'conversion_navigation_rank': 1,
            'confidence': 'indexed_token_to_qualified_definition_not_call_proof',
            'indexed_declarations': [{'symbol': r['symbol'], 'line': r['line'],
                'extraction_method': r['extraction_method']} for r in continued[path][:4]],
            'indexed_token_origins': continued[path][:4], 'body_inspected': False,
            'origins_truncated': len(continued[path]) > 4,
            'receiver_binding': 'not_verified', 'runtime_dispatch_resolved': False}
    tests = sorted(path for path in indexed_files if path.endswith('.groovy')
                   and is_test_path(path)
                   and types <= identifier_parts(PurePosixPath(path).stem)
                   and calls & identifier_parts(PurePosixPath(path).stem)) if roots else []
    for path in tests[:4]:
        result[path] = {'operation_id': 'type_conversion', 'operation_tokens': sorted(calls),
            'retrieval_priority': 0, 'score': 0, 'conversion_navigation_rank': 1,
            'confidence': 'indexed_operation_type_test_name_not_assertion_proof',
            'indexed_declarations': [],
            'body_inspected': False, 'required_test_authority': False}
    return result, {'status': 'indexed_candidates_only', 'roots': ordered[:4],
        'roots_truncated': len(ordered) > 4, 'definition_paths': sorted(continued)[:4],
        'definitions_truncated': len(continued) > 4,
        'ambiguous_definitions': ambiguous[:16], 'ambiguities_truncated': len(ambiguous) > 16,
        'include_gaps': include_gaps[:16], 'include_gaps_truncated': len(include_gaps) > 16,
        'test_paths': tests[:4], 'tests_truncated': len(tests) > 4,
        'candidate_limit_per_kind': 4, 'source_bytes_read': 0,
        'extra_index_reads': 0, 'compiler_resolution_verified': False,
        'necessary_companions_inferred': False, 'required_test_authority': False}
