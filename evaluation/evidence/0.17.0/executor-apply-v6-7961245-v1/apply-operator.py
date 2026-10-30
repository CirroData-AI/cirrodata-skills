"""Apply only the explicit v6 Executor approval; no build, service or SQL work."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = WORKSPACE.parent / 'doris41'
OUT = BASE / 'executor-apply-evidence'
TOKEN = 'a69ab7fa09ed303914ff657a44a6bf12e09ee28126bae25661df37a06b674e85'
sys.path.insert(0, str(CONTROL))
from scripts.patch_executor import approval_token
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path
from cirrodata_skills.run_status import build_status


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])


assert not OUT.exists(), 'never repeat an apply without inspecting the existing attempt'
audit = load(BASE / 'evidence/preflight-report.json')
execution_path = RUN / 'patch-execution/patch-execution-report.json'
assert sha(execution_path) == audit['preflight_sha256']
preflight = load(execution_path)
assert preflight['status'] == 'ready' and preflight['execute_requested'] is False
assert preflight['approval']['expected_token'] == TOKEN and preflight['approval']['provided'] is False
control = control_plane_state(CONTROL)
main_before = control_plane_state(ROOT)
target_before = repository_state(REPO)
assert control == audit['control'] and target_before == audit['repository']
assert target_before['status'] == ''
bound = {name: RUN / relative for name, relative in {
    'manifest': 'patch-apply/patch-edit-manifest.json', 'proposal': 'patch-proposal/patch-proposal.json',
    'quality': 'candidate-quality/candidate-quality-report.json', 'patch': 'candidate/candidate.patch'}.items()}
hashes = {name: sha(path) for name, path in bound.items()}
assert hashes == audit['bound_hashes']
assert approval_token(hashes['manifest'], hashes['proposal'], hashes['quality'], hashes['patch']) == TOKEN
paths = preflight['patch']['paths']
assert len(paths) == 3 and paths == audit['approved_paths']
for snapshot in preflight['before']:
    target = REPO / snapshot['path']
    assert target.is_file() and not target.is_symlink() and sha(target) == snapshot['sha256']
old = {str(path): sha(path) for path in (ROOT / 'evaluation/evidence/0.17.0').rglob('*') if path.is_file()}
protected = {str(path): sha(path) for path in RUN.rglob('*') if path.is_file()
             and path != RUN / 'run-manifest.json' and 'patch-execution' not in path.relative_to(RUN).parts}
OUT.mkdir()
shutil.copytree(RUN / 'patch-execution', OUT / 'preflight-before-apply')
shutil.copy2(RUN / 'run-manifest.json', OUT / 'run-manifest-before.json')
save(OUT / 'approval-provenance.json', {'source': 'explicit human Executor approval in current thread',
    'verbatim': '批准 #68716 v6 Executor token ' + TOKEN, 'approved_target': str(REPO),
    'approved_paths': paths, 'baseline_commit': target_before['head'], 'bound_hashes': hashes,
    'authority': 'Apply the exact v6 three-file Candidate only; no build/deployment/services/SQL/Doris commit or push.'})
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
command = ['make', '--workspace', str(WORKSPACE), 'patch-executor-apply', f'RUN_ID={RUN_ID}',
    f'CIRRODATA_REPO={REPO}', f'BASE_REF={target_before["head"]}',
    f'PATCH_INPUT={bound["patch"]}', f'PATCH_EXECUTOR_APPROVAL_TOKEN={TOKEN}']
with (OUT / '01-executor-apply.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *command],
                            cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
execution = load(execution_path)
assert result.returncode == 0, (str(OUT / '01-executor-apply.log'), execution.get('status'))
assert execution['status'] == 'applied' and execution['execute_requested'] is True
assert execution['approval']['provided'] and execution['approval']['matched']
assert execution['approval']['expected_token'] == TOKEN and execution['errors'] == []
assert sorted(git('diff', '--name-only').decode().splitlines()) == sorted(paths)
assert git('diff', '--cached', '--name-only') == b''
assert git('ls-files', '--others', '--exclude-standard') == b''
assert git('rev-parse', 'HEAD').decode().strip() == target_before['head']
for snapshot in execution['after']:
    assert sha(REPO / snapshot['path']) == snapshot['sha256']
    assert (REPO / snapshot['path']).read_bytes() == (BASE / 'evidence/scratch/after' / snapshot['path']).read_bytes()
assert {name: sha(path) for name, path in bound.items()} == hashes
assert all(sha(Path(path)) == value for path, value in protected.items())
assert all(sha(Path(path)) == value for path, value in old.items())
assert control_plane_state(CONTROL) == control and control_plane_state(ROOT) == main_before
diff_check = subprocess.run(['git', '-C', str(REPO), 'diff', '--check'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
with (OUT / '02-diff-check.log').open('xb') as stream:
    stream.write(diff_check.stdout)
assert diff_check.returncode == 0
contract = validate_path(execution_path, CONTROL / 'schemas')
assert contract['status'] == 'pass'
strict_command = ['make', '--workspace', str(WORKSPACE), 'validate-artifacts-strict', f'RUN_ID={RUN_ID}',
    f'CIRRODATA_REPO={REPO}', f'BASE_REF={target_before["head"]}', 'ARTIFACT_PROFILE=patch-executed']
with (OUT / '03-strict-patch-executed.log').open('x') as stream:
    strict = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *strict_command],
                            cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
assert strict.returncode == 0, 'preserve strict validation failure; do not run build/tests'
with (OUT / 'applied-worktree.diff').open('xb') as stream:
    stream.write(git('diff', '--binary', '--no-ext-diff'))
shutil.copytree(RUN / 'patch-execution', OUT / 'execution-after-apply')
shutil.copy2(RUN / 'run-manifest.json', OUT / 'run-manifest-after.json')
status = build_status(WORKSPACE, RUN_ID)
save(OUT / 'status-after-apply.json', status)
save(OUT / 'apply-report.json', {'status': 'v6_approved_candidate_applied', 'run_id': RUN_ID,
    'control': control, 'repository_before': target_before, 'repository_after': repository_state(REPO),
    'changed_files': paths, 'bound_hashes': hashes, 'executor_token': TOKEN,
    'execution_report_sha256': sha(execution_path), 'execution_contract': contract,
    'strict_patch_executed_profile': 'pass', 'approved_candidate_after_bytes_match': True,
    'other_run_and_bound_artifacts_unchanged_files': len(protected), 'old_evidence_unchanged_files': len(old),
    'rollback': execution['rollback'], 'build_executed': False, 'services_changed': False,
    'runtime_sql_executed': False, 'doris_committed': False, 'pushed': False,
    'issue_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'commands': [command, strict_command]})
print(json.dumps({'status': 'v6_approved_candidate_applied', 'changed_files': paths,
                  'strict_patch_executed_profile': 'pass', 'output': str(OUT)}, indent=2))
