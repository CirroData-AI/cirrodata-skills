"""Bounded same-file CMake test/source provenance, never assertion coverage."""
from collections import defaultdict

TEST_SOURCE_LIMIT = 32


def test_source_candidates(records):
    by_path = defaultdict(list)
    for record in records:
        if record['kind'].startswith('build_'):
            by_path[record['path']].append(record)
    result = []
    truncated = False
    for test in records:
        if test['kind'] != 'build_test_reference':
            continue
        local = by_path[test['path']]
        targets = test['targets']
        if len(targets) != 1:
            continue
        executable = targets[0]
        # Keep at most one explicit linked-library hop. Multiple declarations,
        # external targets, macros and variable-based link names stay unknown.
        owners = [(executable, [])]
        for link in local:
            if (link['kind'] == 'build_target_reference' and link['symbol'] == executable['symbol']
                    and len(link['targets']) == 1 and link['targets'][0]['path'] == test['path']
                    and link['targets'][0]['symbol'] != executable['symbol']):
                owners.append((link['targets'][0], [link]))
        for owner, links in owners:
            for source in local:
                if source['symbol'] != owner['symbol'] or source['kind'] not in (
                        'build_file_reference', 'build_variable_reference'):
                    continue
                if source.get('reference_role', 'source_values') != 'source_values':
                    continue
                candidates = [(source, [])]
                if source['kind'] == 'build_variable_reference':
                    candidates = [(value, [source]) for definition in source['targets'] for value in local
                        if value['byte_offset'] == definition['byte_offset']
                        and value['symbol'] == definition['symbol'] and value['kind'] in
                        ('build_variable_file_reference', 'build_source_pattern')]
                for value, variables in candidates:
                    for target in value['targets']:
                        if target['kind'] not in ('literal_file_target', 'glob_source_candidate'):
                            continue
                        if len(result) == TEST_SOURCE_LIMIT:
                            truncated = True
                            continue
                        chain = [test, *links, *variables, value]
                        result.append({**test, 'kind': 'build_test_source_candidate', 'targets': [target],
                            'resolution': 'lexical_candidates', 'semantic_resolution': 'not_evaluated',
                            'link_basis': 'explicit_same_file_test_target_source_provenance',
                            'configuration_status': 'not_evaluated', 'test_coverage_status': 'not_evaluated',
                            'provenance_steps': [{'path': r['path'], 'blob_id': r['blob_id'],
                                'byte_offset': r['byte_offset'], 'kind': r['kind'], 'symbol': r['symbol'],
                                'build_conditions': r.get('build_conditions', [])} for r in chain],
                            'via_targets': [executable['symbol']] + ([owner['symbol']] if links else [])})
    return result, truncated
