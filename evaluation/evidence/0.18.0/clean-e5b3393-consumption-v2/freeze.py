import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
EXPECTED = 'e5b3393739773b3f2d6ed6db9fc60a98c74f2691'
sys.path.insert(0, str(CONTROL))
from evaluation.operators.archive_v018_business_development import verify_inventory

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])
match = re.search(rb'Ran (\d+) tests in ([\d.]+)s\s+OK', (ROOT / 'tests.log').read_bytes())
assert match and int(match[1]) == 912
proof = json.loads((ROOT / 'scoring-review/acceptance.json').read_bytes())
assert proof['consumer_commit'] == EXPECTED and proof['consumer_clean_before_and_after']
assert not proof['quality_metrics_calculated'] and not proof['release_ready']
output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=False)
for name in ('run-v2.py', 'score-v2.py', 'consumer-v2.log', 'scoring-v2.log', 'tests.log'):
    shutil.copyfile(ROOT / name, output / name)
shutil.copyfile(Path(__file__), output / 'freeze.py')
for directory in ('consumer-review', 'scoring-review'):
    shutil.copytree(ROOT / directory, output / directory)
old = CONTROL / 'evaluation/evidence/0.18.0/clean-98c83ab-v1'
batch = CONTROL / 'evaluation/global-investigation-labels-v4/review-submissions/2026-11-08-filled-delta-approved-v1'
binding = {'status': 'clean_consumer_and_scoring_verified_quality_blocked',
    'consumer_commit': EXPECTED, 'consumer_worktree_clean_after_all_tests_and_consumption': True,
    'tests_passed': int(match[1]), 'test_seconds': float(match[2]),
    'original_prediction_archive': str(old.relative_to(CONTROL)),
    'original_prediction_inventory_sha256': sha(old / 'inventory.json'),
    'original_portable_bindings_sha256': sha(old / 'quality/portable-bindings.json'),
    'review_batch_inventory_sha256': sha(batch / 'inventory.json'),
    'source_thresholds_sha256': sha(CONTROL / 'evaluation/global-investigation-v1/thresholds-v1.json'),
    'scoring_protocol_v2_sha256': sha(CONTROL / 'evaluation/global-investigation-v1/scoring-protocol-v2.json'),
    'old_predictions_regenerated_or_overwritten': False, 'new_human_approvals': 0,
    'runtime_executed': False, 'quality_metrics_calculated': False, 'release_ready': False}
(output / 'binding.json').write_text(json.dumps(binding, indent=2) + '\n')
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
(output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
print(json.dumps({'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'), **binding}))
