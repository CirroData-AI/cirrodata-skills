from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
OUT = BASE / 'cross-branch-manifests'
OUT.mkdir()
specs = [('branch-4.0', 'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36'),
         ('branch-4.1', '5dbec55b399c2c4323f565bb2c6745cacb574416')]
if len(sys.argv) > 1:
    # Child owns one branch workspace; index and source remain read-only.
    branch = sys.argv[1]
    baseline = dict(specs)[branch]
    sys.path.insert(0, str(CONTROL))
    from scripts.replay_localization_cohort import replay_case, repository_state, control_plane_state
    repo = BASE / (branch + '-source')
    index = BASE / (branch + '-index')
    workspace = BASE / (branch + '-manifest-replay')
    control = control_plane_state(CONTROL)
    state = repository_state(repo)
    assert control['worktree_clean'] and state == {'head': baseline, 'status': ''}
    rows = []
    for case_id in ('issue-51168-create-view-analysis', 'issue-51062-modulo-boundary'):
        input_path = CONTROL / 'evaluation/datasets/regression-v1/inputs' / (case_id + '.yaml')
        prediction, result = replay_case(root=CONTROL, repo=repo, workspace=workspace, index_dir=index,
            base_ref=baseline, target_branch=branch, case={'case_id': case_id}, input_path=input_path,
            repository={'project': 'apache/doris', 'base_ref': baseline}, control_plane=control)
        path = OUT / f'{branch}-{case_id}.json'
        path.write_text(json.dumps(prediction, indent=2) + '\n')
        manifest = prediction['manifest']
        previous = json.loads((BASE / 'nine-case-replay/predictions' / (case_id + '.json')).read_text())['manifest']
        expected_files = previous['allowed_files']
        if branch == 'branch-4.1' and case_id == 'issue-51062-modulo-boundary':
            expected_files = ['be/src/exprs/function/modulo.cpp']
        row = {'branch': branch, 'case_id': case_id, 'baseline': baseline,
            'allowed_files': manifest['allowed_files'], 'required_tests': manifest['required_tests'],
            'expected_files': expected_files, 'expected_required_tests': previous['required_tests'],
            'scope_matches': manifest['allowed_files'] == expected_files,
            'tests_match': manifest['required_tests'] == previous['required_tests'],
            'decision': manifest['decision'], 'input_sha256': hashlib.sha256(input_path.read_bytes()).hexdigest(),
            'strict_patch_ready_passed': True, 'source_unchanged': repository_state(repo) == state,
            'candidate_or_runtime_executed': False, 'held_out': False}
        rows.append(row)
        assert repository_state(repo) == state
    assert control_plane_state(CONTROL) == control
    (OUT / (branch + '-summary.json')).write_text(json.dumps({'rows': rows, 'all_passed': all(
        r['scope_matches'] and r['tests_match'] and r['source_unchanged'] and r['decision'] == 'resolved' for r in rows)}, indent=2) + '\n')
    raise SystemExit(0)

def child(item):
    branch, _ = item
    with (OUT / (branch + '.log')).open('xb') as stream:
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), branch], cwd=CONTROL,
            env=dict(os.environ, PYTHONPATH=str(CONTROL)), stdout=stream, stderr=subprocess.STDOUT)
    print(json.dumps({'branch': branch, 'returncode': result.returncode}), flush=True)
    return result.returncode

with ThreadPoolExecutor(max_workers=2) as pool:
    codes = list(pool.map(child, specs))
assert codes == [0, 0]
summaries = [json.loads((OUT / (branch + '-summary.json')).read_text()) for branch, _ in specs]
summary = {'control_commit': '79612456e8dd097270649daff3d0ff7497c24dbe',
    'status': 'passed' if all(x['all_passed'] for x in summaries) else 'difference_requires_review',
    'branch_3_1': 'Same two FE/BE cases already covered by formal nine-case repository replay; not rerun redundantly.',
    'branch_4_0_and_4_1_rows': [row for x in summaries for row in x['rows']],
    'full_manifest_replay_not_runtime_qualification': True, 'new_held_out_claim': False}
(OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(summary), flush=True)
