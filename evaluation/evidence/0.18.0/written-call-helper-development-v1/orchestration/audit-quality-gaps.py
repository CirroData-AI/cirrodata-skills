"""Post-prediction reuse of actual approvals; never manufacture new-arm metrics."""
import hashlib
import json
from pathlib import Path
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from evaluation.review_consumption import consume_reviews
from evaluation.investigation_scoring import bound_test_evidence
from evaluation.investigation_arms import BoundReader
from evaluation.review_batches import consume_batch, COVERAGE

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def write(path, data):
    with path.open('x') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write('\n')

assert (base / 'investigation/summary.json').is_file()  # freeze every prediction first
packet = root / 'evaluation/global-investigation-labels-v4'
summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
approved = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1'
registry = packet / 'extension-inventory-v1.json'
def ref(path):
    return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
repositories = {}
args = load(base / 'adaptation.json')['args']
for index, value in enumerate(args):
    if value == '--repo':
        key, path = args[index + 1].split('=', 1)
        repositories[key] = Path(path)
batch_ref, receipt_ref = ref(approved / 'batch.json'), ref(approved / 'receipt.json')
consumed = consume_reviews(packet, summary, sha(summary), repositories=repositories,
    review_batch_ref=batch_ref, review_receipt_ref=receipt_ref, extension_inventory_ref=ref(registry))
state = consume_batch(BoundReader(packet), batch_ref, repositories, receipt_ref)
assert consumed['structured_labels_verified'] == 12 and consumed['independent_responses'] == 19
rows = []
for case in consumed['cases']:
    cid = case['case_id']
    report_path = base / 'investigation/reports' / (cid + '.report.json')
    report = load(report_path)
    assert report['baseline_commit'] == case['baseline_commit']
    label = case['structured_label']
    coverage = {}
    for fact in state['approved_facts'].values():
        if fact['subject']['case_id'] == cid and fact['field'].startswith('coverage:'):
            assert all(fact['subject'][k] == case[k] for k in ('case_id', 'baseline_commit', 'input_sha256'))
            coverage[fact['field'].split(':')[1]] = fact['value']
    observed = {r['path']: r['blob_id'] for r in report['files']}
    known_context, alternatives = set(), []
    if label is not None:
        known_context.update(label['relevant_context_paths'] + label['unrelated_paths'])
        for group in label['responsibility_groups']:
            known_context.update(group['required_files'] + group['required_companions'] + group['read_only_context'])
            alternatives.append({'required_files': group['required_files'],
                                 'required_companions': group['required_companions']})
        for path, blob in observed.items():
            if path in label['source_blobs']:
                assert label['source_blobs'][path] == blob
    rows.append({'case_id': cid, 'baseline_commit': case['baseline_commit'],
        'input_sha256': case['input_sha256'], 'development_report_sha256': sha(report_path),
        'independent_case_decision': case['decision'], 'structured_source_approval_reused': label is not None,
        'reapprove_existing_source_roles': False, 'approved_coverage_fields': coverage,
        'missing_coverage_fields': sorted(set(COVERAGE) - set(coverage)),
        'unclassified_new_context_paths': sorted(set(observed) - known_context),
        'approved_responsibility_alternatives': alternatives,
        'retrieved_static_test_evidence': bound_test_evidence(report['files']),
        'new_human_approvals': 0, 'new_arm_metrics_calculated': False})
output = base / 'quality-gaps'
output.mkdir(exist_ok=False)
write(output / 'consumption.json', consumed)
write(output / 'new-arm-gap-audit.json', {'classification': 'development_gap_audit_not_quality_scoring',
    'cases': rows, 'reused_source_fact_labels': 12, 'retained_independent_responses': 19,
    'new_arm_eligible_case_count': None, 'new_arm_top5_recall': None, 'new_arm_unrelated_context_fraction': None,
    'quality_metrics_calculated': False, 'quality_status': 'blocked', 'thresholds_changed': False,
    'thresholds_sha256': sha(root / 'evaluation/global-investigation-v1/thresholds-v1.json'),
    'source_roles_require_resigning': False, 'new_human_approvals': 0, 'release_ready': False,
    'old_coverage_delta_not_approved': ref(packet / 'review-submissions/2026-11-08-coverage-only-delta-v1/batch.json')})
print('APPROVAL_FACTS_REUSED', consumed['structured_labels_verified'], 'NEW_ARM_METRICS_NOT_CALCULATED', flush=True)
