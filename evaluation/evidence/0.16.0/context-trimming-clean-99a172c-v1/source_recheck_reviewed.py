from pathlib import Path
import hashlib
import importlib.util
import json
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'control'
BEFORE = BASE / 'control'
AFTER = BASE / 'control'
OUTPUT = BASE / 'source-selection-reviewed'
OUTPUT.mkdir()
sys.path.insert(0, str(BEFORE))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()

def module(root, name):
    spec = importlib.util.spec_from_file_location(name, root / 'scripts/context_pack.py')
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result

def canonical_reason(reason):
    parts = []
    for part in reason.split(' | '):
        match = re.fullmatch(r'Exact identifier overlap: ([a-z0-9_, ]+) \(file content\)', part)
        if match:
            names = match.group(1).split(', ')
            assert all(re.fullmatch(r'[a-z0-9_]+', name) for name in names)
            part = 'Exact identifier overlap: ' + ', '.join(sorted(names)) + ' (file content)'
        parts.append(part)
    return ' | '.join(parts)

def canonical_rankings(rankings):
    return [dict(item, reason=canonical_reason(item['reason'])) for item in rankings]

assert canonical_reason('Exact identifier overlap: mod, modulo (file content)') == canonical_reason('Exact identifier overlap: modulo, mod (file content)')
assert canonical_reason('Exact identifier overlap: mod (file content)') != canonical_reason('Exact identifier overlap: modulo (file content)')
assert canonical_rankings([{'path': 'a', 'score': 1, 'reason': 'same'}]) != canonical_rankings([{'path': 'b', 'score': 1, 'reason': 'same'}])
assert canonical_rankings([{'path': 'a', 'score': 1, 'reason': 'same'}]) != canonical_rankings([{'path': 'a', 'score': 2, 'reason': 'same'}])

