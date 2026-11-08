import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
EXPECTED = '42f1b7dfdb60b7a083202c8ba1e2cefbf3952332'
sys.path.insert(0, str(CONTROL))
from evaluation.operators.consume_v018_extensions import run

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def clean():
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])

clean()
assert (ROOT / 'consumer-review/acceptance.json').is_file()
repos = {
    '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': Path('/private/tmp/v018-protocol-build.Q96p9J/doris31'),
    '5dbec55b399c2c4323f565bb2c6745cacb574416': Path('/private/tmp/v018-protocol-build.Q96p9J/doris41'),
    'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c': Path('/private/tmp/v018-domain-sources.bsqUS5/doris403'),
    '4a9956e0a9355407b0388001b1f1d7c70ea22cd0': Path('/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported'),
    'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36': Path('/private/tmp/v018-clean-758b02e.t399O5/doris40'),
    '0c29961f45ee976ef61c6a5dfe7b38b40a6ec131': Path('/private/tmp/v018-storage-source-0c29961')}
output = ROOT / 'extension-review'
binding = run(CONTROL, ROOT, output, repos)
assert not binding['consumer_dirty'] and binding['consumer_head'] == EXPECTED
old = json.loads((ROOT / 'consumer-review/consumption.json').read_bytes())
new = json.loads((output / 'consumption.json').read_bytes())
assert new['cases'][:17] == old['cases']
quality = json.loads((output / 'quality.json').read_bytes())
assert quality['attempt_denominator'] == 20 and quality['scored_autonomous_cases'] == 5
assert quality['status'] == 'blocked' and quality['original_metrics'] is None and quality['extension_metrics'] is None
assert all(row['baseline'] is None for row in quality['cases'] if row['cohort'] == 'extension')
for path in (output / 'implementation').iterdir():
    assert sha(path) == sha(CONTROL / 'evaluation' / path.name)
clean()
acceptance = {'status': 'clean_extension_consumer_verified_quality_blocked',
    'consumer_commit': EXPECTED, 'consumer_clean_before_and_after': True,
    'original_seventeen_case_rows_identical': True,
    'original_attempts': 17, 'extension_attempts': 3, 'source_labels_reused': 12,
    'independent_case_responses_consumed': 19, 'scorable_cases': 5,
    'extension_registration_did_not_approve_missing_coverage': True,
    'pending_coverage_batch_not_used_as_approval': True,
    'original_and_extension_metrics_pooled': False, 'new_human_approvals': 0,
    'predictions_regenerated': False, 'quality_metrics_calculated': False,
    'runtime_executed': False, 'allowed_files': [], 'required_tests': [], 'release_ready': False,
    'data_inventory_sha256': sha(output / 'inventory.json'), 'orchestrator_sha256': sha(Path(__file__))}
with (ROOT / 'extension-acceptance.json').open('x') as handle:
    handle.write(json.dumps(acceptance, indent=2) + '\n')
print(json.dumps(acceptance))
