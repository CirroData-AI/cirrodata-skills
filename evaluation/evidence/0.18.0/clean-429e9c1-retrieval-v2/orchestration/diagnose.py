"""Post-freeze exact-path gaps only; no context classification or aggregate quality score."""
import hashlib
import json
from pathlib import Path

base = Path(__file__).resolve().parent
prior = Path('/private/tmp/v018-retrieval-clean.QQXOfu')
consumption = prior / 'extension-review/consumption.json'
labels = json.loads(consumption.read_bytes())
summary = json.loads((base / 'retrieval/summary.json').read_bytes())
assert summary['control_commit'] == '429e9c1e9b690e1c3f6e1b567b3ad26611628b37'
assert len(summary['cases']) == 20
assert labels['structured_labels_verified'] == 12
rows = []
for label in labels['cases']:
    if label['consumption_status'] != 'structured_label_verified':
        continue
    cid = label['case_id']
    old = json.loads((prior / 'retrieval/reports' / (cid + '.report.json')).read_bytes())
    new = json.loads((base / 'retrieval/reports' / (cid + '.report.json')).read_bytes())
    item = next(row for row in summary['cases'] if row['case_id'] == cid)
    assert label['input_sha256'] == item['input_sha256']
    assert label['baseline_commit'] == old['baseline_commit'] == new['baseline_commit']
    groups = []
    for group in label['structured_label']['responsibility_groups']:
        required = set(group['required_files']) | set(group['required_companions'])
        groups.append({'required_files': group['required_files'], 'necessary_companions': group['required_companions'],
            'missing_from_initial_a7_display': sorted(required - {r['path'] for r in old['files']}),
            'missing_from_corrected_display': sorted(required - {r['path'] for r in new['files']})})
    rows.append({'case_id': cid, 'alternatives': groups,
        'basis': 'reuse_exact_approved_roles_only_not_coverage_or_context_labels',
        'initial_a7_report_sha256': hashlib.sha256((prior / 'retrieval/reports' / (cid + '.report.json')).read_bytes()).hexdigest(),
        'corrected_report_sha256': item['report_sha256'], 'new_context_classification': 'unknown'})
result = {'status': 'post_prediction_gap_diagnostic_not_quality_acceptance',
    'control_commit': summary['control_commit'], 'approved_label_consumption_sha256': hashlib.sha256(consumption.read_bytes()).hexdigest(),
    'cases': rows, 'labels_read_only_after_all_twenty_predictions_frozen': True,
    'aggregate_metrics_calculated': False, 'new_human_approvals': 0, 'release_ready': False}
with (base / 'source-gap-diagnostics.json').open('x') as handle:
    handle.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('FROZEN_ROLE_GAP_DIAGNOSTICS', len(rows))
