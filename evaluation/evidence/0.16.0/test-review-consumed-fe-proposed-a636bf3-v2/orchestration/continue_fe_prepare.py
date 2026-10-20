from pathlib import Path
import json
import os
import subprocess
import sys

base = Path(__file__).resolve().parent
control, workspace, repo = base / 'control', base / 'fe', base / 'fe-baseline'
report = json.loads((workspace / 'report.json').read_text())
run_id = report['run_id']
run = workspace / 'runs' / run_id
assert not (run / 'agent-patch-loop/loop-state.json').exists()
environment = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(control))
environment.pop('PYTHONPATH', None)
for target, name, extra in [
    ('apply-patch-plan', '25-approved-manifest-corrected.log', ['APPLY_PATCH_ARGS=--localization-review ' + str(run / 'localization-review/approved-review.json')]),
    ('validate-artifacts-strict', '26-approved-strict.log', ['ARTIFACT_PROFILE=patch-ready']),
    ('candidate-cycle', '27-candidate-prepare.log', ['CANDIDATE_CYCLE_ACTION=prepare'])]:
    command = [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(workspace), target,
               f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={report["baseline"]}', *extra]
    with (workspace / name).open('x') as log:
        result = subprocess.run(command, cwd=control, env=environment, stdout=log, stderr=subprocess.STDOUT)
    assert result.returncode == 0, name
    if target == 'apply-patch-plan':
        manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
        assert len(manifest['allowed_files']) == 1 and len(manifest['allowed_test_files']) == 4
        assert manifest['inputs']['localization_review'] == str(run / 'localization-review/approved-review.json')
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
print('FE approved narrowing consumed and immutable Candidate attempt prepared')
