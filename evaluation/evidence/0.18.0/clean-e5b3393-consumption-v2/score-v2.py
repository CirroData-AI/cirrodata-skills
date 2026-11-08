import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
sys.path.insert(0, str(CONTROL))
from evaluation.investigation_quality import evaluate

EXPECTED = 'e5b3393739773b3f2d6ed6db9fc60a98c74f2691'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def clean():
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])

def ref(path, base=ROOT):
    return {'path': str(path.relative_to(base)), 'sha256': sha(path)}

clean()
packet = CONTROL / 'evaluation/global-investigation-labels-v4'
summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
prior = ROOT / 'consumer-review'
assert (prior / 'acceptance.json').is_file()
manifest_hashes = {n: sha(prior / n) for n in ('baseline.json', 'candidate.json')}
repositories = {
    '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537': Path('/private/tmp/v018-protocol-build.Q96p9J/doris31'),
    '5dbec55b399c2c4323f565bb2c6745cacb574416': Path('/private/tmp/v018-protocol-build.Q96p9J/doris41'),
    'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c': Path('/private/tmp/v018-domain-sources.bsqUS5/doris403'),
    '4a9956e0a9355407b0388001b1f1d7c70ea22cd0': Path('/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported'),
    'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36': Path('/private/tmp/v018-clean-758b02e.t399O5/doris40')}
quality = evaluate(ROOT, packet, summary, sha(summary),
    ref(prior / 'baseline.json'), ref(prior / 'candidate.json'),
    ref(CONTROL / 'evaluation/global-investigation-v1/thresholds-v1.json'),
    ref(CONTROL / 'evaluation/global-investigation-v1/input-lock.json'),
    repositories=repositories, review_batch_ref=ref(approved / 'batch.json', packet),
    review_receipt_ref=ref(approved / 'receipt.json', packet),
    scoring_protocol_ref=ref(CONTROL / 'evaluation/global-investigation-v1/scoring-protocol-v2.json'))
assert quality['status'] == 'blocked' and quality['scored_autonomous_cases'] == 5
assert quality['attempt_denominator'] == 17 and not quality['quality_metrics_calculated']
v1 = json.loads((prior / 'quality.json').read_bytes())
assert v1['status'] == 'blocked' and v1['scored_autonomous_cases'] == 5
assert manifest_hashes == {n: sha(prior / n) for n in manifest_hashes}
clean()
output = ROOT / 'scoring-review'
output.mkdir(exist_ok=False)
with (output / 'v2.json').open('x') as handle:
    handle.write(json.dumps(quality, ensure_ascii=False, indent=2) + '\n')
acceptance = {'status': 'clean_scoring_consumption_passed_quality_blocked',
    'consumer_commit': EXPECTED, 'consumer_clean_before_and_after': True,
    'protocol_v1_preserved': True, 'source_top_k': 5, 'necessary_companions_retained': True,
    'same_alternative_joint_source_and_test_evidence_required': True,
    'thresholds_sha256': quality['thresholds_sha256'],
    'original_predictions_unchanged': manifest_hashes, 'attempt_denominator': 17,
    'scorable_autonomous_cases': {'v1': v1['scored_autonomous_cases'], 'v2': quality['scored_autonomous_cases']},
    'new_human_approvals': 0, 'quality_metrics_calculated': False,
    'allowed_files': [], 'required_tests': [], 'runtime_executed': False, 'release_ready': False,
    'orchestrator_sha256': sha(Path(__file__))}
with (output / 'acceptance.json').open('x') as handle:
    handle.write(json.dumps(acceptance, indent=2) + '\n')
print(json.dumps(acceptance))
