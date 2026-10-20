from pathlib import Path
import json
import os
import subprocess
import sys

temporary = Path(__file__).resolve().parent
role = sys.argv[1]
control = temporary / 'control'
workspace = temporary / role
report = json.loads((workspace / 'report.json').read_text())
run_id, baseline = report['run_id'], report['baseline']
run = workspace / 'runs' / run_id
repo = temporary / f'{role}-baseline'
token = {'fe': '866191f08b844fcd354301907df0f782704fb9026a2d6c0f44039009413c4801',
         'be': '81ce05fc1841a5a2158ca4a9ee61745c2d7966e35a1446bdd9196ce3c2fc1ccc'}[role]
assert report['review_token'] == token
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
environment = dict(os.environ)
environment['CIRRODATA_SKILLS_ROOT'] = str(control)
environment.pop('PYTHONPATH', None)
environment['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
environment['PATH'] = environment['JAVA_HOME'] + '/bin:' + environment.get('PATH', '')
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
def execute(arguments, name):
    with (workspace / name).open('x') as log:
        result = subprocess.run([*cli, *arguments], cwd=control, env=environment, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{role} {name} failed: {result.returncode}')
options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}']
def make(target, name, extra=()):
    execute(['make', '--workspace', str(workspace), target, *options, *extra], name)
execute(['bootstrap-check', '--workspace', str(workspace), '--run-id', run_id,
         '--repo', str(repo), '--base-ref', baseline], '20-bootstrap-check.log')
execute(['replay', 'review-approve', '--workspace', str(workspace), '--run-id', run_id,
         '--approval-token', token, '--reviewer', 'kingstar158'], '21-review-approved.log')
make('apply-patch-plan', '22-approved-manifest.log',
     ['APPLY_PATCH_PLAN_ARGS=--localization-review ' + str(run / 'localization-review/approved-review.json')])
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
assert len(manifest['allowed_files']) == 1
assert len(manifest['required_tests']) == (2 if role == 'fe' else 1)
make('validate-artifacts-strict', '23-approved-strict.log', ['ARTIFACT_PROFILE=patch-ready'])
make('candidate-cycle', '24-candidate-prepare.log', ['CANDIDATE_CYCLE_ACTION=prepare'])
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
print(role, 'approved review consumed; Candidate attempt prepared; no source mutation')
