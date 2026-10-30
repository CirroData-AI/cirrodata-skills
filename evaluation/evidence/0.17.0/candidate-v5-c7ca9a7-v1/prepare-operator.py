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
TOKEN = '79e2bec1cf9c937079ab3c43b96f868360b462c567587ac33196827c38d4fcbf'
OUT = BASE / 'v5-candidate-evidence'
assert not OUT.exists()
OUT.mkdir()
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.localization_review import validate_consumed_review
from scripts.patch_executor import validate_manifest
from scripts.replay_localization_cohort import control_plane_state, repository_state

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
control = control_plane_state(CONTROL)
target = repository_state(REPO)
assert control['worktree_clean'] and control['head'].startswith('c7ca9a7')
assert target == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
proposal = load(RUN / 'localization-review/review-proposal.json')
assert proposal['approval_token'] == TOKEN
assert not (RUN / 'localization-review/approved-review.json').exists()
assert not (RUN / 'candidate').exists()
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
shutil.copy2(manifest_path, OUT / 'pending-manifest.json')
parents = {str(Path(binding['path'])): binding['sha256'] for binding in
           [proposal['payload']['source_manifest'], proposal['payload']['investigation'],
            *proposal['payload']['inputs'].values()]}
parents[str(RUN / 'repair-cycle-input.json')] = sha(RUN / 'repair-cycle-input.json')
old_runs = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs')
old = {str(path): sha(path) for path in old_runs.rglob('*') if path.is_file()}
old.update({str(path): sha(path) for path in (ROOT / 'evaluation/evidence').rglob('*') if path.is_file()})
dump(OUT / 'approval-provenance.json', {'source': 'explicit human approval in current thread',
    'verbatim': '批准 #68716 v5 语义审查 token ' + TOKEN + '、',
    'normalization': 'Trailing Chinese enumeration comma is punctuation, not part of the exact token.',
    'executor_approved': False, 'candidate_scope': 'Limited generation/static checks already authorized for this new run.'})
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []
def execute(args, name):
    commands.append(args)
    with (OUT / name).open('x') as stream:
        result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args], cwd=CONTROL,
                                env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, name
execute(['replay', 'review-approve', '--workspace', str(WORKSPACE), '--run-id', RUN_ID,
    '--approval-token', TOKEN, '--reviewer', 'human operator (explicit v5 token approval in current thread)'], '01-approve.log')
receipt = RUN / 'localization-review/approved-review.json'
contract = load(RUN / 'repair-cycle-input.json')
execute(['make', '--workspace', str(WORKSPACE), 'apply-patch-plan', f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}',
    f'BASE_REF={target["head"]}', f'QUERY={contract["query"]}', 'TASK_TYPE=wrong_result_bugfix',
    'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch', 'WORKFLOW_NAME=localization_repository_replay',
    'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144', f'APPLY_PATCH_ARGS=--localization-review {receipt}'],
    '02-consume.log')
manifest = load(manifest_path)
plans = validate_consumed_review(CONTROL, manifest)
validate_manifest(manifest)
assert len(manifest['allowed_files']) == len(manifest['required_tests']) == 1
assert len(manifest['allowed_test_files']) == 2 and len(plans) == 8
assert manifest['mode'] == 'patch_manifest' and manifest['blocked_reasons'] == []
execute(['make', '--workspace', str(WORKSPACE), 'candidate-cycle', f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}',
         f'BASE_REF={target["head"]}', 'CANDIDATE_CYCLE_ACTION=prepare'], '03-prepare.log')
loop = load(RUN / 'agent-patch-loop/loop-state.json')
assert loop['candidate_generation']['attempt']['attempt_number'] == 1
assert loop['candidate_generation']['attempt']['repairs_used'] == 0
for name in ('before', 'after'):
    for relative in manifest['allowed_files'] + manifest['allowed_test_files']:
        copied = OUT / 'scratch' / name / relative
        copied.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / relative, copied)
assert all(sha(Path(path)) == value for path, value in parents.items())
assert all(sha(Path(path)) == value for path, value in old.items())
assert control_plane_state(CONTROL) == control and repository_state(REPO) == target
dump(OUT / 'prepare-report.json', {'status': 'approved_v5_candidate_prepared', 'control': control,
    'repository': target, 'run_id': RUN_ID, 'manifest_sha256': sha(manifest_path), 'receipt_sha256': sha(receipt),
    'review_token': TOKEN, 'parent_hashes': parents, 'previous_files_preserved': len(old),
    'prior_candidate_as_input': False, 'executor_approved': False, 'runtime_executed': False, 'commands': commands})
shutil.copy2(Path(__file__), OUT / 'prepare-operator.py')
print(json.dumps({'run': RUN_ID, 'status': 'approved_v5_candidate_prepared', 'output': str(OUT)}, indent=2))
