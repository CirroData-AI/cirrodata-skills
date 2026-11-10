"""Archive both dirty development attempts without upgrading their status."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = ROOT / 'evaluation/evidence/0.18.0/typed-user-helper-development-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


assert not OUT.exists()
results = []
for name in ('replay', 'replay-v2'):
    folder = BASE / name
    inventory = load(folder / 'inventory.json')
    for row in inventory['files']:
        path = folder / row['path']
        assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
    summary = load(folder / 'summary.json')
    assert len(summary['cases']) == 20 and summary['status'] == 'dirty_control_development_not_formal_acceptance'
    assert not summary['labels_consumed'] and not summary['quality_metrics_calculated']
    assert summary['human_approvals_added'] == 0
    for row in summary['cases']:
        report = load(folder / 'reports' / (row['case_id'] + '.report.json'))
        budget = report['budget']
        assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
        assert budget['inspected_bytes'] <= 262144 and budget['total_search_probes'] <= 12
        assert budget['deferred_written_dependencies']['metadata_tree_lookups'] + budget['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    if name == 'replay-v2':
        assert summary['product_source_sha256'] == {path: sha(ROOT / path) for path in summary['product_source_sha256']}
    results.append({'iteration': name, 'inventory_sha256': sha(folder / 'inventory.json'),
        'same_path_order_cases': sum(row['path_order_same'] for row in summary['cases']),
        'same_initial_cost_cases': sum(row['source_bytes'] == row['prior_source_bytes'] for row in summary['cases']),
        'cases_with_typed_user_questions': sum(bool(row['typed_user_questions']) for row in summary['cases'])})
test_log = Path('/private/tmp/v018-typed-helper-full-tests-v2.log').read_text()
assert re.search(r'^Ran 1031 tests in [0-9.]+s$', test_log, re.M) and re.search(r'^OK$', test_log, re.M)
action = load(BASE / 'replay-v2/generated-typed-action/summary.json')
assert action['interpretation'] == 'inconclusive' and action['repeat_source_bytes'] == 0
assert action['source_bytes'] == action['repeat_cache_bytes'] and action['initial_prediction_preserved']
OUT.mkdir()
for name in ('replay', 'replay-v2'):
    shutil.copytree(BASE / name, OUT / name)
logs = OUT / 'verification'; logs.mkdir()
for path in BASE.iterdir():
    if path.is_file():
        shutil.copyfile(path, logs / path.name)
for name in ('v018-typed-helper-targeted.log', 'v018-typed-helper-targeted-v2.log',
             'v018-typed-helper-full-tests.log', 'v018-typed-helper-full-tests-v2.log',
             'v018-typed-helper-static.log', 'v018-typed-helper-static-v2.log'):
    shutil.copyfile(Path('/private/tmp') / name, logs / name)
for name in ('test_typed_user_navigation.py', 'test_complex_helper_evidence.py', 'test_test_helper_clues.py'):
    folder = OUT / 'current-tests'; folder.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / 'tests' / name, folder / name)
write(OUT / 'binding.json', {'classification': 'dirty_control_development_not_formal_acceptance',
    'control_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
    'iterations': results, 'final_tests': 1031, 'old_predictions_preserved': True,
    'initial_path_and_cost_comparison_is_not_quality_approval': True,
    'source_approvals_changed': False, 'human_approvals_added': 0, 'quality_metrics_calculated': False,
    'manifest_authorization_added': False, 'candidate_generated_or_applied': False,
    'doris_modified_or_run': False, 'release_ready': False,
    'retained_first_probe_issue': 'high_fanout_reverse_users_consumed_bounded_followup_slots',
    'second_probe_fix': 'high_fanout_metadata_retained_without_alphabetical_followup_selection'})
members = [{'path': str(p.relative_to(OUT)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(OUT.rglob('*')) if p.is_file()]
write(OUT / 'inventory.json', {'format': 'typed-user-helper-development/v1', 'files': members})
print(len(members), sha(OUT / 'inventory.json'), flush=True)
