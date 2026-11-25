from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

from cirrodata_skills import index_binding, release_binding, run_status
from scripts import apply_patch_plan, build_repo_index, compare_localization_reports, context_pack, validate_team_trial

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def initialize(repo):
    repo.mkdir(parents=True)
    git(repo, 'init', '-q')
    git(repo, 'config', 'user.name', 'Contract fixture')
    git(repo, 'config', 'user.email', 'fixture@example.invalid')


def commit(repo, message='fixture'):
    git(repo, 'add', '.')
    git(repo, 'commit', '-qm', message)
    return git(repo, 'rev-parse', 'HEAD')


class AmbiguityBudgetTest(unittest.TestCase):
    def fixture(self, repo, paths):
        for name in paths:
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('int compute_shift(int value) { return value; }\n')
        suite = 'regression-test/suites/query_p0/test_shift.groovy'
        (repo / suite).parent.mkdir(parents=True, exist_ok=True)
        (repo / suite).write_text('suite("shift") { assertEquals(1, 1) }\n')
        files = [repo / name for name in ('plan.json', 'context.json', 'spec.json', 'evidence.yaml')]
        plan, context, spec, evidence = files
        plan.write_text(json.dumps({'inputs': {'repo_dir': str(repo)},
            'task': {'query': 'compute_shift(1) wrong result'}, 'patch_permission': {'status': 'patch_allowed'}}))
        context.write_text(json.dumps({'context_files': [
            {'path': name, 'score': 300, 'source': 'repo-index', 'reason': 'Exact identifier overlap: compute_shift'}
            for name in paths]}))
        spec.write_text('{}')
        evidence.write_text('evidence:\n  reproduction:\n    status: imported_from_issue\n')
        return SimpleNamespace(patch_plan=str(plan), context_pack=str(context), spec_change=str(spec), evidence=str(evidence),
            candidate_patch=None, max_allowed_files=6, min_allowed_file_score=35, max_allowed_test_files=12,
            allow_test_only=False, force_allow_manifest=False, required_test=[suite], ambiguity_score_gap=10,
            select_localization_group='', regression_test_action='modify_existing', regression_test_path=[suite],
            regression_not_required_reason='', regression_waiver_reviewer='', regression_waiver_reviewed_at='',
            regression_golden_output='none')

    def test_file_cap_cannot_hide_cpp_or_java_competitors(self):
        for paths in (['be/src/functions/kernel_a.cpp', 'be/src/functions/kernel_b.cpp'],
                      ['fe/fe-core/src/main/java/KernelA.java', 'fe/fe-core/src/main/java/KernelB.java']):
            with self.subTest(paths=paths), tempfile.TemporaryDirectory() as temporary:
                args = self.fixture(Path(temporary), paths)
                for cap in (6, 1):
                    args.max_allowed_files = cap
                    report = apply_patch_plan.build_manifest(args)
                    self.assertEqual('ambiguous', report['localization']['decision'])
                    self.assertEqual('investigation_only', report['mode'])
                    self.assertEqual([], report['allowed_files'])
                args.select_localization_group = report['localization']['candidate_groups'][0]['group_id']
                selected = apply_patch_plan.build_manifest(args)
                self.assertEqual('human_selected', selected['localization']['decision'])
                self.assertEqual(1, len(selected['allowed_files']))

    def test_companion_group_budget_blocks_without_partial_authorization(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.fixture(Path(temporary), ['be/src/functions/kernel.cpp', 'be/src/functions/kernel.h'])
            self.assertEqual(2, len(apply_patch_plan.build_manifest(args)['allowed_files']))
            args.max_allowed_files = 1
            args.force_allow_manifest = True
            report = apply_patch_plan.build_manifest(args)
            self.assertEqual('investigation_only', report['mode'])
            self.assertEqual([], report['allowed_files'])
            self.assertTrue(any('scope_budget_exceeded' in value for value in report['blocked_reasons']))

    def test_context_truncation_is_visible_and_cannot_be_forced(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            paths = ['be/src/functions/kernel_a.cpp', 'be/src/functions/kernel_b.cpp']
            args = self.fixture(repo, paths)
            records = [{'path': name, 'tokens': ['compute_shift']} for name in paths]
            diagnostics = {}
            plan = {'task': {'query': 'compute_shift(1) wrong result'}}
            context_pack.select_candidate_files(repo, records, [], {'compute_shift'}, [], {}, plan, 1, 4096, diagnostics)
            self.assertEqual(1, diagnostics['omitted_source_candidates'])
            context = json.loads(Path(args.context_pack).read_text())
            context['context_files'] = context['context_files'][:1]
            context['context_budget'] = {'relevance_filter': {'omitted_source_candidates': 1}}
            Path(args.context_pack).write_text(json.dumps(context))
            args.force_allow_manifest = True
            report = apply_patch_plan.build_manifest(args)
            self.assertEqual('investigation_only', report['mode'])
            self.assertEqual([], report['allowed_files'])
            self.assertTrue(any('search_incomplete' in value for value in report['blocked_reasons']))

    def test_omitted_source_diagnostic_excludes_regression_support_with_legacy_index_roles(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            production = 'be/src/kernel.cpp'
            fixture = 'regression-test/java-udf-src/src/main/java/demo/Fixture.java'
            index_test = 'contrib/Auxiliary.java'
            paths = [production, fixture, index_test]
            for path in paths:
                (repo / path).parent.mkdir(parents=True, exist_ok=True)
                (repo / path).write_text('int compute_shift;')
            records = [{'path': p, 'tokens': ['compute_shift'], 'is_test': p == index_test} for p in paths]
            diagnostics = {}
            plan = {'task': {'query': 'compute_shift(1) wrong result'}}
            context_pack.select_candidate_files(repo, records, [], {'compute_shift'}, [], {}, plan,
                                                0, 4096, diagnostics)
            self.assertEqual(3, diagnostics['scored_files'])
            self.assertEqual(1, diagnostics['omitted_source_candidates'])

    def test_bound_legacy_context_cannot_claim_complete_localization(self):
        with tempfile.TemporaryDirectory() as temporary:
            args = self.fixture(Path(temporary), ['be/src/functions/kernel.cpp'])
            self.assertEqual('patch_manifest', apply_patch_plan.build_manifest(args)['mode'])
            payload = json.loads(Path(args.context_pack).read_text())
            payload['artifact_metadata'] = {'lineage_status': 'bound'}
            Path(args.context_pack).write_text(json.dumps(payload))
            args.force_allow_manifest = True
            report = apply_patch_plan.build_manifest(args)
            self.assertEqual('investigation_only', report['mode'])
            self.assertEqual([], report['allowed_files'])


class RepositoryIndexBindingTest(unittest.TestCase):
    def fixture(self, base):
        repo, workspace = base / 'repo', base / 'workspace'
        initialize(repo)
        path = repo / 'be/src/functions/kernel.cpp'
        path.parent.mkdir(parents=True)
        path.write_text('int compute_shift(int value) { return value; }\n')
        (repo / '.gitignore').write_text('ignored/\n')
        head = commit(repo)
        ignored = repo / 'ignored/unsafe.cpp'
        ignored.parent.mkdir()
        ignored.write_text('int ignored() { return 1; }')
        index = workspace / 'repo-index'
        summary = build_repo_index.build_index(repo, index, 512, False, ['java', 'cpp'], True)
        return repo, workspace, index, summary, head

    def test_index_binds_exact_tree_configuration_and_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo, workspace, index, summary, head = self.fixture(Path(temporary))
            binding = index_binding.validate_index(repo, index, head)
            self.assertEqual(head, binding['head_sha'])
            self.assertEqual(git(repo, 'rev-parse', 'HEAD^{tree}'), binding['tree_sha'])
            self.assertEqual(512, binding['extraction_config']['max_file_size_kb'])
            self.assertTrue(run_status.repo_index_matches(workspace, str(repo), head))
            self.assertNotIn('ignored/unsafe.cpp', (index / 'files.jsonl').read_text())
            (repo / 'be/src/functions/kernel.cpp').write_text('int compute_shift(int x) { return x + 1; }')
            changed = commit(repo, 'different baseline')
            self.assertNotEqual(head, changed)
            with self.assertRaisesRegex(index_binding.IndexBindingError, 'BASELINE_MISMATCH'):
                index_binding.validate_index(repo, index, changed)
            self.assertFalse(run_status.repo_index_matches(workspace, str(repo), changed))

    def test_legacy_tampered_and_symlinked_index_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo, workspace, index, summary, head = self.fixture(Path(temporary))
            source = index / 'symbols.jsonl'
            original = source.read_bytes()
            source.write_bytes(original + b'{}\n')
            with self.assertRaisesRegex(index_binding.IndexBindingError, 'CONTENT_MISMATCH'):
                index_binding.validate_index(repo, index, head)
            source.write_bytes(original)
            source.unlink()
            target = Path(temporary) / 'symbols-copy'
            target.write_bytes(original)
            source.symlink_to(target)
            with self.assertRaisesRegex(index_binding.IndexBindingError, 'CONTENT_MISMATCH'):
                index_binding.validate_index(repo, index, head)
            (index / 'summary.json').write_text(json.dumps({'repo_dir': str(repo)}))
            self.assertFalse(run_status.repo_index_matches(workspace, str(repo), head))

    def test_bound_context_consumes_binding_and_rejects_legacy(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            repo, workspace, index, summary, head = self.fixture(base)
            plan = base / 'plan.json'
            plan.write_text(json.dumps({'task': {'query': 'compute_shift(1) wrong result'}, 'validation_plan': {}}))
            args = SimpleNamespace(repo_dir=str(repo), patch_plan=str(plan), index_dir=str(index),
                changed_files=[], changed_files_file=None, base_ref=head, output_dir=str(base / 'context'),
                max_files=4, max_symbols_per_file=4, max_snippets_per_file=3, snippet_lines=36,
                max_file_bytes=4096, max_total_context_bytes=8192, max_production_expansion_files=4)
            report = context_pack.build_context_pack(args)
            self.assertEqual(head, report.summary['index_source_commit'])
            (index / 'summary.json').write_text(json.dumps({'repo_dir': str(repo)}))
            with self.assertRaisesRegex(index_binding.IndexBindingError, 'BINDING_MISSING'):
                context_pack.build_context_pack(args)


class ReleaseApprovalBindingTest(unittest.TestCase):
    def fixture(self, repo):
        initialize(repo)
        (repo / 'VERSION').write_text('1.2.3')
        (repo / 'product.py').write_text('behavior = 1\n')
        (repo / '.gitignore').write_text('scripts/ignored/\n')
        plan = repo / 'release/team-trial-plan.yaml'
        plan.parent.mkdir()
        payload = {'product_version': '1.2.3', 'scenarios': [{'id': 'fixture', 'status': 'passed'}], 'approvals': []}
        plan.write_text(yaml.safe_dump(payload))
        candidate = commit(repo)
        payload['candidate_binding'] = release_binding.candidate_binding(repo, plan)
        payload['approvals'] = [{'role': role, 'status': 'approved',
            'candidate_binding_sha256': release_binding.binding_digest(payload['candidate_binding'])}
            for role in ('pilot_operator', 'release_owner')]
        plan.write_text(yaml.safe_dump(payload))
        commit(repo, 'approval records')
        self.assertEqual([], release_binding.validate_binding(repo, plan))
        return plan, payload, candidate

    def test_product_changes_invalidate_old_approval_but_finalization_does_not(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary) / 'source'
            plan, payload, candidate = self.fixture(repo)
            (repo / 'README.md').write_text('released status only')
            evidence = repo / 'release/evidence/1.2.3/approval.json'
            evidence.parent.mkdir(parents=True)
            evidence.write_text('fixture approval record')
            commit(repo, 'allowed finalization')
            self.assertEqual([], release_binding.validate_binding(repo, plan))
            (repo / 'product.py').write_text('behavior = 2\n')
            commit(repo, 'behavior changed')
            self.assertTrue(any('content changed' in value for value in release_binding.validate_binding(repo, plan)))

    def test_scenario_changes_or_missing_binding_require_new_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary) / 'source'
            plan, payload, candidate = self.fixture(repo)
            payload['scenarios'][0]['status'] = 'failed'
            plan.write_text(yaml.safe_dump(payload))
            commit(repo, 'scenario drift')
            self.assertTrue(release_binding.validate_binding(repo, plan))
            del payload['candidate_binding']
            plan.write_text(yaml.safe_dump(payload))
            self.assertTrue(any('not candidate-bound' in error for error in release_binding.validate_binding(repo, plan)))

    def test_copying_old_role_approval_to_new_binding_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary) / 'source'
            plan, payload, candidate = self.fixture(repo)
            payload['approvals'][0]['candidate_binding_sha256'] = '0' * 64
            plan.write_text(yaml.safe_dump(payload))
            commit(repo, 'stale role receipt')
            self.assertTrue(any('not bound to this candidate' in value for value in release_binding.validate_binding(repo, plan)))

    def test_ignored_product_file_cannot_enter_a_candidate_bundle(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary) / 'source'
            plan, payload, candidate = self.fixture(repo)
            path = repo / 'scripts/ignored/extra.py'
            path.parent.mkdir(parents=True)
            path.write_text('unexpected_product_content = True')
            self.assertEqual('', git(repo, 'status', '--porcelain'))
            self.assertTrue(any('untracked/ignored' in value for value in release_binding.validate_binding(repo, plan)))

    def test_unknown_duplicate_roles_and_scenarios_fail_closed(self):
        from test_release_governance import ReleaseGovernanceTest
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / 'VERSION').write_text('1.2.3')
            (base / 'evidence').mkdir()
            original = ReleaseGovernanceTest().trial_plan(passed=True)
            for name in validate_team_trial.REQUIRED_SCENARIOS:
                (base / f'evidence/{name}.json').write_text('{}')
            plan = base / 'plan.yaml'
            plan.write_text(yaml.safe_dump(original))
            self.assertEqual([], validate_team_trial.validate(plan, base / 'VERSION', require_passed=True)[0])
            for kind in ('extra_role', 'duplicate_role', 'duplicate_scenario', 'extra_scenario',
                         'invalid_role', 'invalid_scenario'):
                value = copy.deepcopy(original)
                if kind == 'extra_role':
                    for role in value['approvals']:
                        role['reviewer'] = 'same-person'
                    value['approvals'].append({'role': 'unexpected', 'status': 'approved',
                        'reviewer': 'extra-person', 'reviewed_at': '2026-10-21T00:00:00Z'})
                elif kind == 'duplicate_role':
                    value['approvals'].append(value['approvals'][0])
                elif kind == 'duplicate_scenario':
                    value['scenarios'].append(value['scenarios'][0])
                elif kind == 'invalid_role':
                    value['approvals'].append({'role': 42})
                elif kind == 'invalid_scenario':
                    value['scenarios'].append({'id': 42})
                else:
                    value['scenarios'].append({**value['scenarios'][0], 'id': 'unexpected'})
                plan.write_text(yaml.safe_dump(value))
                errors = validate_team_trial.validate(plan, base / 'VERSION', require_passed=True)[0]
                self.assertTrue(errors, kind)
                if kind == 'extra_role':
                    self.assertTrue(any('different reviewers' in error for error in errors))


class StableReasonsAndComparisonTest(unittest.TestCase):
    def test_reasons_are_stable_across_hash_seeds(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'kernel.cpp'
            source.write_text('void alpha_beta(); void gamma_delta(); void epsilon_zeta();')
            code = '''import json,sys
from pathlib import Path
from scripts import context_pack as c
p={'task':{'query':'add_months nullable date function wrong result'}}
symbols=[{'name':'FunctionDateAdd date_add add_months nullable function vectorized datetime return null'}]
print(json.dumps([c.active_exact_identifier_matches(Path(sys.argv[1]),{'gamma_delta','alpha_beta','epsilon_zeta'},4096),
 c.semantic_symbol_bonus(symbols,c.tokenize(p['task']['query']),p)],sort_keys=True))'''
            results = [subprocess.check_output([sys.executable, '-c', code, str(source)], cwd=ROOT,
                       env={**os.environ, 'PYTHONHASHSEED': seed}, text=True) for seed in ('0', '1', '7')]
            self.assertEqual(1, len(set(results)))
            self.assertEqual(3, len(json.loads(results[0])[0]))
            self.assertIn('semantic symbol term', results[0])

    def test_test_and_immutability_regressions_are_gated_without_changing_baseline(self):
        from test_localization_non_regression import LocalizationNonRegressionTest
        fixture = LocalizationNonRegressionTest()
        baseline, current = fixture.report(True, []), fixture.report(True, [])
        for report in (baseline, current):
            report['metrics'].update(required_tests_exact_rate=1.0, pre_executor_immutability_rate=1.0)
            report['case_results'][0].update(required_tests_exact=True, worktree_unchanged_before_executor=True)
        self.assertEqual([], compare_localization_reports.compare(baseline, current))
        current['metrics'].update(required_tests_exact_rate=0, pre_executor_immutability_rate=0)
        current['case_results'][0].update(required_tests_exact=False, worktree_unchanged_before_executor=False)
        errors = compare_localization_reports.compare(baseline, current)
        self.assertTrue(any('required_tests_exact' in value for value in errors))
        self.assertTrue(any('immutability' in value or 'unchanged' in value for value in errors))


if __name__ == '__main__':
    unittest.main()
