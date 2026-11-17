"""Archive the single accepted F1 snapshot, exact costs and pending review requests."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
load = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


candidate, protocol, comparison = (load(HERE / p) for p in ('candidate.json', 'protocol.json', 'comparison.json'))
assert comparison['development_accepted']
control = Path(candidate['control'])
assert not subprocess.check_output(['git', 'status', '--porcelain'], cwd=control)
for name, digest in candidate['sha256'].items():
    assert sha(control / name) == sha(ROOT / name) == digest
for phase in ('tests', 'indexes-replay', 'gates'):
    origin = control.parent / phase
    assert load(origin / 'completed.json')['candidate_commit'] == candidate['commit']
    shutil.copytree(origin, HERE / 'checks' / phase)
log = (HERE / 'checks/tests/tests.log').read_text()
match = re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK', log)
assert match
for name in ('targeted-initial', 'targeted-final'):
    shutil.copy2(Path('/private/tmp') / ('cirrodata-f1-' + name + '.log'), HERE / (name + '.log'))
costs = comparison['physical_costs_all20']
save(HERE / 'execution-costs.json', {
    'format': 'f1-all-attempt-costs/v1', 'candidate_commit': candidate['commit'],
    'fixed_prediction_attempts': 20, 'new_followup_attempts': 0,
    'source_bytes_all20': comparison['source_bytes_all20'],
    'previous_source_bytes_all20': sum(r['previous_source_bytes'] for r in costs),
    'source_bytes_original9': comparison['source_bytes_original9'],
    'golden_bytes_included_in_source': sum(r['golden_bytes_included'] for r in costs),
    'loaded_index_metadata_bytes': sum(r['loaded_metadata_bytes'] for r in costs),
    'helper_catalog_retained_bytes': sum(r['catalog_retained_bytes'] for r in costs),
    'serialized_report_bytes': sum(r['report_bytes'] for r in costs),
    'serialized_report_delta_bytes': sum(r['report_bytes'] - r['previous_report_bytes'] for r in costs),
    'source_bytes_without_successful_report': 0, 'cache_source_bytes': 0,
    'source_diagnostic_body_bytes': 0, 'index_rebuilds': 0,
    'unfrozen_Doris_predictions': 0, 'Doris_runtime': False,
    'unit_tests': int(match[1]), 'unit_seconds': float(match[2]),
    'unmeasured': ['all index/hash-validation disk IO', 'repeated diagnostic metadata IO',
                   'independent Agent and human intervention cost'],
    'measurement_scope': 'inspection Git source including golden and unsuccessful reads; metadata reported separately; no full-disk-IO claim',
    'cases': costs})
requests = []
for case in comparison['cases']:
    if not case['candidate_unknown_context']:
        continue
    cid = case['case_id']
    directory = HERE / 'review' / cid
    directory.mkdir(parents=True)
    replay = HERE / 'checks/indexes-replay/replay'
    report_path = replay / 'reports' / (cid + '.report.json')
    report = load(report_path)
    source_input = next((replay / 'workspace/inputs' / cid).iterdir())
    input_path = directory / ('input' + source_input.suffix)
    shutil.copy2(source_input, input_path)
    indexed = {r['path']: r['blob_id'] for r in report['files']}
    request = {'format': 'investigation-context-review-request/v1', 'reviewer': 'gaotianpeng',
        'case_id': cid, 'baseline_commit': report['baseline_commit'],
        'input': {'path': input_path.name, 'sha256': sha(input_path)},
        'prediction_commit': candidate['commit'],
        'frozen_prediction': {'path': str(report_path.relative_to(ROOT)), 'sha256': sha(report_path)},
        'items': [{'path': path, 'blob_id': indexed[path]} for path in sorted(case['candidate_unknown_context'])],
        'instructions': 'Classify exact baseline/blob context as relevant, unrelated, or insufficient with source reasons and participation disclosures. Do not view linked prediction rankings before conclusion. No applicability/duty rejudgment, private answers, execution or release authorization.'}
    path = directory / 'request.json'
    save(path, request)
    save(directory / 'return-template.json', {'format': 'investigation-context-review-return/v1',
        'request_sha256': sha(path), 'reviewer': 'gaotianpeng', 'source': 'explicit_human_response',
        'independence': {'participated_in_localization': None, 'participated_in_rule_changes': None,
                         'prediction_rankings_viewed_before_conclusion': None},
        'reviewed_at_utc': None, 'case_id': cid, 'baseline_commit': report['baseline_commit'],
        'input_sha256': sha(input_path), 'prediction_commit': candidate['commit'],
        'prediction_sha256': sha(report_path), 'human_response': {'path': None, 'sha256': None},
        'items': [{**item, 'classification': None, 'reason': None} for item in request['items']]})
    requests.append({'path': str(path.relative_to(ROOT)), 'sha256': sha(path),
        'case_id': cid, 'item_count': len(request['items'])})
save(HERE / 'parallel-review-worklist.json', {
    'format': 'f1-parallel-review-worklist/v1', 'status': 'prepared_locally_not_sent',
    'new_independent_results_received': 0, 'blocks_development': False,
    'new_context_items': 4, 'requests': requests,
    'independence_validation': 'evaluation.context_review_return.validate_return',
    'recompute_note': 'Future true returns must be saved separately and applied to all affected arms; do not overwrite comparison or reuse R1-specific recompute_noise arm names.',
    'existing_parallel_worklist': 'evaluation/r2-helper-chain-20261117-v1/parallel-review-worklist.json',
    'completed_not_requested_again': ['five_context_files', '62746_historical_scores'],
    'first_pass_noise_gate_already_proven_by_worst_case': [36, 84]})
now = datetime.datetime.now(datetime.timezone.utc)
elapsed = (now - datetime.datetime.fromisoformat(protocol['locked_utc'])).total_seconds()
assert elapsed < 8 * 3600
save(HERE / 'status.json', {
    'format': 'f1-current-state/v1', 'base_commit': protocol['base_commit'],
    'candidate_commit': candidate['commit'], 'status': 'bounded_target_met_stop',
    'first_pass': comparison['first_pass'], 'new_complete_hits': comparison['new_complete_hits'],
    'lost_complete_hits': comparison['lost_complete_hits'], 'development_accepted': True,
    'first_pass_score_scope': 'frozen v2 retrieval only; not complete source bodies or independent coverage',
    'target_all_necessary_source_bodies_read': False,
    'target_necessary_test_golden_links_observed': 7,
    'source_bytes_all20': comparison['source_bytes_all20'],
    'source_bytes_original9': comparison['source_bytes_original9'],
    'unit_tests_passed': int(match[1]), 'engineering_gates_passed': True,
    'behavior_snapshots_used': 1, 'behavior_snapshots_limit': 2,
    'stop_reason': 'Target gained; prior seven retained; conservative noise and original budgets pass. End F1 without another candidate or scope expansion.',
    'independent_context': 'four_new_items_pending_actual_reply',
    'formal_quality': 'current_whole_cohort_not_evaluated',
    'new_package_CI_and_approvals': 'not_executed', 'release_ready': False,
    'repeat_R3': False, 'VERSION': '0.17.0', 'thresholds_changed': False,
    'private_labels_read': False, 'Doris_runtime': False, 'new_cases': 0,
    'finished_utc': now.isoformat(), 'wall_upper_bound_seconds': elapsed})
save(HERE / 'diagnostics.json', {
    'format': 'f1-debug-and-harness-diagnostics/v1', 'before_frozen_prediction': [
        {'event': 'system_python_missing_yaml', 'returncode': 1, 'Doris_predictions': 0},
        {'event': 'synthetic_initial_tests', 'tests': 33, 'errors': 2,
         'reason': 'new candidates wrongly passed through method-only business validation; separate explicit entry provenance',
         'log': 'targeted-initial.log', 'Doris_predictions': 0},
        {'event': 'synthetic_final_tests', 'tests': 21, 'errors': 0, 'log': 'targeted-final.log'}],
    'after_freeze': [
        {'event': 'bundle_export_range_without_named_ref', 'returncode': 128,
         'log': 'freeze.log', 'corrected': 'same unchanged snapshot exported with HEAD and ^base',
         'product_changed': False, 'Doris_predictions_repeated': 0},
        {'event': 'score_invoked_before_summary_written', 'returncode': 1,
         'reason': 'summary.json not yet present; no result written; waited for completed phase then scored',
         'Doris_predictions_repeated': 0}],
    'frozen_fixed20_runs': 1, 'debug_and_export_failures_recorded': True, 'failed_Doris_attempts': 0})
print(json.dumps({'candidate_commit': candidate['commit'], 'tests': int(match[1]),
    'first_pass': comparison['first_pass'], 'elapsed_seconds': elapsed}, ensure_ascii=False))
