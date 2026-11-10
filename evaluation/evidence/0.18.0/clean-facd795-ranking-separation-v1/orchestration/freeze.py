"""Freeze fresh clean-control engineering checks, not independent quality approval."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
output = root / 'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1'
development = root / 'evaluation/evidence/0.18.0/navigation-ranking-development-v1'
drift = root / 'evaluation/evidence/0.18.0/clean-6157875-helper-index-v1'
legacy = root / 'evaluation/evidence/0.18.0/clean-8e6f454-factory-navigation-v1'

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
assert re.search(r'^Ran 997 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
for packet in (development, drift, legacy):
    for row in load(packet / 'inventory.json')['files']:
        path = packet / row['path']
        assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
retrieval = load(base / 'investigation/summary.json')
assert retrieval['control_commit'] == commit and retrieval['control_clean_before_and_after']
assert len(retrieval['cases']) == 20 and not retrieval['labels_consumed_by_predictor']
old_rows = {r['case_id']: r for r in load(legacy / 'investigation/summary.json')['cases']}
comparison = []
for row in retrieval['cases']:
    name = row['case_id'] + '.report.json'
    before_path = legacy / 'investigation/reports' / name
    drift_path = drift / 'investigation/reports' / name
    after_path = base / 'investigation/reports' / name
    before, after = load(before_path), load(after_path)
    assert row['input_sha256'] == old_rows[row['case_id']]['input_sha256']
    assert before['baseline_commit'] == after['baseline_commit'] == row['baseline_commit']
    assert [r['path'] for r in before['files']] == [r['path'] for r in after['files']]
    assert before['budget']['inspected_bytes'] == after['budget']['inspected_bytes'] <= 262144
    assert after['budget']['total_search_probes'] <= 12
    assert after['budget']['deferred_written_dependencies']['metadata_tree_lookups'] + after['budget']['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
    comparison.append({'case_id': row['case_id'], 'input_sha256': row['input_sha256'],
        'baseline_commit': row['baseline_commit'], 'fresh_index_used': row['baseline_commit'].startswith('7f5ba43'),
        'legacy_report_sha256': sha(before_path), 'preserved_drift_report_sha256': sha(drift_path),
        'new_report_sha256': sha(after_path), 'initial_paths_and_source_cost_restored': True,
        'independent_quality_review': 'not_inferred'})
assert sum(r['fresh_index_used'] for r in comparison) == 11
helper_binding = load(base / 'helper-action-binding.json')
helper = load(base / 'investigation/generated-helper-action/summary.json')
assert helper_binding['control_commit'] == commit and helper_binding['control_clean_before_and_after']
assert helper_binding['returncode'] == 0 and helper['interpretation'] == 'inconclusive'
assert helper['physical_second_stage_source_bytes'] == 131392
assert helper['repeat_source_bytes'] == 0 and helper['repeat_cache_bytes'] == 131392
assert helper['initial_prediction_preserved'] and not helper['permissions']
nonreg = load(base / 'non-regression/evidence/summary.json')
assert nonreg['control_commit'] == commit and nonreg['status'] == 'passed' and nonreg['rows'] == 6
assert nonreg['nine_case_repository_replay'] == 'passed'
assert load(base / 'non-regression/evidence/nine-case-comparison.json')['status'] == 'passed'
assert load(base / 'non-regression/evidence/nine-case-evaluation.json')['metrics']['blocker_accuracy'] == 0.888889
for branch in ('3.1', '4.0', '4.1'):
    binding = load(base / ('index-branch-' + branch) / 'summary.json')['repository_binding']
    assert binding['producer_version'] == '2026-11-09-v2.28-navigation-only-declarations'
    for name, digest in binding['index_files_sha256'].items():
        assert sha(base / ('index-branch-' + branch) / name) == digest
    for family in ('fe', 'be'):
        row = load(base / 'non-regression/evidence' / ('branch-' + branch + '-' + family + '.json'))
        assert all(row[k] for k in ('core_selection_same', 'diagnostics_same', 'companions_same', 'budget_same'))
rebuild = load(base / 'legacy-rebuild-check.json')
assert rebuild['control_commit'] == commit and rebuild['control_clean_before_and_after']
assert len(rebuild['rejected']) == 2 and rebuild['old_index_verifiable_and_unchanged']
projection = load(base / 'projection-proof.json')
assert projection['control_commit'] == commit and projection['control_clean_before_and_after']
assert len(projection['fresh_index_rebuilds']) == 3 and projection['navigation_declarations_retained'] == 8878
package = load(base / 'offline-package-smoke.json')
assert package['control_commit'] == commit and package['control_clean_before_and_after']
assert package['status'] == 'passed' and len(package['commands']) == 6

proofs = []
for scope, names in [
    ('recovery_unchanged_reused_not_rerun', ['cirrodata_skills/' + n + '.py' for n in
        ('index_binding', 'investigation_session', 'investigation_cycle', 'investigation_proposals', 'investigation_guidance')]),
    ('quality_consumers_and_approvals_unchanged_not_new_arm_scoring', ['evaluation/' + n + '.py' for n in
        ('investigation_arms', 'investigation_extensions', 'investigation_quality', 'investigation_scoring', 'review_batches', 'review_consumption')]
        + ['evaluation/global-investigation-labels-v4']),
    ('thresholds_and_authority_unchanged', ['evaluation/global-investigation-v1/thresholds-v1.json', 'schemas', 'knowledge-map', 'Makefile', 'VERSION']),
]:
    assert all((root / name).exists() for name in names)
    args = ['diff', '--exit-code', '31c2790', commit, '--', *names]
    assert not git(*args)
    proofs.append({'scope': scope, 'args': args, 'returncode': 0})

output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base / 'investigation', output / 'investigation')
nonreg_out = output / 'non-regression'; nonreg_out.mkdir()
shutil.copytree(base / 'non-regression/evidence', nonreg_out / 'evidence')
for name in ('replay.py', 'adaptation.json'):
    shutil.copyfile(base / 'non-regression' / name, nonreg_out / name)
for name in ('inputs', 'predictions', 'runs'):
    shutil.copytree(base / 'non-regression/nine-case-workspace' / name, nonreg_out / 'nine-case-workspace' / name)
index_out = output / 'index-audit'; index_out.mkdir()
for branch in ('3.1', '4.0', '4.1'):
    shutil.copyfile(base / ('index-branch-' + branch) / 'summary.json', index_out / ('branch-' + branch + '-summary.json'))
shutil.copytree(base / 'package', output / 'package-local-verification-not-release')
implementation = output / 'implementation'
names = ['cirrodata_skills/symbol_roles.py', 'cirrodata_skills/business_navigation.py', 'cirrodata_skills/helper_declarations.py',
    'scripts/build_repo_index.py', 'scripts/context_pack.py', 'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md',
    'skills/doris-context-pack/SKILL.md', 'tests/test_symbol_roles.py']
for name in names:
    assert (root / name).read_bytes() == git('show', commit + ':' + name)
    target = implementation / name; target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, target)
orchestration = output / 'orchestration'; orchestration.mkdir()
for path in base.iterdir():
    if path.is_file():
        shutil.copyfile(path, orchestration / path.name)
for name in ('v018-navigation-roles-precommit-review.log', 'v018-navigation-roles-precommit-gates.log'):
    shutil.copyfile(Path('/private/tmp') / name, orchestration / name)
save(output / 'comparison.json', {'cases': comparison, 'initial_paths_and_source_costs_restored': 20,
    'fresh_index_investigations': 11, 'unchanged_index_controls': 9,
    'auth_controls_claim_new_traversal_capability': False, 'quality_metrics_calculated': False})
save(output / 'reuse-proof.json', {'checks': proofs, 'prior_drift_inventory_sha256': sha(drift / 'inventory.json'),
    'unmodified_development_inventory_sha256': sha(development / 'inventory.json'),
    'legacy_recovery_inventory_sha256': sha(legacy / 'inventory.json'),
    'prior_recoveries_reused': 2, 'prior_controlled_input_drift_rejection_reused': True,
    'new_helper_action_executed': True, 'new_legacy_index_rejection_executed': True})
save(output / 'quality-scope.json', {'status': 'blocked_independent_quality_not_calculated',
    'thresholds_sha256': sha(root / 'evaluation/global-investigation-v1/thresholds-v1.json'),
    'thresholds_changed': False, 'retained_arm_only': {'source_labels': 12, 'scorable_cases': 5},
    'new_arm_scored_cases': None, 'new_arm_eligible_cases': None, 'new_human_approvals': 0,
    'new_coverage_status': 'pending', 'old_approved_facts_require_resigning': False,
    'top5_recall': None, 'unrelated_context_fraction': None, 'quality_metrics_calculated': False,
    'remaining': ['business_authorization_traversal', 'helper_assertion_and_golden_contract', 'independent_domain_quality']})
save(output / 'binding.json', {'control_commit': commit, 'control_clean_during_execution': True,
    'classification': 'clean_commit_bound_engineering_non_regression_not_quality_acceptance',
    'tests': 997, 'fresh_branch_indexes': 3, 'investigations': 20, 'fresh_index_investigations': 11,
    'unchanged_index_controls': 9, 'helper_actions': 1, 'helper_interpretation': 'inconclusive',
    'nine_case_comparator': 'passed', 'historical_cloud_blocker_accuracy': '8/9',
    'six_selection_comparisons': 'passed_core_diagnostics_companions_cost',
    'new_v227_rebuild_rejections': 2, 'old_index_bytes_preserved': True,
    'newly_executed_recoveries': 0, 'old_recovery_evidence_reused': True,
    'local_offline_installation_and_archive_verification': 'passed',
    'default_isolated_build_attempt': 'environment_blocked_pypi_dns_retained',
    'requirements_or_build_configuration_changed': False,
    'quality_metrics_calculated': False, 'quality_status': 'blocked', 'release_ready': False,
    'new_human_approvals': 0, 'old_approved_facts_require_resigning': False,
    'new_coverage_status': 'pending', 'old_predictions_overwritten': False,
    'manifest_authorization_path_added': False, 'candidate_generated_or_applied': False,
    'investigation_allowed_files': [], 'investigation_required_tests': [],
    'runtime_doris_executed': False, 'doris_source_modified_or_committed': False,
    'new_held_out_claim': False})
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
save(output / 'inventory.json', {'format': 'clean-ranking-separation-engineering/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
