from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
CONTROL = BASE / 'control'
WORKSPACE = BASE / 'replay'
RUN_ID = 'development-68716-41-v5'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = BASE / 'v5-executor-preflight-evidence'
DEST = ROOT / 'evaluation/evidence/0.17.0/executor-preflight-v5-c7ca9a7-v1'
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.run_status import build_status
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    assert not path.exists()
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
candidate = load(BASE / 'v5-candidate-evidence/candidate-report.json')
assert candidate['status'] == 'candidate_ready'
assert not (RUN / 'patch-execution').exists() and not OUT.exists() and not DEST.exists()
assert control_plane_state(CONTROL) == candidate['control'] and repository_state(REPO) == candidate['repository']
parents = {str(RUN / relative): sha(RUN / relative) for relative in [
    'patch-apply/patch-edit-manifest.json', 'patch-proposal/patch-proposal.json',
    'candidate-quality/candidate-quality-report.json', 'candidate/candidate.patch',
    'localization-review/approved-review.json', 'agent-patch-loop/attempts/attempt-01-decision.json']}
OUT.mkdir()
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
args = ['make', '--workspace', str(WORKSPACE), 'patch-executor-preflight', f'RUN_ID={RUN_ID}',
        f'CIRRODATA_REPO={REPO}', f'BASE_REF={candidate["repository"]["head"]}',
        f'PATCH_INPUT={RUN / "candidate/candidate.patch"}']
with (OUT / 'preflight.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args], cwd=CONTROL,
                            env=env, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0
paths = sorted((RUN / 'patch-execution').glob('*.json'))
assert len(paths) == 1, paths
path = paths[0]
preflight = load(path)
assert preflight['status'] == 'preflight_passed', preflight['status']
assert preflight['approval']['provided'] is False and preflight['approval']['matched'] is False
token = preflight['approval']['expected_token']
assert len(token) == 64
contract = validate_path(path, CONTROL / 'schemas')
assert contract['status'] == 'pass', contract
assert all(sha(Path(name)) == value for name, value in parents.items())
assert control_plane_state(CONTROL) == candidate['control'] and repository_state(REPO) == candidate['repository']
status = build_status(WORKSPACE, RUN_ID)
report = {'status': 'executor_preflight_passed_awaiting_human_approval', 'run_id': RUN_ID,
    'control': candidate['control'], 'repository': candidate['repository'], 'preflight_path': str(path),
    'preflight_sha256': sha(path), 'executor_token': token, 'approval_provided': False,
    'executor_apply_called': False, 'target_worktree_unchanged': True, 'parents_unchanged': parents,
    'runtime_executed': False, 'held_out_claim': False, 'release_ready_claim': False,
    'contract': contract, 'run_status': status, 'command': args}
dump(OUT / 'preflight-report.json', report)
shutil.copy2(Path(__file__), OUT / 'operator.py')
DEST.mkdir()
for source in sorted(OUT.iterdir()):
    shutil.copy2(source, DEST / source.name)
shutil.copytree(RUN / 'patch-execution', DEST / 'runs' / RUN_ID / 'patch-execution')
dump(DEST / 'archive-note.json', {'status': report['status'], 'classification': 'development; not held-out',
    'parent_candidate_archive': '../candidate-v5-c7ca9a7-v1',
    'authority': 'Read-only Executor preflight only. Printed token is a request for separate human approval, not an approval receipt.',
    'executor_apply_called': False, 'runtime_executed': False, 'release_ready_claim': False,
    'paths': 'Original absolute lineage paths retained; audit archive, not relocated executable run.'})
files = {str(source.relative_to(DEST)): sha(source) for source in sorted(DEST.rglob('*')) if source.is_file()}
dump(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'status': report['status'], 'token': token, 'archive': str(DEST)}, indent=2))
