from pathlib import Path
import hashlib
import json
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
sys.path.insert(0, str(CONTROL))
from scripts import apply_patch_plan
from cirrodata_skills.localization_review import validate_consumed_review
from scripts.replay_localization_cohort import control_plane_state

control = control_plane_state(CONTROL)
assert control['worktree_clean'] and control['head'] == '7bcc93bd4739bc2c7ae26be3a0c9026713a584e9'
path = RUN / 'patch-apply/patch-edit-manifest.json'
original_bytes = path.read_bytes()
original = json.loads(original_bytes)
args = apply_patch_plan.parse_args([
    '--patch-plan', str(RUN / 'patch-plan.json'), '--context-pack', str(RUN / 'context-pack/context-pack.json'),
    '--spec-change', str(RUN / 'spec-change/spec-change.json'), '--evidence', str(RUN / 'evidence.yaml'),
    '--localization-review', str(RUN / 'localization-review/approved-review.json')])
rebuilt = apply_patch_plan.build_manifest(args)
keys = ('mode', 'blocked_reasons', 'allowed_files', 'allowed_test_files', 'required_tests',
        'semantic_review', 'reviewed_assertions', 'regression_test_policy')
for key in keys:
    assert rebuilt[key] == original[key], key
assert validate_consumed_review(CONTROL, rebuilt) == original['reviewed_assertions']
assert path.read_bytes() == original_bytes
assert control_plane_state(CONTROL) == control
out = BASE / 'verification/readonly-manifest-regeneration.json'
with out.open('x') as stream:
    json.dump({'status': 'clean_readonly_regeneration_matches', 'control_commit': control['head'],
        'source_manifest_sha256': hashlib.sha256(original_bytes).hexdigest(), 'matching_keys': keys,
        'scope_and_eight_assertions_match': True, 'artifact_overwritten': False,
        'candidate_generated': False, 'executor_approved': False}, stream, indent=2)
    stream.write('\n')
print('Clean read-only Manifest regeneration matches approved v6 scope and assertions.')
