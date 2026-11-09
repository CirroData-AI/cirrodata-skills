"""Export completed, exact-commit read-only engineering evidence, never a quality pass."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
control = base / 'control'
commit = 'a7e265c9bd36a83e58a42dad6f671dcb449deb46'
output = root / 'evaluation/evidence/0.18.0/clean-a7e265c-retrieval-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(relative):
    return json.loads((base / relative).read_bytes())


def clean(path):
    assert subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain', '--untracked-files=all'])


clean(control)
tests = (base / 'full-tests.log').read_text()
assert re.search(r'^Ran 959 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
replay = load('retrieval/summary.json')
assert replay['control_commit'] == commit and len(replay['cases']) == 20
assert replay['control_clean_before_and_after'] and not replay['labels_consumed_by_predictor']
recovery = load('recovery/evidence/summary.json')
assert recovery['control_commit'] == commit and len(recovery['cases']) == 2
assert all(r['identical_request_new_source_read_bytes'] == 0 and r['original_report_preserved']
           for r in recovery['cases'])
assert load('recovery/controlled-drift.json')['observed'] == 'rejected'
nonreg = load('non-regression-repaired/evidence/summary.json')
assert nonreg['status'] == 'passed' and nonreg['rows'] == 6
assert nonreg['control_commit'] == commit and nonreg['nine_case_repository_replay'] == 'passed'
quality = load('extension-review/quality.json')
assert quality['status'] == 'blocked' and quality['structured_labels_verified'] == 12
assert quality['scored_autonomous_cases'] == 5 and not quality['quality_metrics_calculated']
assert load('consumer-orchestration.json')['new_retrieval_reports_scored'] is False

output.mkdir(parents=True, exist_ok=False)
for source, target in [('retrieval', 'investigation'), ('recovery/evidence', 'recovery'),
                       ('non-regression-repaired/evidence', 'non-regression'),
                       ('consumer-review', 'retained-arm-consumption/original'),
                       ('extension-review', 'retained-arm-consumption/extensions')]:
    shutil.copytree(base / source, output / target)
for name in ('inputs', 'predictions', 'runs'):
    shutil.copytree(base / 'non-regression/nine-case-workspace' / name,
                    output / 'non-regression/nine-case-materials' / name)
shutil.copyfile(base / 'non-regression/nine-case-workspace/repo-index/summary.json',
                output / 'non-regression/nine-case-index-summary.json')
for name in ('full-tests.log', 'static-gates.log', 'retrieval.log', 'launch.log',
             'orchestration.json', 'launch.py', 'consumer-orchestration.json', 'consume-launch.py',
             'consume-original.py', 'consume-extensions.py', 'consumer-review/acceptance.json',
             'extension-acceptance.json', 'recovery/controlled-drift.json'):
    target = output / 'orchestration' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base / name, target)
for name in ('non-regression/replay.py', 'non-regression/replay.py.log',
             'repair-nonreg-launch.py', 'repair-nonreg-launch.log',
             'non-regression-repaired/replay.py', 'non-regression-repaired/repair.json',
             'non-regression-repaired/launch.log'):
    target = output / 'retained-environment-failure' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base / name, target)
shutil.copyfile(Path(__file__), output / 'orchestration/freeze.py')
implementation = output / 'implementation'
implementation.mkdir()
names = ('business_navigation', 'java_entry_navigation', 'java_local_calls', 'localization_investigation',
         'source_clues', 'sql_assertion_evidence', 'sql_problem_features', 'callable_declarations',
         'native_companions', 'exception_test_clues', 'test_helper_clues')
for name in names:
    source = control / 'cirrodata_skills' / (name + '.py')
    shutil.copyfile(source, implementation / source.name)
binding = {'control_commit': commit, 'control_clean_before_and_after': True,
    'engineering_status': 'passed', 'tests': 959, 'frozen_input_attempts': 20,
    'real_source_recoveries': 2, 'same_blob_repeat_source_reads': 0, 'input_drift_rejected': True,
    'nine_case_repository_non_regression': 'passed', 'cross_branch_comparisons': 6,
    'cross_branch_selection_non_regression': 'passed',
    'retained_non_regression_environment_failure': 'lost temporary 4.0 Git metadata; rebuilt exact local commit and index',
    'investigation_context_quality_non_regression': 'not_approved',
    'existing_approved_source_labels_reused': 12, 'new_approved_labels': 0,
    'retained_arm_scorable_cases': 5, 'fresh_prediction_quality_scored': False,
    'coverage_delta_status': 'pending', 'old_predictions_overwritten': False,
    'allowed_files_from_investigation': [], 'required_tests_from_investigation': [],
    'runtime_executed': False, 'doris_source_modified': False, 'held_out_claim': False,
    'quality_status': 'blocked', 'release_ready': False,
    'implementation_sha256': {p.name: sha(p) for p in sorted(implementation.iterdir())}}
with (output / 'binding.json').open('x') as handle:
    handle.write(json.dumps(binding, indent=2) + '\n')
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
with (output / 'inventory.json').open('x') as handle:
    handle.write(json.dumps({'format': 'commit-bound-engineering-inventory/v1', 'files': members}, indent=2) + '\n')
print(json.dumps({'path': str(output), 'members': len(members), 'inventory_sha256': sha(output / 'inventory.json')}))
