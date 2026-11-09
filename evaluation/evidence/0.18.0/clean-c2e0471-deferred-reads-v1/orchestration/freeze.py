"""Archive exact committed read-only validation without changing quality labels."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
commit = 'c2e0471aa54f5b23c101c18d97c6098989594e4b'
output = root / 'evaluation/evidence/0.18.0/clean-c2e0471-deferred-reads-v1'
prior = root / 'evaluation/evidence/0.18.0/clean-429e9c1-retrieval-v2'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

assert git('rev-parse', 'HEAD').decode().strip() == commit
assert not git('status', '--porcelain', '--untracked-files=all')
test_log = (base / 'full-tests.log').read_text()
assert re.search(r'^Ran 977 tests in [0-9.]+s$', test_log, re.M) and re.search(r'^OK$', test_log, re.M)
prediction = base / 'investigation'
summary = load(prediction / 'summary.json')
assert summary['control_commit'] == commit and summary['control_clean_before_and_after']
assert len(summary['cases']) == 20
actions = load(base / 'actions/summary.json')
assert actions['control_commit'] == commit and actions['control_clean_before_and_after']
assert len(actions['cases']) == 13 and all(not row['allowed_files'] and not row['required_tests'] for row in actions['cases'])
assert load(base / 'recovery/orchestration.json')['control_commit'] == commit
assert all(row['returncode'] == 0 for row in load(base / 'recovery/orchestration.json')['entries'])
assert load(base / 'recovery/controlled-drift.json')['observed'] == 'rejected'
prior_inventory = load(prior / 'inventory.json')
for row in prior_inventory['files']:
    assert sha(prior / row['path']) == row['sha256']
comparison = []
for row in summary['cases']:
    name = row['case_id'] + '.report.json'
    old, new = load(prior / 'investigation/reports' / name), load(prediction / 'reports' / name)
    assert [v['path'] for v in old['files']] == [v['path'] for v in new['files']]
    assert old['budget']['inspected_bytes'] == new['budget']['inspected_bytes']
    assert old['baseline_commit'] == new['baseline_commit'] == row['baseline_commit']
    budget = new['budget']
    assert budget['deferred_written_dependencies']['metadata_tree_lookups'] + budget['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    assert not new['allowed_files'] and not new['allowed_test_files'] and not new['required_tests']
    assert not new['automatic_mutation_authorized']
    comparison.append({'case_id': row['case_id'], 'input_sha256': row['input_sha256'],
        'prior_report_sha256': sha(prior / 'investigation/reports' / name), 'report_sha256': sha(prediction / 'reports' / name),
        'initial_ordered_paths_unchanged': True, 'initial_source_read_bytes_unchanged': True,
        'initial_quality_reclassified': False})
unchanged = [
    ('429e9c1', ['scripts', 'schemas', 'knowledge-map'], 'nine_case_and_crossbranch_producers'),
    ('a7e265c', ['cirrodata_skills/' + name + '.py' for name in ('investigation_arms', 'investigation_extensions',
        'investigation_quality', 'investigation_scoring', 'review_batches', 'review_consumption')], 'retained_arm_quality_consumers')]
reuse = []
for previous, paths, scope in unchanged:
    args = ['diff', '--exit-code', previous, commit, '--', *paths]
    assert not git(*args)
    reuse.append({'source_commit': previous, 'args': args, 'returncode': 0, 'scope': scope,
                  'current_execution': 'not_rerun_reused_unchanged_producers'})
output.mkdir(parents=True, exist_ok=False)
shutil.copytree(prediction, output / 'investigation')
shutil.copytree(base / 'actions', output / 'actions')
shutil.copytree(base / 'recovery', output / 'recovery')
orchestration = output / 'orchestration'
orchestration.mkdir()
for name in ('full-tests.log', 'static-gates.log', 'compileall.log', 'launch.py', 'launch-arguments.json',
             'investigation-launch-v1.log', 'investigation-launch-v2.log', 'actions.py', 'actions.log',
             'recovery-launch.py', 'recovery-launch.log', 'freeze.py'):
    shutil.copyfile(base / name, orchestration / name)
save(output / 'initial-comparison.json', {'cases': comparison, 'quality_metrics_calculated': False})
save(output / 'reuse-proof.json', {'checks': reuse, 'prior_inventory_sha256': sha(prior / 'inventory.json')})
implementation = output / 'implementation'
implementation.mkdir()
for relative in git('ls-files', 'cirrodata_skills').decode().splitlines():
    if not relative.endswith('.py'):
        continue
    path = root / relative
    raw = git('show', commit + ':' + relative)
    assert path.read_bytes() == raw
    shutil.copyfile(path, implementation / path.name)
tests = output / 'tests'
tests.mkdir()
for name in ('test_fragment_requests.py', 'test_deferred_source_navigation.py', 'test_deferred_operation_navigation.py'):
    shutil.copyfile(root / 'tests' / name, tests / name)
retained = output / 'retained-development'
retained.mkdir()
for name in ('v018-line-anchor-targeted-v1.log', 'v018-line-anchor-targeted-v2.log',
             'v018-line-anchor-targeted-v3.log', 'v018-line-anchor-targeted-v4.log',
             'v018-line-anchor-targeted-v5.log', 'v018-line-anchor-targeted-final.log',
             'v018-line-anchor-targeted-v7.log', 'v018-line-anchor-targeted-v8.log',
             'v018-line-anchor-full-tests-v1.log', 'v018-line-anchor-full-tests-final.log',
             'v018-deferred-operation-targeted-v1.log', 'v018-deferred-operation-targeted-v2.log',
             'v018-line-anchor-consume-20261109-v1.py', 'v018-line-anchor-consume-20261109-v1.log',
             'v018-line-anchor-consume-20261109-v3.py', 'v018-line-anchor-consume-20261109-v3.log',
             'v018-retrieval-20261109.py'):
    source = Path('/private/tmp') / name
    if source.exists():
        shutil.copyfile(source, retained / name)
for suffix in ('v1', 'v2', 'v3'):
    source = Path('/private/tmp/v018-line-anchor-20261109-' + suffix)
    if source.exists():
        target = retained / suffix
        target.mkdir()
        for path in source.glob('*.report.json'):
            shutil.copyfile(path, target / path.name)
        shutil.copyfile(source / 'summary.json', target / 'summary.json')
        if (source / 'generated-action-exercise').exists():
            shutil.copytree(source / 'generated-action-exercise', target / 'generated-action-exercise')
save(output / 'binding.json', {'control_commit': commit, 'control_clean_during_execution': True,
    'tests': 977, 'frozen_input_attempts': 20, 'initial_paths_and_read_cost_unchanged': True,
    'explicit_operator_selected_actions': 13, 'actions_classification': 'assisted_unreviewed_not_initial_recall',
    'active_interruption_recovery': True, 'real_source_recovery_scenarios': 2,
    'controlled_drift_rejected': True, 'new_required_tests': [], 'new_allowed_files': [],
    'new_human_approvals': 0, 'old_predictions_overwritten': False, 'existing_approvals_require_resigning': False,
    'retained_arm_source_labels': 12, 'retained_arm_scorable_cases': 5, 'new_arm_scorable_cases': 0,
    'aggregate_quality_metrics_calculated': False, 'coverage_delta_status': 'pending',
    'quality_status': 'blocked', 'release_ready': False, 'runtime_executed': False,
    'doris_source_modified': False, 'held_out_claim': False})
members = [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size, 'sha256': sha(path)}
           for path in sorted(output.rglob('*')) if path.is_file()]
save(output / 'inventory.json', {'format': 'commit-bound-investigation-reads/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
