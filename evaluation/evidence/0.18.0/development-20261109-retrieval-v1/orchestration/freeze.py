"""Archive dirty-control development outputs without changing prior evidence."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
probe = Path('/private/tmp/v018-retrieval-20261109-v8')
output = control / 'evaluation/evidence/0.18.0/development-20261109-retrieval-v1'
assert (probe / 'summary.json').is_file()
tests = Path('/private/tmp/v018-retrieval-20261109-full-tests-final4.log')
assert 'Ran 937 tests' in tests.read_text() and '\nOK\n' in tests.read_text()
output.mkdir(parents=True, exist_ok=False)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(relative, data):
    path = output / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def copy(source, relative):
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    assert not target.exists()
    shutil.copyfile(source, target)

for path in sorted(probe.glob('*.report.json')):
    copy(path, 'predictions/' + path.name)
copy(probe / 'summary.json', 'predictions/summary.json')
copy(Path('/private/tmp/v018-retrieval-20261109.py'), 'orchestration/probe.py')
copy(Path(__file__), 'orchestration/freeze.py')
copy(tests, 'validation/full-tests.log')
for name in ('static-gates', 'targeted-v4'):
    copy(Path('/private/tmp/v018-retrieval-20261109-' + name + '.log'), 'validation/' + name + '.log')

earlier = [
    ('v2', 'issue-51062-modulo-boundary', 'argument_priority_alone_does_not_discover_literal_declared_cpp_implementation'),
    ('v3', 'issue-51062-modulo-boundary', 'python_word_boundary_not_portable_to_macos_git_ere'),
    ('v4', 'issue-51062-modulo-boundary', 'named_callable_file_inherits_auxiliary_cast_demotion'),
    ('v6', 'historical-auth-67345-v1', 'receiver_followup_inspects_unrelated_overrides')]
failures = []
for version, case, reason in earlier:
    path = Path('/private/tmp/v018-retrieval-20261109-' + version) / (case + '.report.json')
    relative = 'retained-development-failures/' + version + '-' + path.name
    copy(path, relative)
    failures.append({'path': relative, 'sha256': sha(path), 'limitation': reason,
                     'report_produced_does_not_mean_quality_passed': True})
write('retained-development-failures/summary.json', {'cases': failures,
    'initial_operator_preparation_failure': 'v1 evidence path was outside caller-owned input root; rejected before prediction. Corrected by exact-byte copy, not bypass.'})

implementation = ['business_navigation.py', 'java_entry_navigation.py', 'localization_investigation.py',
                  'sql_assertion_evidence.py', 'sql_problem_features.py', 'callable_declarations.py']
for name in implementation:
    copy(control / 'cirrodata_skills' / name, 'implementation/' + name)

old_root = Path('/private/tmp/v018-clean-extensions.DGkhhJ')
arm = json.loads((old_root / 'extension-review/candidate.json').read_bytes())
comparisons = []
for path in sorted(probe.glob('*.report.json')):
    case = path.name.removesuffix('.report.json')
    old = old_root / 'investigation/evidence' / path.name
    if not old.exists():
        old = old_root / arm['cases'][case]['report']['path']
    before, after = [json.loads(p.read_bytes()) for p in (old, path)]
    assert before['baseline_commit'] == after['baseline_commit']
    before_paths = {r['path'] for r in before['files']}
    after_paths = {r['path'] for r in after['files']}
    comparisons.append({'case_id': case, 'old_prediction_sha256': sha(old), 'new_prediction_sha256': sha(path),
        'added_paths': sorted(after_paths - before_paths), 'removed_paths': sorted(before_paths - after_paths),
        'bound_static_sql_clues': [{'path': r['path'], 'tags': [q['tag'] for q in r['sql_assertion_evidence']
                                if q['golden']['status'] == 'bound_static']} for r in after['files'] if r['kind'] == 'test'],
        'quality_pass': False, 'new_context_judgments': 'unknown', 'automatic_mutation_authorized': False})
write('comparison.json', {'status': 'development_path_diff_not_formal_quality', 'cases': comparisons})
write('binding.json', {'base_control_commit': subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip(),
    'producer_dirty': True, 'classification': 'development_not_held_out_not_release_acceptance',
    'tests': 937, 'labels_consumed_by_prediction': False, 'new_human_approvals': 0,
    'old_predictions_overwritten': False, 'existing_responsibility_approvals_reused_not_resigned': True,
    'max_files': 11, 'max_source_bytes': 262144, 'max_blob_bytes': 65536, 'max_search_probes': 12,
    'top5_budget_increased': False, 'required_tests': [], 'allowed_files': [], 'release_ready': False})
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
write('inventory.json', {'format': 'development-evidence-inventory/v1', 'files': members})
print(json.dumps({'path': str(output), 'members': len(members), 'inventory_sha256': sha(output / 'inventory.json')}))
