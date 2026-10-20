from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
REPO = BASE / 'doris41-readonly'
WORK = BASE / 'fresh41-workspace'
OUTPUT = BASE / 'branch-recheck-fresh41'
OUTPUT.mkdir()
sys.path.insert(0, str(CONTROL))
from scripts.validate_artifact_contract import validate_path

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
expected = 'd9ff91e118989cd2162a673281ea4b7f37436981'
baseline = '5dbec55b399c2c4323f565bb2c6745cacb574416'
assert git(CONTROL, 'rev-parse', 'HEAD') == expected and not git(CONTROL, 'status', '--porcelain=v1')
assert git(REPO, 'rev-parse', 'HEAD') == baseline and not git(REPO, 'status', '--porcelain=v1')
cases = [
    ('/private/tmp/cirrodata-v015-intake-fWaWv0/replay', 'community-68722-v1', 'community-68722'),
    ('/private/tmp/cirrodata-v015-intake-fWaWv0/replay', 'community-69062-v1', 'community-69062'),
    ('/private/tmp/cirrodata-v016-assertion-responsibility-mAKuC8/replay', 'static-sql-normal-cdf-v1', 'controlled-normal-cdf'),
]
rows = []
for workspace, old_id, name in cases:
    original = Path(workspace) / 'runs' / old_id / 'repair-cycle-input.json'
    original_hash = sha(original)
    contract = json.loads(original.read_text())
    run_id = old_id + '-d9ff91e'
    inputs = WORK / 'inputs' / run_id
    inputs.mkdir(parents=True)
    args = []
    for index, item in enumerate(contract['evidence']):
        source = Path(item['path'])
        assert source.is_file() and not source.is_symlink() and sha(source) == item['sha256']
        target = inputs / f'{index:02d}-{source.name}'
        shutil.copy2(source, target)
        args.extend(['--evidence', str(target)])
    command = [sys.executable, '-m', 'cirrodata_skills.cli', 'bootstrap', '--workspace', str(WORK),
               '--run-id', run_id, '--repo', str(REPO), '--base-ref', baseline, '--query', contract['query'], *args]
    result = subprocess.run(command, cwd=CONTROL, capture_output=True, text=True)
    (OUTPUT / f'{name}-bootstrap.log').write_text(result.stdout + result.stderr)
    assert result.returncode == 0, result.stderr
    new_contract = WORK / 'runs' / run_id / 'repair-cycle-input.json'
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', 'replay', 'investigate',
                             '--workspace', str(WORK), '--run-id', run_id], cwd=CONTROL, capture_output=True, text=True)
    (OUTPUT / f'{name}.stderr.log').write_text(result.stderr)
    assert result.returncode == 0, result.stderr
    report_path = OUTPUT / f'{name}.json'
    report_path.write_text(result.stdout)
    report = json.loads(result.stdout)
    assert validate_path(report_path, CONTROL / 'schemas')['status'] == 'pass'
    assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
    old = json.loads((CONTROL / 'evaluation/evidence/0.16.0/clean-50a7f03-investigation-v1' / f'{name}-clean-v1.json').read_text())
    comparable = {key: value for key, value in report.items() if key not in {'run_id', 'input_sha256'}}
    previous = {key: value for key, value in old.items() if key not in {'run_id', 'input_sha256'}}
    assert comparable == previous
    assert sha(original) == original_hash and report['input_sha256'] == sha(new_contract)
    shutil.copy2(new_contract, OUTPUT / f'{name}-new-binding.json')
    row = {'case': name, 'run_id': run_id, 'branch': 'branch-4.1', 'baseline': baseline,
           'original_binding_sha256': original_hash, 'new_binding_sha256': sha(new_contract),
           'report_sha256': sha(report_path), 'same_frozen_query_and_evidence_bytes': True,
           'same_result_except_new_run_and_input_binding': True, 'scope': report['review_assessment']['scope']['decision'],
           'tests': report['review_assessment']['tests']['decision'], 'budget': report['budget']}
    rows.append(row)
    print(json.dumps(row), flush=True)
assert not git(CONTROL, 'status', '--porcelain=v1') and not git(REPO, 'status', '--porcelain=v1')
manifest = {'authoritative': False, 'control_commit': expected, 'source_dirty': False,
            'control_clean_before_after': True, 'sparse_source_tree_baseline': baseline,
            'source_access': 'Read exact Git objects from a new sparse checkout; no build or source edits.',
            'original_dirty_repository_not_reset': True, 'prior_blocked_attempts_preserved': True,
            'cases': rows, 'all_passed': True, 'runtime_execution': False,
            'first_predictions_regenerated': False, 'independent_held_out': False,
            'semantic_correctness': 'not_evaluated', 'candidate_input': False,
            'setup_note': 'An initial checkout command ran before async clone completion and failed to read the tree; after clone completion the exact tree was verified and checkout succeeded. No source patch or product change.'}
(OUTPUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
