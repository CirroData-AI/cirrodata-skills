"""Freeze corrected clean retrieval without relabelling the earlier failure."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
control = base / 'control'
commit = '429e9c1e9b690e1c3f6e1b567b3ad26611628b37'
old = root / 'evaluation/evidence/0.18.0/clean-a7e265c-retrieval-v1'
output = root / 'evaluation/evidence/0.18.0/clean-429e9c1-retrieval-v2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name):
    return json.loads((base / name).read_bytes())


assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == commit
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
assert sha(old / 'inventory.json') == '4482e8926c3c03fb82b68a63ba28d47b4c57066006e252ba9bcfa58af2f056ee'
for row in json.loads((old / 'inventory.json').read_bytes())['files']:
    path = old / row['path']
    assert sha(path) == row['sha256'] and path.stat().st_size == row['size_bytes']
tests = (base / 'full-tests.log').read_text()
assert re.search(r'^Ran 961 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
summary = load('retrieval/summary.json')
assert summary['control_commit'] == commit and len(summary['cases']) == 20
nonreg = load('non-regression/evidence/summary.json')
assert nonreg['control_commit'] == commit and nonreg['status'] == 'passed' and nonreg['rows'] == 6
assert nonreg['nine_case_repository_replay'] == 'reused_unchanged_producers_from_a7e265c'
assert load('non-regression/reuse-proof.json')['returncode'] == 0
recovery = load('recovery/evidence/summary.json')
assert recovery['control_commit'] == commit and len(recovery['cases']) == 2
assert all(r['identical_request_new_source_read_bytes'] == 0 for r in recovery['cases'])
assert load('recovery/controlled-drift.json')['observed'] == 'rejected'
output.mkdir(parents=True, exist_ok=False)
for name, target in [('retrieval', 'investigation'), ('recovery/evidence', 'recovery'),
                     ('non-regression/evidence', 'non-regression')]:
    shutil.copytree(base / name, output / target)
for name in ('full-tests.log', 'static-gates.log', 'retrieval.log', 'recovery-launch.py',
             'recovery-launch.log', 'recovery/orchestration.json', 'recovery/controlled-drift.json',
             'crossbranch-launch.py', 'crossbranch-launch.log', 'non-regression/reuse-proof.json',
             'non-regression/replay.py', 'non-regression/launch.log', 'source-gap-diagnostics.json', 'diagnose.py'):
    path = output / 'orchestration' / name
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base / name, path)
shutil.copyfile(Path(__file__), output / 'orchestration/freeze.py')
path = output / 'retained-development-failures'
path.mkdir()
shutil.copyfile(Path('/private/tmp/v018-duty-fair-targeted-final.log'), path / 'fair-sampling-fixture-first-failure.log')
shutil.copyfile(Path('/private/tmp/v018-duty-fair-targeted-final2.log'), path / 'fair-sampling-targeted-corrected.log')
comparison = []
for row in summary['cases']:
    cid = row['case_id']
    a = json.loads((old / 'investigation/reports' / (cid + '.report.json')).read_bytes())
    b = load('retrieval/reports/' + cid + '.report.json')
    assert a['baseline_commit'] == b['baseline_commit'] == row['baseline_commit']
    previous = next(v for v in json.loads((old / 'investigation/summary.json').read_bytes())['cases'] if v['case_id'] == cid)
    assert previous['input_sha256'] == row['input_sha256']
    comparison.append({'case_id': cid, 'same_frozen_input': True, 'same_baseline': True,
        'prior_report_sha256': previous['report_sha256'], 'corrected_report_sha256': row['report_sha256'],
        'added_paths': sorted({v['path'] for v in b['files']} - {v['path'] for v in a['files']}),
        'removed_paths': sorted({v['path'] for v in a['files']} - {v['path'] for v in b['files']}),
        'new_context_quality': 'unreviewed_not_auto_classified'})
with (output / 'correction-comparison.json').open('x') as handle:
    handle.write(json.dumps({'cases': comparison, 'quality_metrics_calculated': False}, indent=2) + '\n')
names = ('business_navigation', 'java_entry_navigation', 'java_local_calls', 'localization_investigation',
         'source_clues', 'sql_assertion_evidence', 'sql_problem_features', 'callable_declarations',
         'native_companions', 'exception_test_clues', 'test_helper_clues')
(output / 'implementation').mkdir()
for name in names:
    source = control / 'cirrodata_skills' / (name + '.py')
    assert sha(source) == sha(root / 'cirrodata_skills' / source.name)
    shutil.copyfile(source, output / 'implementation' / source.name)
binding = {'control_commit': commit, 'control_clean_before_and_after': True, 'tests': 961,
    'frozen_input_attempts': 20, 'engineering_status': 'passed', 'real_source_recoveries': 2,
    'controlled_input_drift_rejected': True, 'same_blob_repeat_source_reads': 0,
    'cross_branch_selector_comparisons': 6, 'cross_branch_selection_non_regression': 'passed',
    'nine_case_phase': 'reused_not_executed', 'nine_case_control_commit': 'a7e265c9bd36a83e58a42dad6f671dcb449deb46',
    'nine_case_producers_unchanged': True, 'prior_inventory_sha256': sha(old / 'inventory.json'),
    'initial_auth_starvation_preserved': True, 'source_gap_diagnostics': 'not_quality_acceptance',
    'old_approved_facts_reused_without_resigning': True, 'new_human_approvals': 0,
    'latest_retained_arm_source_labels': 12, 'latest_retained_arm_scorable_cases': 5,
    'corrected_report_context_quality': 'unreviewed', 'aggregate_quality_metrics_calculated': False,
    'coverage_delta_status': 'pending', 'quality_status': 'blocked', 'release_ready': False,
    'allowed_files_from_investigation': [], 'required_tests_from_investigation': [],
    'runtime_executed': False, 'doris_source_modified': False, 'held_out_claim': False}
with (output / 'binding.json').open('x') as handle:
    handle.write(json.dumps(binding, indent=2) + '\n')
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
with (output / 'inventory.json').open('x') as handle:
    handle.write(json.dumps({'format': 'commit-bound-correction-inventory/v1', 'files': members}, indent=2) + '\n')
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
print(json.dumps({'path': str(output), 'members': len(members), 'inventory_sha256': sha(output / 'inventory.json')}))
