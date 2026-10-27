from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(ROOT))
from cirrodata_skills.localization_review import validate_consumed_review
from cirrodata_skills.run_status import build_status
from scripts.patch_executor import validate_manifest
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path

BASE = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal')
WORKSPACE = BASE / 'replay'
FORMAL = json.loads((BASE / 'formal-report.json').read_bytes())
REPO = Path(FORMAL['index']['repo_dir'])
TOKENS = {
    68716: 'cb9a407c672123b3d0106b9e4da093e2ff8905cf2301f991f0cd5aba69274f55',
    69490: 'f663370c918caaef907a50df56912e5f0dee99e703516f1edf77132c0f7b4820',
}
OUT = Path(tempfile.mkdtemp(prefix='v017-review-consumption-', dir='/private/tmp'))
print(str(OUT), flush=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

control = control_plane_state(ROOT)
target = repository_state(REPO)
assert control['worktree_clean'] and target == FORMAL['repository']
old_files = {str(p): sha(p) for p in (ROOT / 'evaluation/evidence').rglob('*') if p.is_file()}
protected = {}
for case in FORMAL['cases']:
    run = WORKSPACE / 'runs' / case['run_id']
    proposal = json.loads((run / 'localization-review/review-proposal.json').read_bytes())
    assert proposal['approval_token'] == TOKENS[case['issue']] == case['review_token']
    assert not (run / 'localization-review/approved-review.json').exists()
    assert sha(run / 'patch-apply/patch-edit-manifest.json') == case['manifest_sha256']
    for item in [proposal['payload']['source_manifest'], proposal['payload']['investigation'],
                 *proposal['payload']['inputs'].values()]:
        path = Path(item['path'])
        assert sha(path) == item['sha256']
        protected[str(path)] = sha(path)
    for relative in ['repair-cycle-input.json', 'run-manifest.json', 'review-selection.json',
                     'localization-review/review-proposal.json']:
        path = run / relative
        protected[str(path)] = sha(path)
    dest = OUT / case['run_id']
    dest.mkdir()
    shutil.copy2(run / 'patch-apply/patch-edit-manifest.json', dest / 'pending-manifest.json')

env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []
def execute(args, log):
    commands.append(args)
    with log.open('x') as stream:
        result = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{log}: exit {result.returncode}'

rows = []
for case in FORMAL['cases']:
    number, run_id = case['issue'], case['run_id']
    run = WORKSPACE / 'runs' / run_id
    dest = OUT / run_id
    approval_text = f"批准 #{number} v4 语义审查 token {TOKENS[number]}"
    dump(dest / 'approval-provenance.json', {'source': 'explicit human approval in current thread',
         'verbatim': approval_text, 'authority': 'semantic/assertion review only',
         'executor_approved': False, 'candidate_authorized': False})
    execute(['-m', 'cirrodata_skills.cli', 'replay', 'review-approve', '--workspace', str(WORKSPACE),
             '--run-id', run_id, '--approval-token', TOKENS[number],
             '--reviewer', 'human operator (explicit token approval in current thread)'], dest / '01-approval.log')
    receipt_path = run / 'localization-review/approved-review.json'
    receipt = json.loads(receipt_path.read_bytes())
    query = json.loads((run / 'repair-cycle-input.json').read_bytes())['query']
    execute(['-m', 'cirrodata_skills.cli', 'make', '--workspace', str(WORKSPACE), 'apply-patch-plan',
             f'RUN_ID={run_id}', f'CIRRODATA_REPO={REPO}', f'BASE_REF={target["head"]}', f'QUERY={query}',
             'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
             'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144',
             f'APPLY_PATCH_ARGS=--localization-review {receipt_path}'], dest / '02-regenerate.log')
    manifest_path = run / 'patch-apply/patch-edit-manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    pending = json.loads((dest / 'pending-manifest.json').read_bytes())
    payload = receipt['payload']
    plans = [{'test_path': item['path'], **plan} for item in payload['test_reviews'] for plan in item['planned_assertions']]
    assert manifest['mode'] == 'patch_manifest' and manifest['blocked_reasons'] == []
    assert manifest['allowed_files'] == case['pending']['candidate_files']
    assert len(manifest['allowed_files']) == len(manifest['required_tests']) == 1
    assert manifest['required_tests'] == case['required_tests']
    assert set(manifest['allowed_test_files']) == {manifest['required_tests'][0], plans[0]['path']}
    assert manifest['semantic_review']['status'] == 'approved'
    assert manifest['semantic_review']['review_receipt_sha256'] == sha(receipt_path)
    assert manifest['regression_test_policy'] == pending['regression_test_policy']
    assert len(plans) == 8 and manifest['reviewed_assertions'] == plans
    assert validate_consumed_review(ROOT, manifest) == plans
    validate_manifest(manifest)
    contracts = [validate_path(path, ROOT / 'schemas') for path in [receipt_path, manifest_path]]
    assert all(item['status'] == 'pass' for item in contracts), contracts
    execute(['scripts/validate_artifact_contract.py', '--run-dir', str(run), '--profile', 'patch-ready', '--strict'],
            dest / '03-strict-contract.log')
    status = build_status(WORKSPACE, run_id)
    assert not (run / 'candidate').exists()
    assert payload['execution_authorized'] is False
    dump(dest / 'status.json', status)
    for relative in ['localization-review/approved-review.json', 'localization-review/review-proposal.json',
                     'localization-review/source-manifest.json', 'patch-apply/patch-edit-manifest.json',
                     'patch-apply/patch-apply-plan.md', 'review-selection.json', 'repair-cycle-input.json']:
        source = run / relative
        if source.is_file():
            copied = dest / relative
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, copied)
    rows.append({'issue': number, 'run_id': run_id, 'status': 'approved_review_consumed',
         'receipt_sha256': sha(receipt_path), 'manifest_sha256': sha(manifest_path),
         'pending_manifest_sha256': sha(dest / 'pending-manifest.json'), 'allowed_files': manifest['allowed_files'],
         'required_tests': manifest['required_tests'], 'allowed_test_files': manifest['allowed_test_files'],
         'assertion_plans': len(plans), 'contracts': contracts, 'strict_patch_ready_profile': 'pass',
         'executor_manifest_structure': 'pass_without_execution_approval',
         'candidate_generated': False, 'runtime_executed': False, 'executor_approved': False})
    print(f'{number}: approval consumed, exact scope/tests/8 assertions checked', flush=True)

assert all(sha(Path(path)) == expected for path, expected in protected.items())
assert all(sha(Path(path)) == expected for path, expected in old_files.items())
assert control_plane_state(ROOT) == control and repository_state(REPO) == target
report = {'status': 'approved_review_manifest_consumption_pass', 'consumer': control, 'repository': target,
          'pending_replay_commit': FORMAL['control']['head'], 'cases': rows, 'protected_parent_hashes': protected,
          'prior_evidence_files_verified': len(old_files), 'control_and_target_unchanged': True,
          'candidate_generated': False, 'runtime_executed': False, 'held_out_claim': False,
          'release_ready_claim': False, 'commands': commands}
dump(OUT / 'consumption-report.json', report)
shutil.copy2(Path(__file__), OUT / 'operator.py')
print(json.dumps({'output': str(OUT), 'status': report['status']}, indent=2))
