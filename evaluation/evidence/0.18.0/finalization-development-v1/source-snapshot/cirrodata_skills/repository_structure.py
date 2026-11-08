"""Experimental read-only structure and investigation seeds, not a Manifest producer.

No routing policy is consulted. Lexical include/import and directory membership
are navigation evidence only: neither resolves calls nor establishes ownership.
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from .localization_investigation import git_output
from .qualification import QualificationError

LANGUAGES = {'.java': 'java', '.cpp': 'cpp', '.cc': 'cpp', '.c': 'c', '.h': 'header',
             '.hpp': 'header', '.proto': 'protobuf', '.thrift': 'thrift', '.groovy': 'groovy', '.sql': 'sql'}
BUILD_FILES = {'CMakeLists.txt', 'pom.xml', 'BUILD', 'BUILD.bazel', 'build.gradle', 'Makefile'}
REFERENCES = re.compile(r'^\s*(?:#\s*include\s*[<"]([^>"\n]+)[>"]|import\s+(?:static\s+)?([\w.]+)\s*;)', re.M)


def repository_structure(repo: Path, commit: str, *, max_files: int = 64,
                         max_blob_bytes: int = 65536, max_bytes: int = 262144) -> dict:
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise QualificationError('structure requires an exact commit, not a moving ref')
    if not 1 <= max_files <= 256 or not 1 <= max_blob_bytes <= 262144 or not 1 <= max_bytes <= 1048576:
        raise QualificationError('structure inspection budget is outside supported bounds')
    resolved = git_output(repo, 'rev-parse', '--verify', commit + '^{commit}').decode().strip()
    if resolved != commit:
        raise QualificationError('structure commit mismatch')
    tree = git_output(repo, 'rev-parse', commit + '^{tree}').decode().strip()
    nodes, skipped = {}, []
    for row in git_output(repo, 'ls-tree', '-r', '-z', commit).split(b'\0'):
        if not row:
            continue
        metadata, raw_path = row.split(b'\t', 1)
        mode, kind, blob = metadata.decode().split()
        path = raw_path.decode('utf-8', errors='strict')
        if mode not in {'100644', '100755'} or kind != 'blob':
            skipped.append({'path': path, 'reason': 'non_regular_tree_entry'})
            continue
        parts = PurePosixPath(path)
        language = LANGUAGES.get(parts.suffix, 'unsupported')
        role = ('build' if parts.name in BUILD_FILES else
                'protocol' if language in {'protobuf', 'thrift'} else
                'test' if any(p in {'test', 'tests', 'regression-test'} for p in parts.parts) else 'source')
        nodes[path] = {'path': path, 'blob_id': blob, 'language': language, 'role': role,
                       'module_hint': parts.parts[0] if len(parts.parts) > 1 else '.',
                       'inspection': 'not_inspected'}
    builds = {}
    for path, node in nodes.items():
        if node['role'] == 'build':
            builds.setdefault(str(PurePosixPath(path).parent), []).append(path)
    edges = []
    for path in nodes:
        ancestors = PurePosixPath(path).parents
        for parent in ancestors:
            matches = sorted(builds.get(str(parent), []))
            if matches:
                edges.extend({'source': path, 'target': target, 'kind': 'nearest_build_directory',
                              'confidence': 'directory_only'} for target in matches if path != target)
                break
    eligible = [p for p, n in nodes.items() if n['language'] in {'java', 'cpp', 'c', 'header'}]
    # Round-robin modules to avoid spending the entire budget in the first directory.
    buckets = {}
    for path in sorted(eligible):
        buckets.setdefault(nodes[path]['module_hint'], []).append(path)
    order = []
    for index in range(max((len(v) for v in buckets.values()), default=0)):
        order.extend(buckets[key][index] for key in sorted(buckets) if index < len(buckets[key]))
        if len(order) >= max_files:
            break
    consumed = 0
    references = []
    for path in order[:max_files]:
        node = nodes[path]
        size = int(git_output(repo, 'cat-file', '-s', node['blob_id']))
        if size > max_blob_bytes or consumed + size > max_bytes:
            node['inspection'] = 'deferred_budget'
            continue
        raw = git_output(repo, 'cat-file', 'blob', node['blob_id'])
        consumed += len(raw)
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            node['inspection'] = 'unsupported_encoding'
            continue
        node['inspection'] = 'lexical_only'
        for match in REFERENCES.finditer(text):
            token = match.group(1) or match.group(2).replace('.', '/') + '.java'
            matches = sorted(p for p in nodes if p == token or p.endswith('/' + token))
            references.append({'source': path, 'line': text.count('\n', 0, match.start()) + 1,
                               'reference': token, 'candidate_targets': matches,
                               'resolution': 'unique_lexical_path' if len(matches) == 1 else
                                             'ambiguous' if matches else 'unresolved',
                               'semantic_resolution': 'not_evaluated'})
    return {'baseline_commit': commit, 'tree_id': tree, 'nodes': list(nodes.values()),
            'directory_edges': edges, 'references': references, 'skipped': skipped,
            'budget': {'max_files': max_files, 'max_blob_bytes': max_blob_bytes, 'max_bytes': max_bytes,
                       'read_bytes': consumed, 'eligible_files': len(eligible),
                       'inspected_files': sum(n['inspection'] == 'lexical_only' for n in nodes.values()),
                       'incomplete': any(nodes[p]['inspection'] != 'lexical_only' for p in eligible)},
            'complete_semantic_graph': False, 'allowed_files': [], 'required_tests': [],
            'automatic_mutation_authorized': False}


def investigation_hypotheses(structure: dict, anchors: list[str]) -> dict:
    """Retain competing navigation directions; no score selects a root cause."""
    nodes = {node['path']: node for node in structure['nodes']}
    unknown = sorted(set(anchors) - nodes.keys())
    seeds = set(anchors) & nodes.keys()
    relations = [r for r in structure['references'] if r['source'] in seeds or seeds.intersection(r['candidate_targets'])]
    related = seeds | {r['source'] for r in relations} | {p for r in relations for p in r['candidate_targets']}
    groups = {}
    for path in sorted(related):
        groups.setdefault(nodes[path]['module_hint'], []).append(path)
    return {'baseline_commit': structure['baseline_commit'], 'tree_id': structure['tree_id'],
            'hypotheses': [{'module_hint': module, 'source_paths': paths,
                            'status': 'unconfirmed_navigation_hypothesis',
                            'counterevidence': 'not_checked',
                            'next_check': 'Inspect symbol responsibility and seek evidence excluding competing modules'}
                           for module, paths in sorted(groups.items())],
            'unresolved_anchors': unknown, 'relation_evidence': relations,
            'inspection_incomplete': structure['budget']['incomplete'],
            'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False}
