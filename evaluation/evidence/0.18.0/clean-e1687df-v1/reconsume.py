"""Check frozen source-replay bytes and bounded outcomes, not quality or runtime."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

BASE = Path(__file__).resolve().parent
CONTROL = 'e1687df6831ae62c56c1058acbdd302693182251'
PRIOR = BASE.parent / 'clean-cea00d7-v1' / 'investigation'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((BASE / path).read_bytes())


inventory = read('inventory.json')
entries = list(BASE.rglob('*'))
assert not any(path.is_symlink() for path in entries), 'archive contains a symlink'
actual = {str(p.relative_to(BASE)) for p in entries if p.is_file() and p != BASE / 'inventory.json'}
rows = inventory['files']
assert inventory['control_commit'] == CONTROL
assert len(rows) == len({r['path'] for r in rows})
assert actual == {r['path'] for r in rows}, 'archive inventory incomplete or has unexpected files'
for row in rows:
    path = PurePosixPath(row['path'])
    assert not path.is_absolute() and '..' not in path.parts and str(path) == row['path']
    target = BASE / row['path']
    assert target.stat().st_size == row['size_bytes'] and sha(target) == row['sha256']

summary = read('investigation/summary.json')
comparison = read('investigation/comparison.json')
assert summary['control_commit'] == comparison['control_commit'] == CONTROL
assert comparison['comparison_control_commit'] == 'cea00d731769497beb62074000bffdd2da279ecb'
assert len(summary['cases']) == comparison['schemas_passed'] == 17
assert len({r['case_id'] for r in summary['cases']}) == 17
assert comparison['original_fifteen'] == {'clues_found':13, 'evidence_required':2}
assert comparison['extension'] == {'clues_found':2}
assert summary['runtime_executed'] is False and summary['held_out_claim'] is False
assert summary['source_worktrees_unchanged'] is True
assert comparison['quality_metrics_calculated'] is False
by_id = {r['case_id']:r for r in comparison['cases']}
for case in summary['cases']:
    cid = case['case_id']
    report_path = BASE / 'investigation' / (cid + '.report.json')
    contract_path = BASE / 'investigation' / (cid + '.contract.json')
    report = json.loads(report_path.read_bytes())
    contract = json.loads(contract_path.read_bytes())
    old_path = PRIOR / (cid + '.report.json')
    old_contract_path = PRIOR / (cid + '.contract.json')
    assert old_path.is_file() and old_contract_path.is_file(), 'previous committed archive required'
    old = json.loads(old_path.read_bytes())
    old_contract = json.loads(old_contract_path.read_bytes())
    assert sha(report_path) == case['report_sha256'] == by_id[cid]['new_report_sha256']
    assert sha(old_path) == by_id[cid]['old_report_sha256']
    assert case['control_commit'] == CONTROL and case['outcome'] == 'report_produced'
    assert report['input_sha256'] == sha(contract_path)
    assert old['input_sha256'] == sha(old_contract_path)
    assert contract['evidence'][0]['sha256'] == old_contract['evidence'][0]['sha256'] == case['input_sha256']
    source = BASE / 'investigation/workspace/inputs' / report['run_id'] / 'input.yaml'
    assert sha(source) == case['input_sha256'] and source.stat().st_size == contract['evidence'][0]['size']
    assert contract['query'] == old_contract['query']
    assert report['baseline_commit'] == old['baseline_commit'] == case['baseline_commit']
    assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
    assert report['automatic_mutation_authorized'] is False
    assert all(item['editable'] is False for item in report['files'])
    for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
        assert report['budget'][key] == old['budget'][key]
    assert len(report['budget']['hypothesis_schedule']['query_proposals']) <= 8
    assert all(by_id[cid][key] is True for key in
               ('frozen_input_equal','baseline_equal','query_equal','initial_budget_limits_equal','permissions_empty'))

cycles = read('investigation/generated-cycles.json')
assert cycles['control_commit'] == CONTROL and len(cycles['cases']) == 4
for case in cycles['cases']:
    cid = case['case_id']
    state = read('investigation/' + cid + '.action-resolved.json')
    assert state['state'] == 'assessed_unreviewed'
    assert not state['allowed_files'] and state['automatic_mutation_authorized'] is False
    assert not any(q['proposal_id'] == case['proposal_id'] for q in state['hypothesis_feedback']['next_questions'])
    assert all(h['root_cause_confirmed'] is False and h['independent_review'] is False
               for h in state['hypothesis_feedback']['hypotheses'])

recovery = read('recovery/summary.json')
assert recovery['control_commit'] == CONTROL and len(recovery['cases']) == 2
assert sum(c['active_interruption'] for c in recovery['cases']) == 1
assert all(c['identical_request_new_source_read_bytes'] == 0 and c['original_report_preserved']
           and c['resumed_source_read_bytes'] < c['cold_source_read_bytes'] for c in recovery['cases'])
interrupted = next(c for c in recovery['cases'] if c['active_interruption'])
assert interrupted['manual_lock_recovery'] is True
assert interrupted['interrupted_attempt']['status_rejected_stale_lock'] is True
assert recovery['runtime_executed'] is False and recovery['held_out_claim'] is False
drift = read('recovery/controlled-drift.json')
assert drift['control_commit'] == CONTROL and drift['observed'] == 'rejected'
assert drift['history_and_read_ledger_unchanged'] is True
assert drift['source_worktree_unchanged'] is True
assert drift['original_input_sha256'] != drift['corrupted_input_sha256']
assert 'evidence hash or size drifted' in drift['error']['message']
assert drift['runtime_executed'] is False and drift['automatic_mutation_authorized'] is False

nonregression = read('non-regression/summary.json')
assert nonregression['control_commit'] == CONTROL and nonregression['status'] == 'passed'
assert nonregression['nine_case_repository_replay'] == 'passed' and nonregression['rows'] == 6
for branch in ('branch-3.1','branch-4.0','branch-4.1'):
    for family in ('fe','be'):
        row = read('non-regression/' + branch + '-' + family + '.json')
        assert row['control_commit'] == CONTROL
        assert all(row[key] for key in ('core_selection_same','diagnostics_same','companions_same','budget_same'))
nine = read('non-regression/nine-case-comparison.json')
assert nine['status'] == 'passed' and len(nine['cases']) == 9
assert nine['current_provenance']['control_plane_commits'] == [CONTROL]
assert nine['current_report_sha256'] == sha(BASE / 'non-regression/nine-case-evaluation.json')
for path in sorted((BASE / 'nine-case-workspace/predictions').glob('*.json')):
    prediction = json.loads(path.read_bytes())
    assert prediction['generation']['control_plane_commit'] == CONTROL
    assert prediction['generation']['control_plane_worktree_clean'] is True
    assert prediction['manifest']['worktree_unchanged_before_executor'] is True
assert len(list((BASE / 'nine-case-workspace/predictions').glob('*.json'))) == 9

review = read('review/consumption.json')
assert review['independent_responses'] == 11 and review['independent_supports'] == 9
assert review['structured_labels_verified'] == 0 and review['quality_metrics_calculated'] is False
assert review['responsibility_recall'] is None and review['unrelated_context_fraction'] is None
assert not review['allowed_files'] and not review['required_tests'] and review['automatic_mutation_authorized'] is False

quality = read('quality/quality.json')
qsummary = read('quality/summary.json')
assert qsummary['control_commit'] == CONTROL and qsummary['control_worktree_clean'] is True
assert qsummary['status'] == 'formal_label_missing_block_verified_not_quality_acceptance'
assert sha(BASE/'quality/quality.json') == qsummary['quality_report_sha256']
assert sha(BASE/'quality/baseline.json') == qsummary['baseline_manifest_sha256']
assert sha(BASE/'quality/candidate.json') == qsummary['candidate_manifest_sha256']
assert quality['status'] == 'blocked' and quality['attempt_denominator'] == 17
assert quality['independent_responses'] == 11 and quality['structured_labels_verified'] == 0
assert quality['original_metrics'] is None and quality['quality_metrics_calculated'] is False
assert not quality['allowed_files'] and not quality['required_tests']
assert quality['automatic_mutation_authorized'] is False and quality['release_ready'] is False
for name, expected in quality['scoring_implementation_sha256'].items():
    assert sha(BASE/'quality/source-snapshot'/name) == expected
candidate = read('quality/candidate.json')
assert candidate['arm'] == 'candidate' and len(candidate['cases']) == 17
for cid, row in candidate['cases'].items():
    assert row['control_commit'] == CONTROL and row['outcome'] == 'report_produced'
    for kind in ('report','contract','result'):
        name = cid + '.' + kind + '.json'
        assert row[kind]['path'] == 'investigation/evidence/' + name
        assert sha(BASE/'investigation'/name) == row[kind]['sha256']
assert all(c['baseline_outcome']=='unavailable' for c in quality['cases'] if c['cohort']=='extension')

log = (BASE / 'engineering/full-test.log').read_text()
assert re.search(r'^Ran 718 tests in [0-9.]+s$',log,re.M) and re.search(r'^OK$',log,re.M)
acceptance = read('acceptance.json')
assert acceptance['control_commit'] == CONTROL and acceptance['quality_acceptance'] == 'blocked_pending_human_labels_and_coverage'
assert acceptance['runtime_executed'] is False and acceptance['held_out_claim'] is False
print(json.dumps({'status':'archived_source_replay_reconsumed','control_commit':CONTROL,
                  'files':len(actual),'investigation_reports':17,'action_cycles':4,
                  'recovery_comparisons':2,'cross_branch_comparisons':6,'nine_case_non_regression':'passed',
                  'quality_metrics_calculated':False,'runtime_executed':False,'held_out_claim':False}))
