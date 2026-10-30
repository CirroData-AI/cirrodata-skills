from pathlib import Path
import hashlib
import json
import subprocess

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUT = BASE / 'repository-rechecks'
rows = []
for path in sorted(OUT.glob('*-selection.json')):
    current = json.loads(path.read_bytes())
    old_path = ROOT / 'evaluation/evidence/0.16.0/context-trimming-clean-99a172c-v1/source-selection-structured' / f'{current["branch"]}-{current["family"]}-row.json'
    previous = json.loads(old_path.read_bytes())
    old_diagnostics = previous['runs']['after']['selection_diagnostics']
    new_diagnostics = current['selection_diagnostics']
    differences = {key: {'old': old_diagnostics.get(key), 'new': new_diagnostics.get(key)}
        for key in old_diagnostics.keys() | new_diagnostics.keys() if old_diagnostics.get(key) != new_diagnostics.get(key)}
    allowed_differences = {'scored_files', 'trimmed_files', 'omitted_source_candidates'}
    assert set(differences).issubset(allowed_differences), differences
    assert current['core_selection_same'] and current['companions_same'] and current['budget_same']
    rows.append({'branch': current['branch'], 'family': current['family'],
        'core_selection_equal': True, 'companion_equal': True, 'budget_equal': True,
        'raw_diagnostics_equal': not differences, 'diagnostic_differences': differences,
        'old_index_hashes': previous['existing_index_sha256'], 'fresh_index_hashes': current['index_sha256'],
        'current_report_sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
assert len(rows) == 6
old_evaluation = ROOT / 'evaluation/evidence/0.16.0/context-trimming-clean-99a172c-v1/cohort-evaluation.json'
current_evaluation = OUT / 'nine-case-evaluation.json'
old = json.loads(old_evaluation.read_bytes())
new = json.loads(current_evaluation.read_bytes())
assert old['metrics']['blocker_accuracy'] == new['metrics']['blocker_accuracy'] == 0.888889
incorrect = [item['case_id'] for item in new['case_results'] if not item['blocker_correct']]
assert incorrect == ['issue-60213-cloud-restore-state']
assessment = {'status': 'selection_non_regression_pass_with_disclosed_diagnostic_differences', 'rows': rows,
    'comparison_limit': 'Fresh bound tracked-file indexes versus historical 0.16.0 cached indexes; raw diagnostic counters/field set are not identical. Do not claim full byte equivalence.',
    'scoped_pass': 'Ordered selected paths, scores, sources, Git blobs, file hashes, companions and byte budget are unchanged for all six rows.',
    'initial_difference_summary_preserved': True,
    'nine_case_report_limit': {'localization_non_regression': 'passed', 'root_cause_group_recall': new['metrics']['root_cause_group_recall'],
        'required_tests_exact_rate': new['metrics']['required_tests_exact_rate'], 'unrelated_allowed_files': new['metrics']['unrelated_allowed_files'],
        'immutability_rate': new['metrics']['pre_executor_immutability_rate'], 'blocker_accuracy': new['metrics']['blocker_accuracy'],
        'blocker_accuracy_previous_0_16_0': old['metrics']['blocker_accuracy'], 'known_case': incorrect[0],
        'reason': 'Repository-only replay does not run a Cloud environment preflight; predicted none versus expected environment. Existing historical limitation, not a new regression or full runtime acceptance.'},
    'runtime_or_branch_qualification_claim': False, 'held_out_claim': False}
with (OUT / 'selection-differences-review.json').open('x') as stream:
    json.dump(assessment, stream, indent=2)
    stream.write('\n')
print(json.dumps({'status': assessment['status'], 'rows': len(rows), 'known_blocker_accuracy': new['metrics']['blocker_accuracy']}))
