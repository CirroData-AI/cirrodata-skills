"""Archive uncommitted inspected-user/helper development without quality approval."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = ROOT / 'evaluation/evidence/0.18.0/inspected-user-helper-development-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes())
def write(path, value):
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


old = ROOT / 'evaluation/evidence/0.18.0/typed-user-helper-development-v1'
for row in load(old / 'inventory.json')['files']:
    path = old / row['path']
    assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
inventory = load(BASE / 'replay/inventory.json')
for row in inventory['files']:
    path = BASE / 'replay' / row['path']
    assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
summary = load(BASE / 'replay/summary.json')
assert summary['status'] == 'dirty_control_development_not_formal_acceptance' and len(summary['cases']) == 20
assert summary['product_source_sha256'] == {path: sha(ROOT / path) for path in summary['product_source_sha256']}
assert not summary['labels_consumed'] and not summary['quality_metrics_calculated']
assert summary['human_approvals_added'] == 0
audit = []
for row in summary['cases']:
    cid = row['case_id']
    report = load(BASE / 'replay/reports' / (cid + '.report.json'))
    budget = report['budget']
    assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
    assert budget['inspected_bytes'] <= 262144 and budget['total_search_probes'] <= 12
    assert budget['deferred_written_dependencies']['metadata_tree_lookups'] + budget['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    audit.append({'case_id': cid,
        'same_initial_path_order_as_77cf252': row['path_order_same'],
        'initial_source_bytes_77cf252': row['prior_source_bytes'], 'initial_source_bytes_current': row['source_bytes'],
        'reused_body_anchors': budget['deferred_written_dependencies']['already_inspected_targets'],
        'reused_body_anchors_truncated': budget['deferred_written_dependencies']['already_inspected_targets_truncated'],
        'declared_base_question_count': sum(any(role['role'] == 'declared_base' for role in
            q.get('written_dependency', {}).get('type_reference_evidence', {}).get('roles', []))
            for q in budget['hypothesis_schedule']['query_proposals']),
        'helper_positive_count_mismatches': [gap for gap in budget['deferred_written_dependencies']['gaps']
                                            if gap['status'] == 'helper_written_argument_count_mismatch'],
        'classification': 'navigation_accounting_not_quality_or_responsibility_approval'})
test_log = Path('/private/tmp/v018-inspected-users-full-tests.log').read_text()
assert re.search(r'^Ran 1038 tests in 286.314s$', test_log, re.M) and re.search(r'^OK$', test_log, re.M)
OUT.mkdir(exist_ok=False)
shutil.copytree(BASE / 'replay', OUT / 'replay')
logs = OUT / 'verification'; logs.mkdir()
for path in BASE.iterdir():
    if path.is_file(): shutil.copyfile(path, logs / path.name)
for name in ('v018-inspected-users-targeted.log', 'v018-inspected-users-full-tests.log', 'v018-inspected-users-static.log'):
    shutil.copyfile(Path('/private/tmp') / name, logs / name)
tests = OUT / 'current-tests'; tests.mkdir()
for name in ('test_inspected_dependency_reuse.py', 'test_complex_helper_evidence.py', 'test_typed_user_navigation.py', 'test_test_helper_clues.py'):
    shutil.copyfile(ROOT / 'tests' / name, tests / name)
write(OUT / 'audit.json', {'cases': audit, 'quality_metrics_calculated': False})
write(OUT / 'binding.json', {'classification': 'dirty_control_development_not_formal_acceptance',
    'control_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
    'tests': 1038, 'targeted_tests': 43, 'investigation_attempts': 20,
    'same_initial_path_order_cases': sum(row['path_order_same'] for row in summary['cases']),
    'same_initial_read_cost_cases': sum(row['source_bytes'] == row['prior_source_bytes'] for row in summary['cases']),
    'prior_development_inventory_sha256': sha(old / 'inventory.json'),
    'old_predictions_and_approvals_preserved': True, 'quality_metrics_calculated': False,
    'new_human_approvals': 0, 'candidate_generated_or_applied': False,
    'manifest_authorization_added': False, 'doris_modified_or_run': False, 'release_ready': False})
members = [{'path': str(p.relative_to(OUT)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(OUT.rglob('*')) if p.is_file()]
write(OUT / 'inventory.json', {'format': 'inspected-user-helper-development/v1', 'files': members})
print(len(members), sha(OUT / 'inventory.json'), flush=True)
