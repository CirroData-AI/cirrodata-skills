from pathlib import Path
import json
import os
import subprocess
import sys

base = Path(__file__).resolve().parent
control, workspace, repo = base / 'control', base / 'be-v4', base / 'be-baseline'
run_id = 'v016-be-modulo-test-review-v4'
baseline = '5dbec55b399c2c4323f565bb2c6745cacb574416'
run = workspace / 'runs' / run_id
receipt = run / 'localization-review/approved-review.json'
assert not receipt.exists() and not (run / 'agent-patch-loop').exists()
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
environment = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(control))
environment.pop('PYTHONPATH', None)
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
def execute(args, log_name):
    with (workspace / log_name).open('x') as log:
        result = subprocess.run([*cli, *args], cwd=control, env=environment, stdout=log, stderr=subprocess.STDOUT)
    assert result.returncode == 0, log_name
options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}']
execute(['bootstrap-check', '--workspace', str(workspace), '--run-id', run_id, '--repo', str(repo), '--base-ref', baseline], '20-bootstrap-check.log')
execute(['replay', 'review-approve', '--workspace', str(workspace), '--run-id', run_id,
    '--approval-token', '06dbec9ec5ab65fb936e67da7d9c0f3001bed4def654a633d0b1fe213cd4a813', '--reviewer', 'kingstar158'], '21-review-approved.log')
execute(['make', '--workspace', str(workspace), 'apply-patch-plan', *options,
    'APPLY_PATCH_ARGS=--localization-review ' + str(receipt)], '22-approved-manifest.log')
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
assert manifest['inputs']['localization_review'] == str(receipt)
assert len(manifest['allowed_files']) == 1
assert len(manifest['required_tests']) == 1 and len(manifest['allowed_test_files']) == 2
execute(['make', '--workspace', str(workspace), 'validate-artifacts-strict', *options, 'ARTIFACT_PROFILE=patch-ready'], '23-approved-strict.log')
execute(['make', '--workspace', str(workspace), 'candidate-cycle', *options, 'CANDIDATE_CYCLE_ACTION=prepare'], '24-candidate-prepare.log')
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
print('BE v4 receipt consumed and manifest lineage verified before immutable Candidate preparation')
