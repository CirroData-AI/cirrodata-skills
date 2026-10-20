from pathlib import Path
import hashlib
import json
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = 'd9ff91e118989cd2162a673281ea4b7f37436981'
OUTPUT = BASE / 'branch-recheck'
OUTPUT.mkdir()
sys.path.insert(0, str(CONTROL))
from scripts.validate_artifact_contract import validate_path

def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
assert git(CONTROL, 'rev-parse', 'HEAD') == EXPECTED
assert git(CONTROL, 'status', '--porcelain=v1') == ''
runs = [
    ('/private/tmp/cirrodata-v015-intake-fWaWv0/replay', 'community-68722-v1', 'community-68722', 'branch-4.1'),
    ('/private/tmp/cirrodata-v015-intake-fWaWv0/replay', 'community-69062-v1', 'community-69062', 'branch-4.1'),
    ('/private/tmp/cirrodata-v015-intake-fWaWv0/replay31', 'community-68722-b31-v1', 'community-68722-b31', 'branch-3.1'),
    ('/private/tmp/cirrodata-heldout-screen-jwsNQ6/replay40', 'heldout-63085-scientific-decimal-v1', 'issue-63085-b40', 'branch-4.0'),
    ('/private/tmp/cirrodata-v016-assertion-responsibility-mAKuC8/replay', 'static-sql-normal-cdf-v1', 'controlled-normal-cdf', 'branch-4.1'),
]
rows = []
for workspace, run_id, name, branch in runs:
    path = Path(workspace) / 'runs' / run_id / 'repair-cycle-input.json'
    before = sha(path)
    binding = json.loads(path.read_text())['repository']
    repo = Path(binding['path'])
    repo_before = {'head': git(repo, 'rev-parse', 'HEAD'), 'status': git(repo, 'status', '--porcelain=v1')}
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', 'replay', 'investigate',
                             '--workspace', workspace, '--run-id', run_id], cwd=CONTROL,
                            capture_output=True, text=True)
    (OUTPUT / f'{name}.stderr.log').write_text(result.stderr)
    row = {'name': name, 'run_id': run_id, 'branch': branch, 'input_sha256': before,
           'baseline': binding['base_sha'], 'returncode': result.returncode}
    if result.returncode:
        (OUTPUT / f'{name}.failure.log').write_text(result.stdout)
        row['status'] = 'blocked'
    else:
        report_path = OUTPUT / f'{name}.json'
        report_path.write_text(result.stdout)
        report = json.loads(result.stdout)
        assert validate_path(report_path, CONTROL / 'schemas')['status'] == 'pass'
        assert report['input_sha256'] == before and report['baseline_commit'] == binding['base_sha']
        assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
        previous = CONTROL / 'evaluation/evidence/0.16.0/clean-50a7f03-investigation-v1' / f'{name}-clean-v1.json'
        row.update(status='passed', report_sha256=sha(report_path),
                   identical_to_clean_50a7f03=json.loads(previous.read_text()) == report,
                   scope=report['review_assessment']['scope']['decision'],
                   tests=report['review_assessment']['tests']['decision'],
                   budget=report.get('budget', {}))
        assert row['identical_to_clean_50a7f03']
    assert sha(path) == before
    assert repo_before == {'head': git(repo, 'rev-parse', 'HEAD'), 'status': git(repo, 'status', '--porcelain=v1')}
    rows.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
assert git(CONTROL, 'rev-parse', 'HEAD') == EXPECTED and git(CONTROL, 'status', '--porcelain=v1') == ''
manifest = {'authoritative': False, 'control_commit': EXPECTED, 'source_dirty': False,
            'control_clean_before_after': True, 'purpose': 'read_only_3_branch_investigation_non_regression',
            'cases': rows, 'all_passed': all(row['status'] == 'passed' for row in rows),
            'input_and_source_worktrees_unchanged': True, 'runtime_execution': False,
            'first_predictions_regenerated': False, 'independent_held_out': False,
            'semantic_correctness': 'not_evaluated', 'candidate_input': False}
(OUTPUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
