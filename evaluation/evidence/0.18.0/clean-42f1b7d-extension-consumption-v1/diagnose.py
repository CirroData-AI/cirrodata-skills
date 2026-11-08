import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTROL = ROOT / 'control'
EXPECTED = '42f1b7dfdb60b7a083202c8ba1e2cefbf3952332'
sys.path.insert(0, str(CONTROL))
from evaluation.investigation_arms import BoundReader, compare_arms
from evaluation.investigation_quality import classify_context
from evaluation.investigation_scoring import score_separated
from evaluation.operators.archive_v018_business_development import verify_inventory

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])
data = ROOT / 'extension-review'
verify_inventory(data)
proof = json.loads((ROOT / 'extension-acceptance.json').read_bytes())
assert proof['consumer_commit'] == EXPECTED and proof['data_inventory_sha256'] == sha(data / 'inventory.json')
consumed = json.loads((data / 'consumption.json').read_bytes())
quality = json.loads((data / 'quality.json').read_bytes())
cases = {r['case_id']: r for r in consumed['cases']}
def ref(path):
    return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
reader = BoundReader(ROOT)
pairs = compare_arms(reader, ref(data / 'baseline.json'), ref(data / 'candidate.json'), cases, include_test_evidence=True)
rows = []
for cid, case in cases.items():
    if case['structured_label'] is None:
        continue
    assert case['independent_review'] and case['decision'] == 'supports_responsibility_draft'
    pair = pairs[cid]
    if pair['comparison_gaps']:
        rows.append({'case_id': cid, 'status': 'not_diagnosable', 'gaps': pair['comparison_gaps']})
        continue
    unknown = classify_context(case['structured_label'], pair)
    if unknown:
        rows.append({'case_id': cid, 'status': 'context_unclassified', 'paths': sorted(unknown)})
        continue
    rows.append({'case_id': cid, 'status': 'source_role_diagnostic_only',
        'cohort_quality_eligible': False, 'source_label_content_sha256': case['structured_label'].get('label_content_sha256'),
        'baseline': score_separated(case['structured_label'], pair['baseline'], 5),
        'candidate': score_separated(case['structured_label'], pair['candidate'], 5)})
reader.verify()
result = {'status': 'per_case_diagnostic_not_population_quality_acceptance', 'consumer_commit': EXPECTED,
    'validated_consumption_sha256': sha(data / 'consumption.json'),
    'validated_data_inventory_sha256': sha(data / 'inventory.json'), 'cases': rows,
    'population_metrics': None, 'quality_metrics_calculated': False, 'scorable_case_count_changed': False,
    'source_top_k': 5, 'new_human_approvals': 0, 'predictions_regenerated': False,
    'allowed_files': [], 'required_tests': [], 'runtime_executed': False, 'release_ready': False}
with (ROOT / 'source-diagnostics.json').open('x') as handle:
    handle.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps([{'case_id': r['case_id'], 'status': r['status'],
    'candidate_source_complete': r.get('candidate', {}).get('source_responsibility_hit'),
    'candidate_test_evidence_complete': r.get('candidate', {}).get('necessary_test_evidence_hit'),
    'candidate_joint_complete': r.get('candidate', {}).get('complete_responsibility_hit')}
    for r in rows]))
