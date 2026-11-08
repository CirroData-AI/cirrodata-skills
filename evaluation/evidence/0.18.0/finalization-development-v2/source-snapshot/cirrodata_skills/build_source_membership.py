"""Inverse checks for explicit files, not expansion of over-budget CMake globs."""
import fnmatch
import json
from pathlib import PurePosixPath
import posixpath
import subprocess

FILE_LIMIT = 8


def safe_path(value):
    path = PurePosixPath(value)
    return (not path.is_absolute() and '..' not in path.parts and str(path) == value
            and '/' in value and '\\' not in value and not any(c in value for c in '$*?{}<>:')
            and not any(ord(c)<32 for c in value))


def pattern_matches(record, path):
    pattern = posixpath.normpath(posixpath.join(posixpath.dirname(record['path']), record['literal_path']))
    parent, _, name = pattern.rpartition('/')
    if pattern.startswith(('../', '/')) or any(c in parent for c in '*?['):
        return False
    return ((path.startswith(parent + '/') if parent else True)
            and (record.get('recursive') or str(PurePosixPath(path).parent) == (parent or '.'))
            and fnmatch.fnmatchcase(PurePosixPath(path).name, name))


def explicit_memberships(repo, index, baseline, records, keys, *, limit):
    if type(limit) is not int or not 0<=limit<=32:
        raise ValueError('explicit membership record budget must be 0..32')
    requested = sorted({key for key in keys if safe_path(key)})
    truncated = len(requested) > FILE_LIMIT
    requested = requested[:FILE_LIMIT]
    if not requested:
        return [], truncated
    if not limit:
        return [], True
    tree = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), 'ls-tree', '-z',
        baseline, '--', *requested])
    blobs = {}
    for row in tree.split(b'\0'):
        if not row:
            continue
        meta, path = row.split(b'\t', 1)
        mode, kind, blob = meta.split()
        if mode in (b'100644', b'100755') and kind == b'blob' and path.decode() in requested:
            blobs[path.decode()] = blob.decode()
    test_path = index / 'tests.jsonl'
    if test_path.stat().st_size > 16777216:
        raise ValueError('test registration metadata exceeds 16 MiB; preserve the bounded investigation')
    tests = {row['path']: row.get('registration_anchors', []) for row in
             (json.loads(line) for line in test_path.read_text().splitlines() if line) if row['path'] in blobs}
    local = {}
    for record in records:
        if record['kind'].startswith('build_'):
            local.setdefault(record['path'], []).append(record)
    result = []
    for path, blob in blobs.items():
        for cmake, declarations in local.items():
            owners = [r for r in declarations if r['kind'] == 'build_target_declaration'
                      and r.get('target_command') == 'add_executable']
            for owner in owners:
                if sum(r['kind'] == 'build_target_declaration' and r['symbol'] == owner['symbol']
                       for r in declarations) != 1:
                    continue
                uses = [r for r in declarations if r['symbol'] == owner['symbol']
                        and r['kind'] in ('build_file_reference', 'build_variable_reference')
                        and r.get('reference_role', 'source_values') == 'source_values']
                for use in uses:
                    origins = [use]
                    if use['kind'] == 'build_variable_reference':
                        origins = [value for definition in use['targets'] for value in declarations
                            if value['byte_offset'] == definition['byte_offset'] and value['symbol'] == definition['symbol']
                            and value['kind'] in ('build_variable_file_reference', 'build_source_pattern')]
                    for origin in origins:
                        matched = (pattern_matches(origin, path) if origin['kind'] == 'build_source_pattern' else
                                   any(t['path'] == path and t['blob_id'] == blob for t in origin['targets']))
                        if not matched:
                            continue
                        if len(result) == limit:
                            truncated = True
                            continue
                        anchors = tests.get(path, [])[:8]
                        exclusions = [r for r in declarations if (r['kind'] == 'build_source_exclusion'
                                      or r.get('reference_role')=='source_exclusion')
                                      and r['symbol'] == origin['symbol']]
                        matched_exclusions=[]
                        for exclusion in exclusions:
                            possible=[exclusion]
                            if exclusion.get('target_variable'):
                                possible=[v for d in exclusion['targets'] for v in declarations
                                    if v['byte_offset']==d['byte_offset'] and v['symbol']==d['symbol']
                                    and v['kind'] in ('build_variable_file_reference','build_source_pattern')]
                            if any(pattern_matches(v,path) if v['kind']=='build_source_pattern' else
                                   any(t['path']==path and t['blob_id']==blob for t in v['targets']) for v in possible):
                                matched_exclusions.append(exclusion)
                        result.append({**owner, 'kind': 'build_explicit_file_membership', 'key': path.lower(),
                            'targets': [{'path': path, 'blob_id': blob, 'symbol': a['name'], 'line': a['line'],
                                         'byte_offset': a['byte_offset'], 'kind': 'gtest_registration_candidate'}
                                        for a in anchors] or [{'path': path, 'blob_id': blob, 'symbol': PurePosixPath(path).stem,
                                            'line': 1, 'byte_offset': 0, 'kind': 'literal_file_target'}],
                            'resolution': 'lexical_candidates', 'semantic_resolution': 'not_evaluated',
                            'configuration_status': 'not_evaluated', 'test_coverage_status': 'not_evaluated',
                            'membership_basis': 'single_explicit_file_not_glob_enumeration',
                            'whole_glob_gap': origin.get('target_gap'),
                            'membership_status':'pattern_candidate_requires_configuration_and_exclusion_review',
                            'registration_anchors': anchors,
                            'provenance_steps': [{k: r[k] for k in
                                ('path','blob_id','byte_offset','kind','symbol','build_conditions') if k in r}
                                for r in (owner, use, origin)],
                            'exclusion_candidates': [{k: r[k] for k in
                                ('path','blob_id','byte_offset','literal_path','build_conditions','target_variable') if k in r}
                                for r in exclusions[:8]],
                            'exclusions_truncated':len(exclusions)>8,
                            'matching_exclusion_candidates':[{k:r[k] for k in
                                ('path','blob_id','byte_offset','literal_path','build_conditions','target_variable') if k in r}
                                for r in matched_exclusions[:8]],
                            'query_matches': [path], 'match_basis': 'explicit_file_inverse_membership'})
    return result, truncated
