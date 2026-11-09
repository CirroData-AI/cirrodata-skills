"""Keep development outputs/source changes distinct from committed acceptance."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path('/private/tmp/v018-factory-20261109-v5')
output = root / 'evaluation/evidence/0.18.0/factory-navigation-development-v1'
prior = root / 'evaluation/evidence/0.18.0/clean-c2e0471-deferred-reads-v1/investigation'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

assert git('rev-parse', 'HEAD').decode().strip() == 'c96226c12e5d5cfb0a3170ce92a03f496bf391c9'
tests = Path('/private/tmp/v018-factory-full-tests-v2.log').read_text()
assert re.search(r'^Ran 984 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
exercise = load(base / 'generated-factory-action/summary.json')
assert exercise['interpretation'] == 'inconclusive' and exercise['repeat_source_bytes'] == 0
assert exercise['initial_target_read_status'] == 'inspected_lexically_member_not_bound'
assert not exercise['permissions'] and exercise['initial_prediction_preserved']
summary = load(base / 'summary.json')
assert len(summary['cases']) == 6 and not summary['labels_consumed_by_predictor']
old_summary = {r['case_id']: r for r in load(prior / 'summary.json')['cases']}
comparison = []
for row in summary['cases']:
    cid = row['case_id']
    old, new = load(prior / 'reports' / (cid + '.report.json')), load(base / (cid + '.report.json'))
    assert old_summary[cid]['input_sha256'] == row['input_sha256']
    assert old['baseline_commit'] == new['baseline_commit'] == row['baseline_commit']
    assert not new['allowed_files'] and not new['allowed_test_files'] and not new['required_tests']
    assert new['budget']['inspected_bytes'] <= 262144
    assert new['budget']['deferred_written_dependencies']['metadata_tree_lookups'] + new['budget']['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    comparison.append({'case_id': cid, 'input_sha256': row['input_sha256'],
        'prior_report_sha256': sha(prior / 'reports' / (cid + '.report.json')), 'report_sha256': sha(base / (cid + '.report.json')),
        'added_paths': sorted({r['path'] for r in new['files']} - {r['path'] for r in old['files']}),
        'removed_paths': sorted({r['path'] for r in old['files']} - {r['path'] for r in new['files']}),
        'context_quality': 'unreviewed', 'same_frozen_input': True, 'quality_metrics_calculated': False})
output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base, output / 'latest-development')
save(output / 'comparison.json', {'cases': comparison, 'interpretation': 'path_difference_not_quality_success'})
implementation = output / 'implementation'
paths = ['cirrodata_skills/' + name + '.py' for name in ('business_navigation', 'deferred_source_navigation',
    'investigation_hypotheses', 'java_entry_navigation', 'java_local_calls', 'localization_investigation', 'java_factory_navigation')]
paths += ['tests/test_deferred_source_navigation.py', 'tests/test_java_factory_navigation.py']
for name in paths:
    target = implementation / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, target)
with (output / 'tracked-source-changes.patch').open('xb') as handle:
    handle.write(git('diff', '--binary', '--', 'cirrodata_skills', 'tests'))
orchestration = output / 'orchestration'
orchestration.mkdir()
names = ['v018-factory-full-tests-v1.log', 'v018-factory-full-tests-v2.log', 'v018-factory-static-v1.log',
    'v018-factory-compile.log', 'v018-factory-exercise.py', 'v018-factory-exercise.log',
    'v018-factory-final-exercise-launch.py', 'v018-factory-final-exercise-launch.log', 'v018-retrieval-20261109.py']
names += ['v018-factory-targeted-v' + str(number) + '.log' for number in range(1, 7)]
names += ['v018-factory-replay-v' + str(number) + '.log' for number in range(1, 6)]
for name in names:
    source = Path('/private/tmp') / name
    if source.exists():
        shutil.copyfile(source, orchestration / name)
shutil.copyfile(Path(__file__), orchestration / 'freeze.py')
zip_members = []
with zipfile.ZipFile(output / 'retained-iterations.zip', 'x', compression=zipfile.ZIP_DEFLATED) as archive:
    for number in range(1, 5):
        previous = Path('/private/tmp/v018-factory-20261109-v' + str(number))
        for path in sorted(previous.rglob('*')):
            if path.is_file():
                member = 'v' + str(number) + '/' + str(path.relative_to(previous))
                archive.write(path, member)
                zip_members.append({'path': member, 'size_bytes': path.stat().st_size, 'sha256': sha(path)})
save(output / 'retained-iterations-members.json', {'files': zip_members})
save(output / 'binding.json', {'status': 'development_not_commit_bound_acceptance',
    'base_control_commit': git('rev-parse', 'HEAD').decode().strip(), 'control_clean': False,
    'source_snapshots': [{'path': name, 'sha256': sha(root / name)} for name in paths],
    'tests': 984, 'same_input_attempts': 6, 'new_case_count': 0, 'generated_action_interpretation': 'inconclusive',
    'new_human_approvals': 0, 'existing_source_approvals_require_resigning': False,
    'context_quality': 'unreviewed', 'aggregate_quality_metrics_calculated': False, 'release_ready': False,
    'old_predictions_overwritten': False, 'runtime_executed': False, 'doris_source_modified': False,
    'allowed_files': [], 'required_tests': [], 'held_out_claim': False,
    'remaining_gaps': ['authorization_traversal_not_complete', 'dictionary_create_drop_chain_not_complete',
        'native_test_helper_and_golden_not_bound', 'independent_coverage_and_quality_pending']})
members = [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size, 'sha256': sha(path)}
           for path in sorted(output.rglob('*')) if path.is_file()]
save(output / 'inventory.json', {'format': 'development-factory-navigation/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
