"""Freeze this development iteration, preserving prior reports and approvals."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
probe = Path('/private/tmp/v018-native-chain-20261109-v4')
old = control / 'evaluation/evidence/0.18.0/development-20261109-retrieval-v1'
output = control / 'evaluation/evidence/0.18.0/development-20261109-native-chain-v2'
tests = Path('/private/tmp/v018-native-chain-full-tests-final2.log')
text = tests.read_text()
assert re.search(r'^Ran 948 tests in [0-9.]+s$', text, re.M) and re.search(r'^OK$', text, re.M)
assert (probe / 'summary.json').is_file()
output.mkdir(parents=True, exist_ok=False)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(relative, value):
    path = output / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def copy(source, relative):
    path = output / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    assert not path.exists()
    shutil.copyfile(source, path)

assert sha(old / 'inventory.json') == '5122c9e841e5cb7e1b1646b0ad6a38ca1c12adbbaf955068401387c6127c07a7'
for row in json.loads((old / 'inventory.json').read_bytes())['files']:
    path = old / row['path']
    assert sha(path) == row['sha256'] and path.stat().st_size == row['size_bytes']
previous_cases = {r['case_id']: r for r in json.loads((old / 'predictions/summary.json').read_bytes())['cases']}
current_cases = {r['case_id']: r for r in json.loads((probe / 'summary.json').read_bytes())['cases']}
assert set(current_cases) == set(previous_cases) and len(current_cases) == 6
comparisons = []
for case, row in sorted(current_cases.items()):
    assert row['input_sha256'] == previous_cases[case]['input_sha256']
    assert row['baseline_commit'] == previous_cases[case]['baseline_commit']
    path = probe / (case + '.report.json')
    before_path = old / 'predictions' / path.name
    before, after = [json.loads(p.read_bytes()) for p in (before_path, path)]
    assert after['required_tests'] == after['allowed_files'] == after['allowed_test_files'] == []
    assert after['automatic_mutation_authorized'] is False
    budget = after['budget']
    assert budget['inspected_bytes'] <= 262144 and budget['total_search_probes'] <= 12
    assert budget['native_companions']['shared_metadata_bytes'] <= 64 * 1024 * 1024
    assert all(r['depth'] <= 2 for r in budget['native_companions']['records'])
    old_paths, new_paths = [{r['path'] for r in report['files']} for report in (before, after)]
    comparisons.append({'case_id': case, 'input_sha256': row['input_sha256'],
        'baseline_commit': row['baseline_commit'], 'old_report_sha256': sha(before_path),
        'new_report_sha256': sha(path), 'added_paths': sorted(new_paths - old_paths),
        'removed_paths': sorted(old_paths - new_paths),
        'native_companions': budget['native_companions']['records'],
        'expected_error_candidates': budget['unreviewed_expected_exception_tests'],
        'quality_metrics': None, 'new_context_classification': 'unknown', 'runtime_verified': False})
    copy(path, 'predictions/' + path.name)
copy(probe / 'summary.json', 'predictions/summary.json')
copy(Path('/private/tmp/v018-retrieval-20261109.py'), 'orchestration/probe.py')
copy(Path(__file__), 'orchestration/freeze.py')
copy(tests, 'validation/full-tests.log')
copy(Path('/private/tmp/v018-native-chain-targeted-final2.log'), 'validation/targeted-tests.log')
copy(Path('/private/tmp/v018-native-chain-gates-final.log'), 'validation/static-gates.log')
for name in ('business_navigation', 'java_entry_navigation', 'localization_investigation',
             'sql_assertion_evidence', 'sql_problem_features', 'callable_declarations',
             'source_clues', 'native_companions', 'exception_test_clues'):
    copy(control / 'cirrodata_skills' / (name + '.py'), 'implementation/' + name + '.py')
write('comparison.json', {'status': 'development_only_not_full_quality_or_non_regression', 'cases': comparisons})
framework_source = subprocess.check_output(['git', '-C', '/private/tmp/v018-protocol-build.Q96p9J/doris31',
    'show', '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537:regression-test/framework/src/main/groovy/org/apache/doris/regression/action/TestAction.groovy']).decode()
assert 'Assert.assertTrue("Expect exception msg contains' in framework_source.splitlines()[71]
write('framework-countercheck.json', {'status': 'source_countercheck_not_prediction_input',
    'navigation_line_erratum': {'retained_initial_record': 'evaluation/evidence/0.18.0/development-20261109-native-chain-v1/framework-countercheck.json',
        'retained_record_sha256': sha(control / 'evaluation/evidence/0.18.0/development-20261109-native-chain-v1/framework-countercheck.json'),
        'old_navigation_line': 78, 'correct_navigation_line': 72,
        'source_blob_or_semantic_conclusion_changed': False, 'predictions_or_approvals_changed': False},
    'baseline_commit': '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',
    'observations': [
        {'path': 'regression-test/framework/src/main/groovy/org/apache/doris/regression/suite/Suite.groovy',
         'blob_id': 'db312c159028d65a9f54e4aa4c18375feac77564', 'line': 798,
         'observation': 'test(Closure) delegates to TestAction through runAction.'},
        {'path': 'regression-test/framework/src/main/groovy/org/apache/doris/regression/action/TestAction.groovy',
         'blob_id': 'ebee498da98c850e6170fe3f19a1cb536b28d582', 'line': 72,
         'observation': 'Expected exception branch asserts both exception presence and message containment; this is not a successful result/golden assertion.'}],
    'runtime_verified': False, 'automatic_test_admission': False, 'framework_bindings_added_to_producer': False})
write('binding.json', {'base_control_commit': subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip(),
    'producer_dirty': True, 'classification': 'development_not_held_out_not_release_acceptance',
    'tests': 948, 'same_inputs_and_exact_baselines': True, 'previous_inventory_sha256': sha(old / 'inventory.json'),
    'old_archive_inventory_verified': True, 'old_predictions_overwritten': False,
    'new_human_approvals': 0, 'responsibility_approvals_resigned': False,
    'required_tests': [], 'allowed_files': [], 'runtime_verified': False, 'release_ready': False})
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
write('inventory.json', {'format': 'development-evidence-inventory/v1', 'files': members})
print(json.dumps({'path': str(output), 'members': len(members), 'inventory_sha256': sha(output / 'inventory.json')}))
