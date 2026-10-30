from __future__ import annotations

import copy
import difflib
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills.localization_review import (
    prepare_review, approve_review, narrow_manifest, validate_consumed_review,
)
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.reviewed_assertions import check_reviewed_assertions
from scripts import patch_planner, context_pack, apply_patch_plan
from tests import test_localization_review as review_fixture

ROOT = Path(__file__).resolve().parents[1]
BASE = '5dbec55b399c2c4323f565bb2c6745cacb574416'


class ReviewBridgeTest(unittest.TestCase):
    def test_development_archive_is_complete_and_not_runtime_or_held_out_acceptance(self):
        archive = ROOT / 'evaluation/evidence/0.17.0/development-v4-v1'
        entries = {}
        for line in (archive / 'SHA256SUMS').read_text().splitlines():
            expected, relative = line.split('  ', 1)
            self.assertNotIn(relative, entries)
            self.assertNotIn('..', Path(relative).parts)
            self.assertFalse(Path(relative).is_absolute())
            entries[relative] = expected
            self.assertEqual(expected, hashlib.sha256((archive / relative).read_bytes()).hexdigest())
        self.assertEqual(set(entries), {p.relative_to(archive).as_posix() for p in archive.rglob('*') if p.is_file()} - {'SHA256SUMS'})
        report = json.loads((archive / 'comparison.json').read_text())
        self.assertEqual('development_tree_not_formal', report['status'])
        self.assertTrue(report['prior_evidence_unchanged'])
        for case in report['cases']:
            self.assertTrue(case['same_input'] and case['same_query'])
            self.assertEqual([], case['allowed_files'])
            self.assertEqual('semantic_review_required', case['mode'])
            self.assertEqual(1, len(case['pending']['candidate_files']))
            self.assertEqual(1, len(case['required_tests']))
        note = json.loads((archive / 'archive-note.json').read_text())
        self.assertFalse(note['formal_acceptance'] or note['human_approval_granted'] or note['runtime_executed'] or note['new_held_out_claim'])

    def fixture(self, temporary):
        f = review_fixture.LocalizationReviewTest()
        workspace, repo, run, investigation, selected, manifest = f.fixture(temporary, sql=True)
        (run / 'context.json').write_text(json.dumps({'localization_rules': {'semantic_review_required': True}}))
        manifest.update(mode='semantic_review_required', blocked_reasons=['semantic_review_required'],
                        semantic_review={'status': 'required', 'candidate_files': manifest['allowed_files'],
                                         'rule_ids': ['fixture_semantic_family'], 'execution_authorized': False},
                        allowed_files=[])
        (run / 'patch-apply/patch-edit-manifest.json').write_text(json.dumps(manifest))
        selected.write_text(json.dumps(f.planned_selection(selected)))
        return workspace, repo, run, investigation, selected, manifest

    def approve(self, temporary):
        workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
        proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
        self.assertEqual('approve_declared_candidates_only', proposal['payload']['authority'])
        self.assertEqual([], manifest['allowed_files'])
        # Synthetic fixture approvals are not approvals of real Doris tasks.
        receipt = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Synthetic fixture reviewer')
        result = narrow_manifest(ROOT, manifest, receipt, repo)
        self.assertEqual('patch_manifest', result['mode'])
        self.assertEqual(['src/Decimal.cpp'], result['allowed_files'])
        return workspace, repo, run, result, receipt

    def test_only_exact_mapped_pending_scope_can_be_approved(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, run, result, receipt = self.approve(directory)
            self.assertFalse(json.loads(receipt.read_text())['payload']['execution_authorized'])
            self.assertEqual(result['reviewed_assertions'], validate_consumed_review(ROOT, result))
            for change in ('assertion', 'scope', 'missing_receipt', 'clear_summary'):
                variant = copy.deepcopy(result)
                if change == 'assertion':
                    variant['reviewed_assertions'][0]['expected_rows'] = [['999']]
                elif change == 'scope':
                    variant['allowed_files'].append('src/Noise.cpp')
                elif change == 'missing_receipt':
                    variant['inputs'].pop('localization_review')
                else:
                    variant.pop('semantic_review')
                    variant.pop('reviewed_assertions')
                with self.subTest(change=change), self.assertRaises(QualificationError):
                    validate_consumed_review(ROOT, variant)

    def test_other_blockers_and_scope_drift_do_not_become_review_waivers(self):
        for change in ('evidence', 'ambiguity', 'budget', 'empty_plan'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                workspace, repo, run, investigation, selected, manifest = self.fixture(directory)
                if change == 'empty_plan':
                    value = json.loads(selected.read_text())
                    value['test_reviews'][0].pop('planned_assertions')
                    value['test_reviews'][0]['golden_tag'] = 'value'
                    selected.write_text(json.dumps(value))
                else:
                    manifest['blocked_reasons'].append(change)
                    (run / 'patch-apply/patch-edit-manifest.json').write_text(json.dumps(manifest))
                with self.assertRaises(QualificationError):
                    prepare_review(ROOT, workspace, 'test-run', investigation, selected)

    def test_approved_sql_and_golden_are_checked_without_worktree_edits(self):
        for change in ('correct', 'wrong_sql', 'wrong_rows', 'missing', 'duplicate', 'commented'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                workspace, repo, run, manifest, _ = self.approve(directory)
                plan = manifest['reviewed_assertions'][0]
                before = {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob('*') if p.is_file() and '.git' not in p.parts}
                sql = 'select decimal_shift(999)' if change == 'wrong_sql' else plan['sql']
                call = f'qt_{plan["tag"]} "{sql}"\n'
                if change == 'commented':
                    call = '// ' + call
                if change == 'duplicate':
                    call += call
                output = f'-- !{plan["tag"]} --\n' + ('999' if change == 'wrong_rows' else '0') + '\n\n'
                patch = ''
                for path, addition in ((plan['test_path'], call), (plan['path'], output)):
                    old = (repo / path).read_text()
                    new = old if change == 'missing' else old + addition
                    patch += f'diff --git a/{path} b/{path}\n' + ''.join(difflib.unified_diff(
                        old.splitlines(keepends=True), new.splitlines(keepends=True), fromfile='a/' + path, tofile='b/' + path))
                patch_path = run / 'synthetic.patch'
                patch_path.write_text(patch)
                if change == 'correct':
                    result = check_reviewed_assertions(ROOT, manifest, patch_path, repo)
                    self.assertEqual('passed', result['status'])
                    self.assertFalse(result['runtime_verified'])
                else:
                    with self.assertRaises(QualificationError):
                        check_reviewed_assertions(ROOT, manifest, patch_path, repo)
                self.assertEqual(before, {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob('*') if p.is_file() and '.git' not in p.parts})
                self.assertEqual(b'', subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']))

    def test_assertion_sql_bytes_do_not_normalize_crlf_to_match_approval(self):
        for line_ending in ('\n', '\r\n'):
            with self.subTest(line_ending=repr(line_ending)), tempfile.TemporaryDirectory() as directory:
                workspace, repo, run, investigation, selected, manifest = self.fixture(directory)
                value = json.loads(selected.read_text())
                value['test_reviews'][0]['planned_assertions'][0]['sql'] = 'select\n decimal_shift(0)'
                selected.write_text(json.dumps(value))
                proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
                receipt = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Synthetic byte fixture')
                manifest = narrow_manifest(ROOT, manifest, receipt, repo)
                plan = manifest['reviewed_assertions'][0]
                patch = ''
                for path, addition in ((plan['test_path'], f'qt_new_boundary """select{line_ending} decimal_shift(0)"""\n'),
                                       (plan['path'], '-- !new_boundary --\n0\n\n')):
                    old = (repo / path).read_bytes().decode()
                    patch += f'diff --git a/{path} b/{path}\n' + ''.join(difflib.unified_diff(
                        old.splitlines(keepends=True), (old + addition).splitlines(keepends=True),
                        fromfile='a/' + path, tofile='b/' + path))
                patch_path = run / 'synthetic-bytes.patch'
                patch_path.write_bytes(patch.encode())
                if line_ending == '\n':
                    self.assertEqual('passed', check_reviewed_assertions(ROOT, manifest, patch_path, repo)['status'])
                else:
                    with self.assertRaisesRegex(QualificationError, 'literal SQL/tag'):
                        check_reviewed_assertions(ROOT, manifest, patch_path, repo)

    def test_forward_golden_order_is_consumed_by_reviewed_candidate_gate(self):
        for layout in ('matching', 'prepended', 'missing_old', 'short_circuit'):
            with self.subTest(layout=layout), tempfile.TemporaryDirectory() as directory:
                _, repo, run, manifest, _ = self.approve(directory)
                plan = manifest['reviewed_assertions'][0]
                patch = ''
                for path in (plan['test_path'], plan['path']):
                    old = (repo / path).read_bytes().decode()
                    if path == plan['test_path']:
                        conditional = 'false &&\n' if layout == 'short_circuit' else ''
                        new = old + conditional + f'qt_{plan["tag"]} "{plan["sql"]}"\n'
                    else:
                        block = f'-- !{plan["tag"]} --\n0\n\n'
                        new = block + old if layout == 'prepended' else old + block
                        if layout == 'missing_old':
                            new = block
                    patch += f'diff --git a/{path} b/{path}\n' + ''.join(difflib.unified_diff(
                        old.splitlines(keepends=True), new.splitlines(keepends=True),
                        fromfile='a/' + path, tofile='b/' + path))
                patch_path = run / 'order.patch'
                patch_path.write_bytes(patch.encode())
                if layout == 'matching':
                    result = check_reviewed_assertions(ROOT, manifest, patch_path, repo)
                    self.assertEqual('static_forward_reachable', result['golden_order_checks'][0]['status'])
                    self.assertFalse(result['runtime_verified'])
                else:
                    error = 'conditional Groovy' if layout == 'short_circuit' else 'not reachable'
                    with self.assertRaisesRegex(QualificationError, error):
                        check_reviewed_assertions(ROOT, manifest, patch_path, repo)
                self.assertEqual(b'', subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']))

    def test_semantic_family_mapping_is_exact_and_tests_are_function_specific(self):
        for function in ('substring_index', 'concat'):
            query = f"FE constant folding differs from column execution SELECT {function}('aaa', 'aa', -1);"
            cause = patch_planner.knowledge_map_root_cause('wrong_result_bugfix', [], query, 'branch-4.1', BASE)
            self.assertEqual('fe_string_scalar_folding_consistency', cause.id)
            self.assertTrue(all(path.startswith('fe/') for path in cause.production_candidates))
            self.assertEqual(function == 'substring_index', bool(cause.test_candidates))
            contract = context_pack.localization_contract({'task': {'target_branch': 'branch-4.1'},
                'inputs': {'source_commit': BASE}, 'candidate_root_causes': [vars(cause)]})
            self.assertTrue(contract['semantic_review_required'])
            self.assertEqual(cause.test_candidates, [item['path'] for item in contract['test_candidates']])
            for branch, commit in (('branch-3.1', BASE), ('branch-4.0', BASE), ('branch-4.1', 'a' * 40)):
                other = patch_planner.knowledge_map_root_cause('wrong_result_bugfix', [], query, branch, commit)
                self.assertTrue(other is None or other.id != cause.id)

    def test_nested_relation_features_do_not_match_plain_limit_or_literals(self):
        yes = 'Nereids correlated query wrong result SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k=a.k LIMIT 0);'
        cause = patch_planner.knowledge_map_root_cause('wrong_result_bugfix', [], yes, 'branch-4.1', BASE)
        self.assertEqual('fe_correlated_subquery_row_limit', cause.id)
        self.assertEqual(1, len(cause.production_candidates))
        for query in ("correlated SELECT 'EXISTS SELECT LIMIT'", 'correlated SELECT * FROM t LIMIT 0',
                      'correlated SELECT x IN (1,2) FROM t LIMIT 0'):
            other = patch_planner.knowledge_map_root_cause('wrong_result_bugfix', [], query, 'branch-4.1', BASE)
            self.assertTrue(other is None or other.id != cause.id)

    def test_manifest_producer_emits_no_permission_before_semantic_review(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, repo, run, investigation, selected, _ = self.fixture(directory)
            source, suite = 'be/src/review.cpp', 'regression-test/suites/demo/value.groovy'
            (run / 'patch-plan.json').write_text(json.dumps({'inputs': {'repo_dir': str(repo)},
                'task': {'query': 'decimal_shift(0) wrong result'}, 'patch_permission': {'status': 'patch_allowed'}}))
            (run / 'context.json').write_text(json.dumps({'context_files': [
                {'path': source, 'score': 300, 'source': 'root-cause'}, {'path': suite, 'score': 200, 'source': 'tests'}],
                'localization_rules': {'semantic_review_required': True, 'rule_ids': ['fixture'],
                    'production_candidates': [{'path': source}], 'test_candidates': [{'path': suite}]}}))
            (run / 'evidence.json').write_text(json.dumps({'evidence': {'reproduction': {'status': 'imported_from_issue'}}}))
            args = apply_patch_plan.parse_args(['--patch-plan', str(run / 'patch-plan.json'),
                '--context-pack', str(run / 'context.json'), '--spec-change', str(run / 'spec.json'),
                '--evidence', str(run / 'evidence.json'), '--required-test', suite,
                '--regression-test-action', 'modify_existing', '--regression-test-path', suite])
            result = apply_patch_plan.build_manifest(args)
            self.assertEqual('semantic_review_required', result['mode'])
            self.assertEqual([], result['allowed_files'])
            self.assertEqual([source], result['semantic_review']['candidate_files'])
            args.force_allow_manifest = True
            forced = apply_patch_plan.build_manifest(args)
            self.assertEqual('investigation_only', forced['mode'])
            self.assertEqual([], forced['allowed_files'])
            args.force_allow_manifest = False
            context = json.loads((run / 'context.json').read_text())
            context['localization_rules']['test_candidates'] = []
            (run / 'context.json').write_text(json.dumps(context))
            missing = apply_patch_plan.build_manifest(args)
            self.assertEqual('investigation_only', missing['mode'])
            self.assertIn('semantic_review_test_selection_missing', missing['blocked_reasons'])
            self.assertEqual([], missing['allowed_files'])
