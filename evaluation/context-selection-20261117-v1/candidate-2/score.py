"""Frozen development comparison; independent context truth applies to all arms."""
import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
candidate = json.loads((HERE / 'candidate.json').read_text())
CONTROL = Path(candidate['control'])
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.file_roles import is_test_path, ROLE_POLICY
from evaluation.investigation_scoring import score_separated, bound_test_evidence
from evaluation.context_review_return import consume

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name, expected in candidate['sha256'].items():
    assert sha(CONTROL / name) == expected, name
protocol = json.loads((HERE.parent / 'protocol.json').read_text())
lock_ref = protocol['fixed_input_lock']
assert sha(ROOT / lock_ref['path']) == lock_ref['sha256']
lock = json.loads((ROOT / lock_ref['path']).read_text())
review_root = ROOT / 'evaluation/r1-context-review-20261117'
receipt = json.loads((review_root / 'returns-gaotianpeng-v1/receipt.v1.json').read_text())
assert receipt['result'] == protocol['independent_context_result']
review = consume(ROOT, receipt['request'], receipt['frozen_comparison'], receipt['result'])
review_result = json.loads((ROOT / receipt['result']['path']).read_text())
assert review['status'] == 'independent_result_consumed'
FROZEN = ROOT / 'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1'
quality = json.loads((FROZEN / 'quality/quality.json').read_text())
prior_consumption = json.loads((FROZEN / 'quality/consumption.json').read_text())
labels = {r['case_id']: copy.deepcopy(r['structured_label']) for r in prior_consumption['cases'] if r.get('structured_label')}
label = labels[review_result['case_id']]
for item in review_result['items']:
    assert item['path'] not in label['source_blobs']
    if item['classification'] == 'insufficient':
        continue
    label['source_blobs'][item['path']] = item['blob_id']
    key = 'relevant_context_paths' if item['classification'] == 'relevant' else 'unrelated_paths'
    label[key].append(item['path'])
manifest = json.loads((FROZEN / 'quality/baseline.json').read_text())
NEW = CONTROL.parent / 'indexes-replay/replay'
summary = json.loads((NEW / 'summary.json').read_text())
assert summary['control_commit'] == candidate['commit'] and summary['labels_consumed_by_predictor'] is False
locked = {r['case_id']: r for r in lock['cases']}
assert len(summary['cases']) == 20 and {r['case_id'] for r in summary['cases']} == set(locked)
R1 = ROOT / 'evaluation/r1-scheduling-fix-20261116/revision-2/checks/indexes-replay/replay/reports'
S4 = ROOT / 'evaluation/evolution-20261116/s3-summary/replay/reports'
physical_keys = ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes',
                 'inspected_bytes', 'inspected_files', 'golden_bytes', 'golden_files', 'total_search_probes')
