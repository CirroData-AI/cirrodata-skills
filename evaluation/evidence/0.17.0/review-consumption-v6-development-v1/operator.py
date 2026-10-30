"""Consume the explicit v6 review approval, without Candidate or Executor work."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz')
WORKSPACE = BASE / 'replay'
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = BASE / 'doris41'
OUT = BASE / 'review-consumption'
TOKEN = '3b24295bdf717641b35160938bc8bad16e76047d06b2c54eaec4c8077e44e260'
PARENT = ROOT / 'evaluation/evidence/0.17.0/golden-order-v6-development-v1'
DEST = ROOT / 'evaluation/evidence/0.17.0/review-consumption-v6-development-v1'
sys.path.insert(0, str(ROOT))
from cirrodata_skills.localization_review import validate_consumed_review
from cirrodata_skills.run_status import build_status
from scripts.patch_executor import validate_manifest
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not OUT.exists() and not DEST.exists(), 'preserve earlier consumption attempts'
assert not (RUN / 'localization-review/approved-review.json').exists()
assert not (RUN / 'candidate').exists()
proposal_path = RUN / 'localization-review/review-proposal.json'
proposal = load(proposal_path)
assert proposal['approval_token'] == TOKEN
assert sha(proposal_path) == sha(PARENT / 'replay/runs' / RUN_ID / 'localization-review/review-proposal.json')
control = control_plane_state(ROOT)
target = repository_state(REPO)
assert target == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
assert not control['worktree_clean'], 'development consumption, not formal clean-commit acceptance'
product = load(PARENT / 'development-product-sha256.json')
assert all(sha(ROOT / path) == expected for path, expected in product.items())
assert sha(ROOT / 'tests/test_golden_order.py') == sha(PARENT / 'source-snapshot/tests/test_golden_order.py')
protected = {}
for item in [proposal['payload']['source_manifest'], proposal['payload']['investigation'],
             *proposal['payload']['inputs'].values()]:
    path = Path(item['path'])
    assert sha(path) == item['sha256']
    protected[str(path)] = sha(path)
for relative in ('repair-cycle-input.json', 'run-manifest.json', 'review-selection.json',
                 'localization-review/review-proposal.json'):
    protected[str(RUN / relative)] = sha(RUN / relative)
old = {str(p): sha(p) for p in (ROOT / 'evaluation/evidence/0.17.0').rglob('*') if p.is_file()}
old_v5 = Path('/private/tmp/cirrodata-v017-followup.f54BVy/replay/runs/development-68716-41-v5')
old.update({str(p): sha(p) for p in old_v5.rglob('*') if p.is_file()})
OUT.mkdir()
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
shutil.copy2(manifest_path, OUT / 'pending-manifest.json')
save(OUT / 'approval-provenance.json', {
    'source': 'explicit human approval in current thread',
    'verbatim': '批准 #68716 v6 语义审查 token ' + TOKEN,
    'authority': 'v6 declared source responsibility and eight SQL/golden assertion plans plus reviewed layout only',
    'executor_approved': False, 'candidate_generated': False,
    'build_deployment_runtime_commit_push_authorized': False})
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(ROOT), PYTHONPATH=str(ROOT))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []


def execute(args, log):
    commands.append(args)
    with log.open('x') as stream:
        result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args],
                                cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{log}: exit {result.returncode}; preserve failure'


execute(['replay', 'review-approve', '--workspace', str(WORKSPACE), '--run-id', RUN_ID,
         '--approval-token', TOKEN, '--reviewer', 'human operator (explicit v6 token approval in current thread)'],
        OUT / '01-review-approve.log')
receipt_path = RUN / 'localization-review/approved-review.json'
receipt = load(receipt_path)
query = load(RUN / 'repair-cycle-input.json')['query']
execute(['make', '--workspace', str(WORKSPACE), 'apply-patch-plan', f'RUN_ID={RUN_ID}',
         f'CIRRODATA_REPO={REPO}', f'BASE_REF={target["head"]}', f'QUERY={query}',
         'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
         'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144',
         f'APPLY_PATCH_ARGS=--localization-review {receipt_path}'], OUT / '02-manifest-consume.log')
manifest = load(manifest_path)
pending = load(OUT / 'pending-manifest.json')
plans = [{'test_path': item['path'], **plan} for item in receipt['payload']['test_reviews']
         for plan in item['planned_assertions']]
assert manifest['mode'] == 'patch_manifest' and manifest['blocked_reasons'] == []
assert manifest['allowed_files'] == pending['semantic_review']['candidate_files']
assert len(manifest['allowed_files']) == len(manifest['required_tests']) == 1
assert manifest['required_tests'] == pending['required_tests']
assert set(manifest['allowed_test_files']) == {manifest['required_tests'][0], plans[0]['path']}
assert len(plans) == 8 and manifest['reviewed_assertions'] == plans
assert manifest['regression_test_policy'] == pending['regression_test_policy']
assert manifest['semantic_review']['status'] == 'approved'
assert manifest['semantic_review']['review_receipt_sha256'] == sha(receipt_path)
assert validate_consumed_review(ROOT, manifest) == plans
assert receipt['payload']['execution_authorized'] is False
validate_manifest(manifest)
contracts = [validate_path(path, ROOT / 'schemas') for path in (receipt_path, manifest_path)]
assert all(item['status'] == 'pass' for item in contracts)
execute(['make', '--workspace', str(WORKSPACE), 'validate-artifacts-strict', f'RUN_ID={RUN_ID}',
         f'CIRRODATA_REPO={REPO}', f'BASE_REF={target["head"]}', 'ARTIFACT_PROFILE=patch-ready'],
        OUT / '03-strict-patch-ready.log')
status = build_status(WORKSPACE, RUN_ID)
save(OUT / 'status.json', status)
assert not (RUN / 'candidate').exists() and not (RUN / 'patch-execution').exists()
assert all(sha(Path(path)) == value for path, value in protected.items())
assert all(sha(Path(path)) == value for path, value in old.items())
assert control_plane_state(ROOT) == control and repository_state(REPO) == target
save(OUT / 'consumption-report.json', {
    'status': 'development_v6_approved_review_consumed', 'run_id': RUN_ID,
    'consumer': control, 'formal_clean_commit_acceptance': False, 'repository': target,
    'receipt_sha256': sha(receipt_path), 'manifest_sha256': sha(manifest_path),
    'pending_manifest_sha256': sha(OUT / 'pending-manifest.json'),
    'allowed_files': manifest['allowed_files'], 'allowed_test_files': manifest['allowed_test_files'],
    'required_tests': manifest['required_tests'], 'assertion_plans': 8,
    'source_assertion_layout_review_consumed': True, 'contracts': contracts,
    'strict_patch_ready_profile': 'pass', 'protected_parent_hashes': protected,
    'old_files_preserved': len(old), 'target_unchanged': True,
    'candidate_generated': False, 'executor_approved': False, 'runtime_executed': False,
    'held_out_claim': False, 'release_ready_claim': False, 'commands': commands})
DEST.mkdir()
for path in OUT.iterdir():
    shutil.copy2(path, DEST / path.name)
shutil.copytree(RUN, DEST / 'runs' / RUN_ID)
shutil.copy2(Path(__file__), DEST / 'operator.py')
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': 'development_v6_approved_review_consumed',
    'formal_clean_commit_acceptance': False, 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'status': 'development_v6_approved_review_consumed', 'archive': str(DEST),
                  'allowed_files': manifest['allowed_files'], 'assertion_plans': 8,
                  'manifest_sha256': sha(manifest_path), 'checksums': len(files)}, indent=2))
