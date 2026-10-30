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
TOKEN = 'b9134c94d507af23df3a745b294c896929eecfed6974974c5e18d3923cc41f0c'
OUT = BASE / 'v5-executor-apply-evidence'
sys.path.insert(0, str(CONTROL))
from scripts.patch_executor import approval_token
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path
from cirrodata_skills.run_status import build_status

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    assert not path.exists(), 'preserve existing evidence: ' + str(path)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO)
assert not OUT.exists(), 'do not repeat an apply attempt'
preflight_audit = load(BASE / 'v5-executor-preflight-evidence/preflight-report.json')
preflight_path = RUN / 'patch-execution/patch-execution-report.json'
assert sha(preflight_path) == preflight_audit['preflight_sha256']
preflight = load(preflight_path)
assert preflight['status'] == 'ready' and preflight['execute_requested'] is False
assert preflight['approval']['expected_token'] == TOKEN
assert preflight['approval']['provided'] is False
control = control_plane_state(CONTROL)
target_before = repository_state(REPO)
assert control == preflight_audit['control'] and target_before == preflight_audit['repository']
assert target_before['status'] == ''
bound = {name: RUN / relative for name, relative in {
    'manifest': 'patch-apply/patch-edit-manifest.json',
    'proposal': 'patch-proposal/patch-proposal.json',
    'quality': 'candidate-quality/candidate-quality-report.json',
    'patch': 'candidate/candidate.patch'}.items()}
hashes = {name: sha(path) for name, path in bound.items()}
assert hashes == preflight_audit['bound_hashes']
assert approval_token(hashes['manifest'], hashes['proposal'], hashes['quality'], hashes['patch']) == TOKEN
expected_paths = preflight['patch']['paths']
assert len(expected_paths) == 3
old = {str(path): sha(path) for path in (ROOT / 'evaluation/evidence/0.17.0').rglob('*') if path.is_file()}
old_runs = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs')
old.update({str(path): sha(path) for path in old_runs.rglob('*') if path.is_file()})
OUT.mkdir()
shutil.copytree(RUN / 'patch-execution', OUT / 'preflight-before-apply')
shutil.copy2(RUN / 'run-manifest.json', OUT / 'run-manifest-before.json')
dump(OUT / 'approval-provenance.json', {'source': 'explicit human Executor approval in current thread',
    'verbatim': '批准 #68716 v5 Executor token ' + TOKEN,
    'approved_target': str(REPO), 'approved_paths': expected_paths,
    'authority': 'Apply this exact three-file Candidate only; no build, deployment, services, tests, commit or push.',
    'bound_hashes': hashes})
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
args = ['make', '--workspace', str(WORKSPACE), 'patch-executor-apply', f'RUN_ID={RUN_ID}',
    f'CIRRODATA_REPO={REPO}', f'BASE_REF={target_before["head"]}',
    f'PATCH_INPUT={bound["patch"]}', f'PATCH_EXECUTOR_APPROVAL_TOKEN={TOKEN}']
with (OUT / '01-executor-apply.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args], cwd=CONTROL,
                            env=env, stdout=stream, stderr=subprocess.STDOUT)
execution = load(preflight_path)
assert result.returncode == 0, (OUT / '01-executor-apply.log', execution['status'])
assert execution['status'] == 'applied' and execution['execute_requested'] is True
assert execution['approval']['provided'] and execution['approval']['matched']
assert execution['approval']['expected_token'] == TOKEN and execution['errors'] == []
changed = git('diff', '--name-only').decode().splitlines()
assert sorted(changed) == sorted(expected_paths), changed
assert git('diff', '--cached', '--name-only') == b''
assert git('ls-files', '--others', '--exclude-standard') == b''
assert git('rev-parse', 'HEAD').decode().strip() == target_before['head']
assert {name: sha(path) for name, path in bound.items()} == hashes
assert all(sha(Path(path)) == value for path, value in old.items())
assert control_plane_state(CONTROL) == control
for item in execution['after']:
    assert sha(REPO / item['path']) == item['sha256']
contract = validate_path(preflight_path, CONTROL / 'schemas')
assert contract['status'] == 'pass', contract
diff = git('diff', '--binary', '--no-ext-diff')
(OUT / 'applied-worktree.diff').write_bytes(diff)
shutil.copy2(RUN / 'run-manifest.json', OUT / 'run-manifest-after.json')
with (OUT / '02-strict-patch-executed.log').open('x') as stream:
    strict_args = ['make', '--workspace', str(WORKSPACE), 'validate-artifacts-strict', f'RUN_ID={RUN_ID}',
        f'CIRRODATA_REPO={REPO}', f'BASE_REF={target_before["head"]}', 'ARTIFACT_PROFILE=patch-executed']
    strict = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *strict_args], cwd=CONTROL,
                            env=env, stdout=stream, stderr=subprocess.STDOUT)
report = {'status': 'approved_candidate_applied', 'run_id': RUN_ID, 'control': control,
    'repository_before': target_before, 'repository_after': repository_state(REPO),
    'executor_approval_token': TOKEN, 'bound_hashes': hashes, 'changed_files': changed,
    'strict_patch_executed_profile': 'pass' if strict.returncode == 0 else 'blocked_inspect_log',
    'execution_contract': contract, 'execution_report_sha256': sha(preflight_path),
    'prior_evidence_and_other_runs_unchanged_files': len(old),
    'run_status': build_status(WORKSPACE, RUN_ID),
    'rollback': execution['rollback'], 'doris_commit_created': False, 'doris_pushed': False,
    'build_executed': False, 'services_changed': False, 'runtime_executed': False,
    'issue_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'commands': [args, strict_args]}
dump(OUT / 'apply-report.json', report)
shutil.copytree(RUN / 'patch-execution', OUT / 'execution-after-apply')
shutil.copy2(Path(__file__), OUT / 'operator.py')
print(json.dumps({'status': report['status'], 'changed_files': changed,
    'strict_profile': report['strict_patch_executed_profile'], 'output': str(OUT)}, indent=2))
