from pathlib import Path
import hashlib
import json
import subprocess

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = 'd9ff91e118989cd2162a673281ea4b7f37436981'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):
    return subprocess.check_output(['git', '-C', str(CONTROL), *args], text=True).strip()
assert git('rev-parse', 'HEAD') == EXPECTED and not git('status', '--porcelain=v1')
checks = []
missing = []
primary = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
for inventory in sorted((CONTROL / 'evaluation/evidence/0.16.0').glob('*/SHA256SUMS')):
    count = 0
    for line in inventory.read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert path.resolve().is_relative_to(inventory.parent.resolve()) and not path.is_symlink()
        if not path.is_file():
            source = primary / path.relative_to(CONTROL)
            assert source.is_file() and sha(source) == digest, source
            missing.append(path.relative_to(CONTROL).as_posix())
        else:
            assert sha(path) == digest, path
        count += 1
    checks.append({'directory': inventory.parent.name, 'declared_files_checked': count})
pair = json.loads((CONTROL / 'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4/manifest.json').read_text())
assert len(pair['cases']) == 2
historical = []
for case in pair['cases']:
    assert case['status'] == 'issue_verified' and case['exact_test_set'] and case['same_command_and_test_hashes']
    assert len(case['verification_checks']) == 17 and all(check['status'] == 'pass' for check in case['verification_checks'])
    historical.append({key: case[key] for key in ('role', 'run_id', 'baseline_commit', 'modified_paths',
                        'required_tests_passed', 'patch_sha256', 'before_exit_code', 'after_exit_code')})
p1 = json.loads((BASE / 'clean-consumer-proof.json').read_text())
assert p1['control_clean_before_after'] and p1['control_commit'] == EXPECTED
initial = json.loads((BASE / 'branch-recheck/manifest.json').read_text())
fresh = json.loads((BASE / 'branch-recheck-fresh41/manifest.json').read_text())
assert fresh['all_passed'] and len(fresh['cases']) == 3
assert all(case['same_result_except_new_run_and_input_binding'] for case in fresh['cases'])
passed_initial = [case for case in initial['cases'] if case['status'] == 'passed']
assert {case['branch'] for case in passed_initial} == {'branch-3.1', 'branch-4.0'}
cohort = json.loads((CONTROL / '.generated/evaluation/localization-current.json').read_text())
gate = json.loads((CONTROL / '.generated/evaluation/localization-non-regression.json').read_text())
assert gate['status'] == 'passed' and cohort['provenance']['control_plane_commits'] == [EXPECTED]
log = (BASE / 'clean-engineering-gates.log').read_text()
assert 'Ran 495 tests' in log and '\nOK\n' in log
retrieval_paths = ['cirrodata_skills/' + name + '.py' for name in (
    'localization_investigation', 'source_clues', 'semantic_retrieval', 'implementation_evidence',
    'sql_assertion_evidence', 'sql_problem_features', 'scope_test_assessment')]
unchanged = not git('diff', '--name-only', '50a7f03b95ca3c72a40c69f547b8756f62c46e2d', EXPECTED,
                    '--', *retrieval_paths, 'knowledge-map/investigation-semantics.yaml')
assert unchanged
report = {
    'authoritative': False, 'control_commit': EXPECTED, 'control_clean_before_after': True,
    'original_plan_sha256': sha(CONTROL / 'docs/v0.16.0-development-plan.md'),
    'plan_modified_or_items_deferred': False,
    'items': [
        {'id': 'P0.1', 'status': 'verified_bounded_mechanism',
         'detail': 'Read-only investigation works at exact 3.1/4.0/4.1 trees; missing mapping and insufficient evidence do not grant edits.'},
        {'id': 'P0.2', 'status': 'partial_evidence_gap',
         'implemented': 'Method-local semantic/symbol/call clues and explicit hash-bound read-only dependency context.',
         'open': 'Original four-way clue-impact comparison (exact diagnostic, SQL function, generic term, include expansion) lacks a unified reproducible evaluation record. Existing four controlled index cases do not cover include expansion.'},
        {'id': 'P0.3', 'status': 'runtime_verified_archive_repair_pending_commit',
         'detail': 'Exact approved FE/BE scope, required suites and authoring; old clean a636bf3 same-test closure retained. Not unknown-issue automatic test-selection accuracy.'},
        {'id': 'P1', 'status': 'verified_clean_commit_consumer',
         'detail': 'Two archived problem families, four append-only reviews, stale/reversal rejection, initial/first-result preservation; version remains unknown.'},
    ],
    'engineering_tests': 495, 'prior_SHA_inventories_verified': checks,
    'prior_archive_integrity': {'missing_in_clean_d9ff91e': missing,
        'available_members_hashes_match': True, 'all_missing_original_bytes_recoverable': True,
        'ignore_policy_fix_and_regression_tests_pending_commit': True,
        'no_old_archive_bytes_or_SHA_inventories_rewritten': True},
    'three_branch_replay_summary': {'passed_unchanged_original_bindings': 2,
        'initial_4_1_dirty_source_rejections': 3, 'fresh_clean_4_1_bindings_passed': 3,
        'all_five_read_only_results_preserved': True, 'original_dirty_repository_reset': False},
    'localization_modules_unchanged_since_clean_50a7f03': unchanged,
    'development_cohort_metrics': cohort['metrics'], 'development_cohort_non_regression': 'passed',
    'unknown_issue_semantic_accuracy': 'not_evaluated', 'historical_verified_cases': historical,
    'historical_runtime_control_commit': pair['control_commit'],
    'historical_runtime_not_reexecuted_or_rebound': True,
    'fresh_runtime_execution': False, 'independent_held_out': False,
    'all_original_plan_items_closed': False, 'ready_to_start_version_bump': False,
    'release_blocking_development_evidence_gap': 'P0.2 four-way clue-impact comparison; six omitted archive members must be committed and rechecked cleanly',
    'no_new_required_feature_scope_added': True,
}
(BASE / 'plan-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'items': report['items'], 'inventories_checked': len(checks),
                  'all_original_plan_items_closed': False}, indent=2))
