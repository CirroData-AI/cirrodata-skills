"""Preserve uncommitted separation results without upgrading them to acceptance."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
output = root / 'evaluation/evidence/0.18.0/navigation-ranking-development-v1'
previous = root / 'evaluation/evidence/0.18.0/clean-6157875-helper-index-v1'
legacy = root / 'evaluation/evidence/0.18.0/clean-8e6f454-factory-navigation-v1/investigation'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

head = git('rev-parse', 'HEAD').decode().strip()
assert head.startswith('31c2790') and git('status', '--porcelain', '--untracked-files=all')
test_log = Path('/private/tmp/v018-navigation-roles-full-tests-v2.log')
assert re.search(r'^Ran 997 tests in [0-9.]+s$', test_log.read_text(), re.M)
assert re.search(r'^OK$', test_log.read_text(), re.M)
for row in load(previous / 'inventory.json')['files']:
    path = previous / row['path']
    assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
retrieval = load(base / 'investigation/summary.json')
assert len(retrieval['cases']) == 20 and retrieval['control_clean_before_and_after'] is False
comparison = []
for row in retrieval['cases']:
    name = row['case_id'] + '.report.json'
    before_path, drift_path = legacy / 'reports' / name, previous / 'investigation/reports' / name
    after_path = base / 'investigation/reports' / name
    before, drift, after = load(before_path), load(drift_path), load(after_path)
    assert before['baseline_commit'] == drift['baseline_commit'] == after['baseline_commit'] == row['baseline_commit']
    assert [r['path'] for r in before['files']] == [r['path'] for r in after['files']]
    assert before['budget']['inspected_bytes'] == after['budget']['inspected_bytes'] <= 262144
    assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
    comparison.append({'case_id': row['case_id'], 'input_sha256': row['input_sha256'],
        'baseline_commit': row['baseline_commit'],
        'index_changed': row['baseline_commit'].startswith('7f5ba43'),
        'legacy_report_sha256': sha(before_path), 'preserved_drift_report_sha256': sha(drift_path),
        'new_development_report_sha256': sha(after_path),
        'initial_paths_and_source_cost_restored': True, 'quality_metrics_calculated': False})
selection = load(base / 'selection/summary.json')
assert len(selection['cases']) == 6
for row in selection['cases']:
    assert all(row[key] for key in ('core_selection_same_as_pre_enrichment', 'diagnostics_same_as_pre_enrichment',
                                   'companions_same_as_pre_enrichment', 'budget_same_as_pre_enrichment'))
helper = load(base / 'investigation/generated-helper-action/summary.json')
assert helper['interpretation'] == 'inconclusive' and helper['physical_second_stage_source_bytes'] == 131392
assert helper['repeat_source_bytes'] == 0 and helper['repeat_cache_bytes'] == 131392
assert helper['initial_prediction_preserved'] and not helper['permissions']
proof = load(base / 'projection-proof.json')
assert proof['legacy_symbol_sha256'] == proof['new_eligible_symbol_sha256']
assert all(proof['files_tests_relations_byte_identical'].values())
assert proof['navigation_only_rows'] == 8878
assert not git('diff', '--exit-code', '--', 'VERSION', 'knowledge-map', 'schemas', 'Makefile',
               'evaluation/global-investigation-v1/thresholds-v1.json', 'evaluation/global-investigation-labels-v4')
output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base / 'investigation', output / 'investigation')
shutil.copytree(base / 'selection', output / 'selection')
save(output / 'comparison.json', {'cases': comparison, 'new_index_attempts': 11,
    'unchanged_index_controls': 9, 'auth_controls_claim_new_capability': False,
    'quality_metrics_calculated': False})
orchestration = output / 'orchestration'; orchestration.mkdir()
for path in base.iterdir():
    if path.is_file():
        shutil.copyfile(path, orchestration / path.name)
logs = ['v018-navigation-roles-targeted-v1.log', 'v018-navigation-roles-targeted-v2.log',
        'v018-navigation-roles-targeted-v3.log', 'v018-navigation-roles-targeted-v4.log',
        'v018-navigation-roles-full-tests-v1.log', 'v018-navigation-roles-full-tests-v2.log',
        'v018-navigation-roles-gates-v1.log', 'v018-navigation-roles-gates-v2.log',
        'v018-navigation-roles-compile-v2.log', 'v018-navigation-roles-skill-validation.log',
        'v018-navigation-roles-index31-v1.log', 'v018-navigation-roles-index40-v1.log',
        'v018-navigation-roles-index41-v1.log']
for name in logs:
    shutil.copyfile(Path('/private/tmp') / name, orchestration / name)
index_out = output / 'index-audit'; index_out.mkdir()
for branch in ('31', '40', '41'):
    index = Path('/private/tmp/v018-navigation-roles-index' + branch + '-v1')
    summary = load(index / 'summary.json')
    assert summary['repository_binding']['producer_version'] == '2026-11-09-v2.28-navigation-only-declarations'
    for name, expected in summary['repository_binding']['index_files_sha256'].items():
        assert sha(index / name) == expected
    shutil.copyfile(index / 'summary.json', index_out / ('branch-' + branch + '-summary.json'))
implementation = output / 'implementation'
names = ['cirrodata_skills/symbol_roles.py', 'cirrodata_skills/business_navigation.py',
    'cirrodata_skills/helper_declarations.py', 'scripts/build_repo_index.py', 'scripts/context_pack.py',
    'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md', 'skills/doris-context-pack/SKILL.md',
    'tests/test_symbol_roles.py']
for name in names:
    target = implementation / name; target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, target)
with (orchestration / 'tracked-diff.patch').open('xb') as handle:
    handle.write(git('diff', '--', *names))
save(output / 'binding.json', {'classification': 'uncommitted_development_not_clean_acceptance',
    'base_control_commit': head, 'control_clean': False, 'tests': 997,
    'source_snapshots': [{'path': name, 'sha256': sha(root / name)} for name in names],
    'prior_inventory_sha256': sha(previous / 'inventory.json'),
    'initial_paths_and_source_costs_restored': 20,
    'new_index_investigation_attempts': 11, 'unchanged_index_controls': 9,
    'fresh_producer_selection_comparisons_restored': 6,
    'helper_action': 'explicit_assisted_inconclusive_source_and_cache_cost_charged',
    'v227_fresh_ranking': 'actionable_rebuild_required_old_bytes_preserved',
    'legacy_ranking_projection_restored_not_new_quality': True,
    'thresholds_changed': False, 'old_approved_facts_require_resigning': False,
    'new_human_approvals': 0, 'new_coverage_status': 'pending',
    'new_arm_scored_cases': None, 'quality_metrics_calculated': False, 'quality_status': 'blocked',
    'old_predictions_overwritten': False, 'required_tests': [], 'allowed_files': [],
    'candidate_generated_or_applied': False, 'runtime_executed': False,
    'doris_source_modified': False, 'held_out_claim': False, 'release_ready': False})
members = [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size, 'sha256': sha(path)}
           for path in sorted(output.rglob('*')) if path.is_file()]
save(output / 'inventory.json', {'format': 'navigation-ranking-development/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
