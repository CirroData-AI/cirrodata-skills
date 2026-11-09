"""Freeze reviewed, clean-control navigation checks without promoting quality."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = '8e6f4549e37719a852805dd6321723126883c3d9'
output = root / 'evaluation/evidence/0.18.0/clean-8e6f454-factory-navigation-v1'
prior = root / 'evaluation/evidence/0.18.0/clean-c2e0471-deferred-reads-v1'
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
tests = (base / 'full-tests.log').read_text()
assert re.search(r'^Ran 985 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
retrieval = load(base / 'investigation/summary.json')
assert retrieval['control_commit'] == commit and retrieval['control_clean_before_and_after'] and len(retrieval['cases']) == 20
action = load(base / 'factory-action-binding.json')
assert action['control_clean_before_and_after'] and action['returncode'] == 0
factory = load(base / 'investigation/generated-factory-action/summary.json')
assert factory['interpretation'] == 'inconclusive' and factory['repeat_source_bytes'] == 0
assert factory['initial_prediction_preserved'] and not factory['permissions']
recoveries = load(base / 'recovery/evidence/summary.json')
assert recoveries['control_commit'] == commit and len(recoveries['cases']) == 2
assert all(row['identical_request_new_source_read_bytes'] == 0 for row in recoveries['cases'])
assert load(base / 'recovery/controlled-drift.json')['observed'] == 'rejected'
for row in load(prior / 'inventory.json')['files']:
    assert sha(prior / row['path']) == row['sha256']
comparison = []
old_rows = {row['case_id']: row for row in load(prior / 'investigation/summary.json')['cases']}
for row in retrieval['cases']:
    cid = row['case_id']; name = cid + '.report.json'
    before, after = load(prior / 'investigation/reports' / name), load(base / 'investigation/reports' / name)
    assert old_rows[cid]['input_sha256'] == row['input_sha256']
    assert before['baseline_commit'] == after['baseline_commit'] == row['baseline_commit']
    assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
    budget = after['budget']
    assert budget['inspected_bytes'] <= 262144
    assert budget['deferred_written_dependencies']['metadata_tree_lookups'] + budget['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    comparison.append({'case_id': cid, 'input_sha256': row['input_sha256'], 'same_exact_baseline': True,
        'before_report_sha256': sha(prior / 'investigation/reports' / name), 'after_report_sha256': row['report_sha256'],
        'added_paths': sorted({r['path'] for r in after['files']} - {r['path'] for r in before['files']}),
        'removed_paths': sorted({r['path'] for r in before['files']} - {r['path'] for r in after['files']}),
        'context_quality': 'unreviewed', 'initial_path_order_unchanged':
            [r['path'] for r in before['files']] == [r['path'] for r in after['files']]})
reuse = []
for previous, names, scope in [
    ('c2e0471', ['scripts', 'schemas', 'knowledge-map', 'Makefile'], 'nine_case_and_crossbranch_producers'),
    ('a7e265c', ['cirrodata_skills/' + name + '.py' for name in ('investigation_arms', 'investigation_extensions',
        'investigation_quality', 'investigation_scoring', 'review_batches', 'review_consumption')], 'retained_quality_consumers')]:
    command = ['diff', '--exit-code', previous, commit, '--', *names]
    assert not git(*command)
    reuse.append({'args': command, 'returncode': 0, 'scope': scope, 'execution': 'reused_not_rerun'})
output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base / 'investigation', output / 'investigation')
shutil.copytree(base / 'recovery', output / 'recovery')
orchestration = output / 'orchestration'; orchestration.mkdir()
for path in sorted(base.iterdir()):
    if path.is_file():
        shutil.copyfile(path, orchestration / path.name)
for name in ('v018-factory-precommit-review-tests.log', 'v018-factory-precommit-gates.log'):
    shutil.copyfile(Path('/private/tmp') / name, orchestration / name)
implementation = output / 'implementation'; implementation.mkdir()
for name in git('ls-files', 'cirrodata_skills').decode().splitlines():
    if name.endswith('.py'):
        path = root / name
        assert path.read_bytes() == git('show', commit + ':' + name)
        shutil.copyfile(path, implementation / path.name)
save(output / 'comparison.json', {'cases': comparison, 'quality_metrics_calculated': False,
    'meaning': 'same_input_path_comparison_not_quality_approval'})
save(output / 'reuse-proof.json', {'checks': reuse, 'prior_inventory_sha256': sha(prior / 'inventory.json')})
save(output / 'binding.json', {'control_commit': commit, 'control_clean_during_execution': True, 'tests': 985,
    'attempts': 20, 'generated_factory_actions': 1, 'action_classification': 'explicit_assisted_inconclusive',
    'real_source_recoveries': 2, 'active_interruption': True, 'controlled_drift_rejected': True,
    'prior_retained_arm_source_labels': 12, 'prior_retained_arm_scorable_cases': 5,
    'new_arm_scorable_cases': 0, 'new_human_approvals': 0, 'coverage_status': 'pending',
    'existing_facts_require_resigning': False, 'quality_metrics_calculated': False, 'quality_status': 'blocked',
    'runtime_executed': False, 'doris_source_modified': False, 'old_predictions_overwritten': False,
    'allowed_files': [], 'required_tests': [], 'held_out_claim': False, 'release_ready': False})
members = [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size, 'sha256': sha(path)}
           for path in sorted(output.rglob('*')) if path.is_file()]
save(output / 'inventory.json', {'format': 'commit-bound-factory-navigation/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
