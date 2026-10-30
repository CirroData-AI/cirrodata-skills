from pathlib import Path
import hashlib
import json
import shutil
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
from scripts.artifact_metadata import validate_artifact_lineage
from scripts.patch_executor import approval_token
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path

def load(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path, value):
    assert not path.exists()
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
candidate = load(BASE / 'v5-candidate-evidence/candidate-report.json')
assert candidate['status'] == 'candidate_ready' and not DEST.exists()
assert control_plane_state(CONTROL) == candidate['control'] and repository_state(REPO) == candidate['repository']
path = RUN / 'patch-execution/patch-execution-report.json'
preflight = load(path)
assert preflight['status'] == 'ready' and preflight['execute_requested'] is False
assert preflight['approval']['provided'] is False and preflight['approval']['matched'] is False
assert not preflight['errors']
assert not validate_artifact_lineage(preflight['artifact_metadata'])
manifest_sha = sha(RUN / 'patch-apply/patch-edit-manifest.json')
proposal_sha = sha(RUN / 'patch-proposal/patch-proposal.json')
quality_sha = sha(RUN / 'candidate-quality/candidate-quality-report.json')
patch_sha = sha(RUN / 'candidate/candidate.patch')
assert manifest_sha == candidate['manifest_sha256'] and patch_sha == candidate['patch_sha256']
token = approval_token(manifest_sha, proposal_sha, quality_sha, patch_sha)
assert token == preflight['approval']['expected_token']
contract = validate_path(path, CONTROL / 'schemas')
assert contract['status'] == 'pass'
for snapshot in preflight['before']:
    assert sha(REPO / snapshot['path']) == snapshot['sha256']
assert control_plane_state(CONTROL) == candidate['control'] and repository_state(REPO) == candidate['repository']
report = {'status': 'executor_preflight_passed_awaiting_human_approval', 'run_id': RUN_ID,
    'control': candidate['control'], 'repository': candidate['repository'], 'preflight_path': str(path),
    'preflight_sha256': sha(path), 'executor_token': token, 'approval_provided': False,
    'executor_apply_called': False, 'target_worktree_unchanged': True,
    'bound_hashes': {'manifest': manifest_sha, 'proposal': proposal_sha, 'quality': quality_sha, 'patch': patch_sha},
    'runtime_executed': False, 'held_out_claim': False, 'release_ready_claim': False,
    'contract': contract, 'run_status': build_status(WORKSPACE, RUN_ID),
    'collector_note': 'Initial audit helper used the wrong expected enum; existing ready preflight validated without rerun. Original failed helper retained.'}
dump(OUT / 'preflight-report.json', report)
shutil.copy2(Path(__file__), OUT / 'archive-existing-operator.py')
DEST.mkdir()
for source in sorted(OUT.iterdir()):
    shutil.copy2(source, DEST / source.name)
shutil.copytree(RUN / 'patch-execution', DEST / 'runs' / RUN_ID / 'patch-execution')
dump(DEST / 'archive-note.json', {'status': report['status'], 'classification': 'development; not held-out',
    'parent_candidate_archive': '../candidate-v5-c7ca9a7-v1',
    'authority': 'Read-only Executor preflight. Token requests separate human approval; it is not approval or application.',
    'executor_apply_called': False, 'runtime_executed': False, 'release_ready_claim': False,
    'paths': 'Original absolute lineage paths retained; audit archive, not relocated executable run.'})
files = {str(source.relative_to(DEST)): sha(source) for source in sorted(DEST.rglob('*')) if source.is_file()}
dump(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'status': report['status'], 'token': token, 'archive': str(DEST)}, indent=2))