physical_checks = []
for item in summary['cases']:
    cid = item['case_id']
    assert item['input_sha256'] == locked[cid]['input_sha256'] and item['baseline_commit'] == locked[cid]['baseline']
    current = json.loads((NEW / 'reports' / (cid + '.report.json')).read_text())
    previous = json.loads((R1 / (cid + '.report.json')).read_text())
    assert all(current['budget'].get(k) == previous['budget'].get(k) for k in physical_keys), cid
    old_paths = {(r['path'], r['blob_id'], r['inspection_status']) for r in previous['files']}
    assert {(r['path'], r['blob_id'], r['inspection_status']) for r in current['files']} <= old_paths, cid
    assert [r for r in current['files'] if r['kind'] == 'test'] == [r for r in previous['files'] if r['kind'] == 'test'], cid
    assert not any(current[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests'))
    assert current['automatic_mutation_authorized'] is False
    physical_checks.append({'case_id': cid, 'physical_budget_and_cost_equal': True,
        'display_subset_of_prior': True, 'test_records_unchanged': True,
        'inspected_bytes': current['budget']['inspected_bytes'],
        'deferred_display_count': current['budget']['source_context_selection']['deferred_count']})

ARMS = ('0d6317b', '4b13e25', 'S4', 'reviewed_R1', 'candidate')
def arm(report, bridge):
    context = copy.deepcopy(report['files'])
    if bridge:
        for item in context:
            item['kind'] = 'test' if is_test_path(item['path']) else 'source'
    return {'context': context, 'test_evidence': bound_test_evidence(context)}

rows = []
for case in quality['cases']:
    cid = case['case_id']
    row = {'case_id': cid, 'cohort': case.get('cohort'), 'old_disposition_gaps': case.get('gaps', [])}
    if not case.get('candidate') or not case.get('baseline'):
        row['status'] = 'original_unscored_disposition_retained'
        rows.append(row)
        continue
    base_ref = manifest['cases'][cid]['report']
    base_path = FROZEN / base_ref['path'] if base_ref else None
    if base_path:
        assert sha(base_path) == base_ref['sha256']
    paths = {'4b13e25': FROZEN / 'investigation/reports' / (cid + '.report.json'),
             'S4': S4 / (cid + '.report.json'), 'reviewed_R1': R1 / (cid + '.report.json'),
             'candidate': NEW / 'reports' / (cid + '.report.json')}
    reports = {name: json.loads(path.read_text()) for name, path in paths.items()}
    reports['0d6317b'] = json.loads(base_path.read_text()) if base_path else {'files': [], 'budget': {}}
    row['reports_sha256'] = {name: sha(path) for name, path in paths.items()}
    row['reports_sha256']['0d6317b'] = sha(base_path) if base_path else None
    row.update(scores={}, unknown_context={}, inspected_bytes={}, context_paths={})
    label = labels[cid]
    known = set(label['source_blobs']) | set(label['relevant_context_paths']) | set(label['unrelated_paths'])
    for name, report in reports.items():
        row['unknown_context'][name] = sorted({f['path'] for f in report['files']} - known)
        row['context_paths'][name] = [f['path'] for f in report['files']]
        row['inspected_bytes'][name] = report['budget'].get('inspected_bytes', 0)
        for bridge in (False, True):
            key = name + ('/shared_role_bridge' if bridge else '/legacy')
            try:
                row['scores'][key] = score_separated(label, arm(report, bridge), 5,
                    **({'role_classifier': is_test_path} if bridge else {}))
            except ValueError as exc:
                row['scores'][key] = {'error': str(exc)}
    row['status'] = 'compared'
    rows.append(row)
original = [r for r in rows if r.get('cohort') == 'original' and r['status'] == 'compared']
assert len(original) == 9
metrics = {}
for name in ARMS:
    for variant in ('legacy', 'shared_role_bridge'):
        key = name + '/' + variant
        scores = [r['scores'][key] for r in original]
        assert not any('error' in score for score in scores), key
        unrelated = sum(s['unrelated_files'] for s in scores)
        total = sum(s['context_files'] for s in scores)
        unknown = sum(len(r['unknown_context'][name]) for r in original)
        metrics[key] = {'scorable': len(scores), 'complete_hits': sum(s['complete_responsibility_hit'] for s in scores),
            'known_unrelated': unrelated, 'context_count': total, 'unclassified_context_count': unknown,
            'noise_ratio': unrelated / total if total and not unknown else None,
            'noise_ratio_lower_bound': unrelated / total if total else None,
            'noise_ratio_upper_bound': (unrelated + unknown) / total if total else None,
            'cumulative_inspected_bytes': sum(r['inspected_bytes'][name] for r in original)}
old = metrics['reviewed_R1/shared_role_bridge']
assert (old['complete_hits'], old['known_unrelated'], old['unclassified_context_count'], old['context_count']) == (7, 47, 3, 96)
current = metrics['candidate/shared_role_bridge']
lost = [r['case_id'] for r in original if r['scores']['reviewed_R1/shared_role_bridge']['complete_responsibility_hit']
        and not r['scores']['candidate/shared_role_bridge']['complete_responsibility_hit']]
acceptance = {'original_seven_preserved': not lost and current['complete_hits'] >= 7,
    'noise_upper_not_above_S4': (current['known_unrelated'] + current['unclassified_context_count']) * 96 <= 46 * current['context_count'],
    'noise_upper_not_above_4b13e25': (current['known_unrelated'] + current['unclassified_context_count']) * 95 <= 47 * current['context_count'],
    'physical_costs_unchanged_all20': True, 'test_evidence_unchanged_all20': True}
result = {'format': 'context-selection-development-comparison/v1', 'role_policy': ROLE_POLICY,
    'candidate_commit': candidate['commit'], 'independent_context_result': receipt['result'],
    'cases': rows, 'original_metrics': metrics, 'lost_complete_hits': lost, 'acceptance': acceptance,
    'engineering_progress_passed': all(acceptance.values()), 'physical_checks_all20': physical_checks,
    'first_pass_source_bytes_all20': sum(r['inspected_bytes'] for r in physical_checks),
    'new_unknown_context_paths': False, 'new_held_out_claim': False, 'release_ready': False,
    'frozen_original_predictions_overwritten': False}
path = HERE / 'comparison.json'
if path.exists():
    assert json.loads(path.read_text()) == result, 'do not overwrite archived scores'
else:
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'candidate': current, 'lost_hits': lost, 'acceptance': acceptance,
    'engineering_progress_passed': result['engineering_progress_passed'], 'first_pass_source_bytes_all20': result['first_pass_source_bytes_all20']}, ensure_ascii=False))