modules = [('after', AFTER, module(AFTER, 'after_source_ranker'))]
cached = json.loads((ROOT / 'evaluation/evidence/0.16.0/context-trimming-development-v1/source-selection-final/report.json').read_text())
expected_commit = '99a172c19acdb22f2e1f045be91a5b953e9ba1d2'
assert git(ROOT, 'rev-parse', 'HEAD') == expected_commit and not git(ROOT, 'status', '--porcelain=v1')
cases = [
    ('fe', Path('/private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/repair-cycle-input.json')),
    ('be', Path('/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/repair-cycle-input.json')),
]
branches = [
    ('branch-3.1', Path('/private/tmp/cirrodata-v015-doris31-7f5ba43'), Path('/private/tmp/cirrodata-v015-intake-fWaWv0/replay31/repo-index')),
    ('branch-4.0', Path('/private/tmp/cirrodata-heldout-doris40-bc8ea1b'), Path('/private/tmp/cirrodata-heldout-screen-jwsNQ6/replay40/repo-index')),
    ('branch-4.1', Path('/private/tmp/cirrodata-v016-trimming.g9HadO/doris41'), Path('/private/tmp/cirrodata-v015-intake-fWaWv0/replay/repo-index')),
]
producer_paths = ['scripts/context_pack.py', 'scripts/routing_identifiers.py', 'scripts/localization_rules.py', 'knowledge-map/localization-rules.yaml']
producer_hashes = {label: {p: sha(control / p) for p in producer_paths} for label, control, _ in modules}
producer_hashes['before'] = cached['producer_files_sha256']['after']
assert all(sha(BEFORE / p) == value for p, value in producer_hashes['before'].items())
rows = []
for branch, repo, index in branches:
    before_state = {'head': git(repo, 'rev-parse', 'HEAD'), 'status': git(repo, 'status', '--porcelain=v1')}
    assert before_state['status'] == ''
    records = [json.loads(line) for line in (index / 'files.jsonl').read_text().splitlines() if line.strip()]
    symbols = [json.loads(line) for line in (index / 'symbols.jsonl').read_text().splitlines() if line.strip()]
    files_hash = {name: sha(index / name) for name in ('summary.json', 'files.jsonl', 'symbols.jsonl')}
    for family, input_path in cases:
        original_hash = sha(input_path)
        query = json.loads(input_path.read_text())['query']
        row = {'branch': branch, 'family': family, 'baseline': before_state['head'],
               'input_sha256': original_hash, 'query_sha256': hashlib.sha256(query.encode()).hexdigest(),
               'existing_index_sha256': files_hash, 'index_rebuilt': False, 'runs': {}}
        previous = next(item for item in cached['cases'] if item['branch'] == branch and item['family'] == family)
        for key in ('baseline', 'input_sha256', 'query_sha256', 'existing_index_sha256'):
            assert row[key] == previous[key]
        row['runs']['before'] = previous['runs']['after']
        for label, control, ranker in modules:
            plan = {'task': {'query': query, 'task_type': 'bugfix'}, 'candidate_root_causes': [],
                    'patch_permission': {'status': 'investigation_only'}}
            arguments = (repo, records, [], ranker.tokenize(query), [], ranker.build_symbol_map(symbols), plan, 11, 65536)
            diagnostics = {}
            selected = ranker.select_candidate_files(*arguments, **({'selection_diagnostics': diagnostics} if label == 'after' else {}))
            protected = set(diagnostics.get('direct_evidence_paths', [])) | set(diagnostics.get('protected_selected_paths', []))
            selected, companions = ranker.expand_direct_cpp_include_companions(
                repo, selected, {item['path']: item for item in records}, 11, 65536,
                **({'protected_paths': protected} if label == 'after' else {}))
            row['runs'][label] = {'control_commit': git(control, 'rev-parse', 'HEAD'),
                'control_dirty': bool(git(control, 'status', '--porcelain=v1')),
                'rankings': [{'path': path, 'score': score[0], 'reason': score[4], 'source': score[3],
                              'blob_id': git(repo, 'rev-parse', f'HEAD:{path}'), 'sha256': sha(repo / path)}
                             for path, _, score in selected], 'selection_diagnostics': diagnostics,
                'direct_include_companions': companions,
                'source_read_bytes': sum(min((repo / path).stat().st_size, 65536) for path, _, _ in selected)}
            assert len(selected) <= 11
        for key in ('rankings', 'selection_diagnostics', 'direct_include_companions', 'source_read_bytes'):
            if key == 'rankings':
                row['raw_rankings_identical'] = row['runs']['before'][key] == row['runs']['after'][key]
                assert canonical_rankings(row['runs']['before'][key]) == canonical_rankings(row['runs']['after'][key]), (branch, family, key)
                continue
            assert row['runs']['before'][key] == row['runs']['after'][key], (branch, family, key)
        assert original_hash == sha(input_path)
        rows.append(row)
        print(branch, family, len(row['runs']['before']['rankings']), '->', len(row['runs']['after']['rankings']), flush=True)
    assert before_state == {'head': git(repo, 'rev-parse', 'HEAD'), 'status': git(repo, 'status', '--porcelain=v1')}
    assert files_hash == {name: sha(index / name) for name in files_hash}
assert producer_hashes['after'] == {p: sha(AFTER / p) for p in producer_paths}
assert producer_hashes['before'] == {p: sha(BEFORE / p) for p in producer_paths}
assert git(ROOT, 'rev-parse', 'HEAD') == expected_commit and not git(ROOT, 'status', '--porcelain=v1')
report = {'purpose': 'clean_committed_recheck_of_existing_three_branch_source_selection',
          'control_commit': expected_commit, 'control_clean_before_after': True,
          'comparison_policy': 'Only comma-separated exact-identifier file-content display order is normalized; paths, ordered rankings, scores, source, blobs, hashes and all other text stay exact.',
          'raw_development_and_clean_rankings_preserved': True,
          'raw_rankings_identical': all(row['raw_rankings_identical'] for row in rows),
          'authoritative': False, 'producer_files_sha256': producer_hashes, 'cases': rows,
          'source_and_frozen_inputs_unchanged': True, 'allowed_files': [], 'required_tests': [],
          'authorization_evaluated': False, 'runtime_execution': False, 'independent_held_out': False,
          'claim': 'Clean committed source-selection diagnostics match the frozen development result; reused hashed indexes, no accuracy, branch qualification or test-runner claim.'}
(OUTPUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
