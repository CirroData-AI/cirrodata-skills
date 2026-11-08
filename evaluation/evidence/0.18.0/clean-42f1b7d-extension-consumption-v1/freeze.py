import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
EXPECTED = '42f1b7dfdb60b7a083202c8ba1e2cefbf3952332'
sys.path.insert(0, str(CONTROL))
from evaluation.operators.archive_v018_business_development import verify_inventory

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])
match = re.search(rb'Ran (\d+) tests in ([\d.]+)s\s+OK', (ROOT / 'tests.log').read_bytes())
assert match and int(match[1]) == 924
proof = json.loads((ROOT / 'extension-acceptance.json').read_bytes())
assert proof['consumer_commit'] == EXPECTED and proof['consumer_clean_before_and_after']
assert proof['original_seventeen_case_rows_identical'] and not proof['release_ready']
data = ROOT / 'extension-review'
verify_inventory(data)
output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=False)
for name in ('tests.log', 'run-v2.py', 'consumer-v2.log', 'extensions.py', 'extensions.log', 'extension-acceptance.json',
             'diagnose.py', 'source-diagnostics.json', 'source-diagnostics.log'):
    shutil.copyfile(ROOT / name, output / name)
for name in ('consumer-review', 'extension-review'):
    shutil.copytree(ROOT / name, output / name)
shutil.copyfile(Path(__file__), output / 'freeze.py')
packet = CONTROL / 'evaluation/global-investigation-labels-v4'
old = CONTROL / 'evaluation/evidence/0.18.0/clean-98c83ab-v1'
binding = {'status': 'clean_extension_consumption_verified_quality_blocked',
    'consumer_commit': EXPECTED, 'consumer_worktree_clean_after_tests_and_consumption': True,
    'tests_passed': int(match[1]), 'test_seconds': float(match[2]),
    'original_prediction_archive_inventory_sha256': sha(old / 'inventory.json'),
    'original_portable_bindings_sha256': sha(old / 'quality/portable-bindings.json'),
    'extension_registry_sha256': sha(packet / 'extension-inventory-v1.json'),
    'pending_coverage_batch_sha256': json.loads((packet / 'review-submissions/2026-11-08-coverage-only-delta-v1/batch.json').read_bytes())['batch_sha256'],
    'pending_coverage_batch_used_as_approval': False,
    'original_attempts': 17, 'extension_attempts': 3, 'source_labels_reused': 12,
    'independent_case_responses_consumed': 19, 'scorable_cases': 5,
    'new_human_approvals': 0, 'quality_metrics_calculated': False,
    'runtime_executed': False, 'release_ready': False}
(output / 'binding.json').write_text(json.dumps(binding, indent=2) + '\n')
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
(output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
print(json.dumps({'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'), **binding}))
