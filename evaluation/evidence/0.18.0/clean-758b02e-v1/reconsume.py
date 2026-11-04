"""Recheck archived bytes and bounded outcomes; not live profile/quality acceptance."""
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONTROL = '758b02e8b77eb5ce85a75cd193e1212326a3e6c6'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((BASE / path).read_bytes())


inventory = read('inventory.json')
actual = {str(p.relative_to(BASE)) for p in BASE.rglob('*') if p.is_file() and p != BASE / 'inventory.json'}
assert actual == {r['path'] for r in inventory['files']}
for row in inventory['files']:
    path = BASE / row['path']
    assert not path.is_symlink() and path.resolve().is_relative_to(BASE)
    assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
summary = read('investigation/summary.json')
comparison = read('investigation/comparison.json')
assert summary['control_commit'] == comparison['control_commit'] == CONTROL
assert len(summary['cases']) == comparison['schemas_passed'] == 17
assert comparison['original_fifteen'] == {'clues_found': 13, 'evidence_required': 2}
assert comparison['extension'] == {'clues_found': 2}
for case in summary['cases']:
    path = BASE / 'investigation' / (case['case_id'] + '.report.json')
    report = json.loads(path.read_bytes())
    assert sha(path) == case['report_sha256']
    assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
    assert not report['automatic_mutation_authorized']
for case in comparison['cases']:
    assert all(case[k] for k in ('frozen_input_equal', 'baseline_equal', 'query_equal', 'initial_budget_limits_equal'))
assert len(read('investigation/generated-cycles.json')['cases']) == 4
recovery = read('recovery/summary.json')
assert recovery['control_commit'] == CONTROL and len(recovery['cases']) == 2
assert sum(c['active_interruption'] for c in recovery['cases']) == 1
assert all(c['identical_request_new_source_read_bytes'] == 0 and c['original_report_preserved'] for c in recovery['cases'])
nonregression = read('non-regression/summary.json')
assert nonregression['control_commit'] == CONTROL and nonregression['status'] == 'passed'
assert nonregression['nine_case_repository_replay'] == 'passed' and nonregression['rows'] == 6
for branch in ('branch-3.1', 'branch-4.0', 'branch-4.1'):
    for family in ('fe', 'be'):
        row = read('non-regression/' + branch + '-' + family + '.json')
        assert row['control_commit'] == CONTROL
        assert all(row[k] for k in ('core_selection_same', 'diagnostics_same', 'companions_same', 'budget_same'))
nine = read('non-regression/nine-case-comparison.json')
assert nine['status'] == 'passed' and len(nine['cases']) == 9
assert nine['current_report_sha256'] == sha(BASE / 'non-regression/nine-case-evaluation.json')
assert 'NotADirectoryError' in (BASE / 'orchestration/investigation-first-failed.log').read_text()
assert 'not a git repository' in (BASE / 'orchestration/cross-branch-first-failed.log').read_text()
print(json.dumps({'status': 'archived_source_evidence_reconsumed', 'files': len(actual),
                  'control_commit': CONTROL, 'reports': 17, 'action_cycles': 4,
                  'recovery_comparisons': 2, 'cross_branch_comparisons': 6,
                  'quality_metrics_evaluated': False, 'runtime_executed': False, 'held_out_claim': False}))
