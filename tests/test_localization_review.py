from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
import os
import subprocess
import sys

from cirrodata_skills import cli
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.localization_review import prepare_review, approve_review, narrow_manifest, digest
from cirrodata_skills.qualification import QualificationError
from tests import test_localization_investigation as investigation_fixture
from scripts.validate_artifact_contract import validate_path

ROOT = Path(__file__).resolve().parents[1]


class LocalizationReviewTest(unittest.TestCase):
    def fixture(self, directory, sql=False):
        extra = {'regression-test/suites/demo/value.groovy': 'qt_value "select decimal_shift(1)"\n',
                 'regression-test/data/demo/value.out': '-- !value --\n1\n'} if sql else {}
        extra['be/src/review.cpp'] = 'int decimal_shift(int n) { return n; }\n'
        workspace, repo = investigation_fixture.LocalizationInvestigationTest().fixture(Path(directory), 'select decimal_shift(1)', extra)
        run = workspace / 'runs/test-run'
        investigation = run / 'investigation.json'
        investigation.write_text(json.dumps(investigate_run(workspace, 'test-run')))
        paths = {'patch_plan': run / 'patch-plan.json', 'context_pack': run / 'context.json',
                 'spec_change': run / 'spec.json', 'evidence': run / 'evidence.json'}
        for path in paths.values():
            path.write_text('{}')
        test = 'regression-test/suites/demo/value.groovy' if sql else 'test/DecimalTest.cpp'
        manifest = {'mode': 'patch_manifest', 'artifact_metadata': {'lineage_status': 'bound', 'run_id': 'test-run'},
                    'inputs': {key: str(path) for key, path in paths.items()},
                    'allowed_files': ['src/Decimal.cpp', 'src/CheckInputType.java'],
                    'allowed_test_files': [test] + (['regression-test/data/demo/value.out'] if sql else []),
                    'required_tests': [test], 'review_context_files': [],
                    'regression_test_policy': {'action': 'modify_existing', 'test_files': [test] if sql else [],
                                               'expected_output_files': ['regression-test/data/demo/value.out'] if sql else []}}
        (run / 'patch-apply').mkdir()
        (run / 'patch-apply/patch-edit-manifest.json').write_text(json.dumps(manifest))
        selection = {'source_reviews': [{'path': 'src/Decimal.cpp', 'line_start': 1, 'line_end': 1,
                                        'rationale': 'The implementation directly returns the input in this controlled fixture.'}],
                     'test_reviews': [{'path': test, 'line_start': 1, 'line_end': 1,
                                       'rationale': 'This controlled assertion checks the selected function result against its expected value.',
                                       'expected_behavior': 'The function preserves the input value for this controlled assertion.',
                                       'coverage_decision': 'existing_assertion',
                                       **({'golden_tag': 'value'} if sql else {})}]}
        selected = run / 'selection.json'
        selected.write_text(json.dumps(selection))
        return workspace, repo, run, investigation, selected, manifest

    def test_pending_review_does_not_authorize_and_exact_token_is_required(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            self.assertEqual('awaiting_human_review', proposal['status'])
            self.assertFalse(proposal['payload']['execution_authorized'])
            with self.assertRaises(QualificationError):
                approve_review(ROOT, workspace, 'test-run', '0' * 64, 'Fixture reviewer')
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            self.assertEqual('pass', validate_path(approved, ROOT / 'schemas')['status'])
            narrowed = narrow_manifest(ROOT, manifest, approved, repo)
            self.assertEqual(['src/Decimal.cpp'], narrowed['allowed_files'])
            self.assertIn('src/CheckInputType.java', narrowed['review_context_files'])
            self.assertTrue(narrowed['human_review_required'])
            self.assertEqual('patch_manifest', narrowed['mode'])
            self.assertEqual(manifest['required_tests'], narrowed['required_tests'])

    def test_blocked_manifest_and_scope_expansion_are_rejected(self):
        for change in ('blocked', 'expanded'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
                if change == 'blocked':
                    manifest['mode'] = 'investigation_only'
                    (run / 'patch-apply/patch-edit-manifest.json').write_text(json.dumps(manifest))
                else:
                    value = json.loads(selected.read_text())
                    value['source_reviews'][0]['path'] = 'src/Noise.cpp'
                    selected.write_text(json.dumps(value))
                with self.assertRaises(QualificationError):
                    prepare_review(ROOT, workspace, 'test-run', investigation, selected)

    def test_parent_drift_blocks_approval_without_overwriting_proposal(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            original = (run / 'localization-review/review-proposal.json').read_bytes()
            (run / 'context.json').write_text('{"changed":true}')
            with self.assertRaisesRegex(QualificationError, 'drifted'):
                approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            self.assertEqual(original, (run / 'localization-review/review-proposal.json').read_bytes())
            self.assertFalse((run / 'localization-review/approved-review.json').exists())

    def test_sql_semantic_review_binds_exact_golden_and_preserves_executor_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary, sql=True)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            golden = proposal['payload']['test_reviews'][0]['golden']
            self.assertEqual('bound_static', golden['status'])
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            result = narrow_manifest(ROOT, manifest, approved, repo)
            self.assertEqual(manifest['allowed_test_files'], result['allowed_test_files'])
            self.assertNotIn('approval_token', result)
            self.assertFalse(json.loads(approved.read_text())['payload']['execution_authorized'])

    def test_consumer_rejects_changed_inputs_wrong_repository_or_new_blocker(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            for variant, directory in ((dict(manifest, mode='investigation_only'), repo), (manifest, run)):
                with self.assertRaises(QualificationError):
                    narrow_manifest(ROOT, variant, approved, directory)
            changed = copy.deepcopy(manifest)
            changed['inputs']['patch_plan'] = str(run / 'spec.json')
            with self.assertRaises(QualificationError):
                narrow_manifest(ROOT, changed, approved, repo)

    def test_citation_tampering_remains_rejected_even_with_recomputed_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            receipt = json.loads(approved.read_text())
            receipt['payload']['source_reviews'][0]['lines_sha256'] = '0' * 64
            receipt['approval']['token'] = digest(receipt['payload'])
            approved.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(QualificationError, 'citation drifted'):
                narrow_manifest(ROOT, manifest, approved, repo)

    def test_cli_review_has_no_execution_switch(self):
        args = cli.build_parser().parse_args(['replay', 'review-approve', '--workspace', '/tmp/test', '--run-id', 'test-run',
                                             '--approval-token', 'x', '--reviewer', 'Fixture reviewer'])
        self.assertIs(cli.command_replay_review, args.handler)
        self.assertFalse(hasattr(args, 'execute'))

    def test_review_cannot_delete_mandatory_regression_or_replace_authoring_policy(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary, sql=True)
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            changed = copy.deepcopy(manifest)
            changed['regression_test_policy']['action'] = 'not_required'
            with self.assertRaisesRegex(QualificationError, 'original regression'):
                narrow_manifest(ROOT, changed, approved, repo)

    def test_missing_assertion_is_explicit_authoring_not_covered(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary, sql=True)
            value = json.loads(selected.read_text())
            value['test_reviews'][0]['coverage_decision'] = 'authoring_required'
            selected.write_text(json.dumps(value))
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            self.assertEqual('authoring_required', proposal['payload']['test_reviews'][0]['coverage_decision'])
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            self.assertEqual('modify_existing', narrow_manifest(ROOT, manifest, approved, repo)['regression_test_policy']['action'])

    def test_symlink_and_empty_review_cannot_bypass_explicit_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, manifest = self.fixture(temporary)
            alias = run / 'investigation-link.json'
            alias.symlink_to(investigation)
            with self.assertRaises(QualificationError):
                prepare_review(ROOT, workspace, 'test-run', alias, selected)
            value = json.loads(selected.read_text())
            value['test_reviews'] = []
            selected.write_text(json.dumps(value))
            with self.assertRaises(QualificationError):
                prepare_review(ROOT, workspace, 'test-run', investigation, selected)

    def test_script_entry_consumes_review_without_source_pythonpath(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo, run, investigation, selected, _ = self.fixture(temporary, sql=True)
            source, suite = 'be/src/review.cpp', 'regression-test/suites/demo/value.groovy'
            (run / 'patch-plan.json').write_text(json.dumps({'inputs': {'repo_dir': str(repo)},
                'task': {'query': 'decimal_shift(1) wrong result'}, 'patch_permission': {'status': 'patch_allowed'}}))
            (run / 'context.json').write_text(json.dumps({'context_files': [
                {'path': source, 'score': 300, 'source': 'root-cause', 'reason': 'review fixture implementation'},
                {'path': suite, 'score': 200, 'source': 'tests', 'reason': 'review fixture regression'}]}))
            (run / 'evidence.json').write_text(json.dumps({'evidence': {'reproduction': {'status': 'imported_from_issue'}}}))
            env = {key: value for key, value in os.environ.items() if key not in {'PYTHONPATH', 'RUN_ID', 'RUN_MANIFEST'}}
            env.update({'RUN_ID': 'test-run', 'RUN_MANIFEST': str(run / 'run-manifest.json')})
            init = subprocess.run([sys.executable, str(ROOT / 'scripts/run_manifest.py'), 'init',
                '--run-dir', str(run), '--manifest', str(run / 'run-manifest.json'), '--run-id', 'test-run',
                '--workflow', 'review-subprocess-test', '--query', 'decimal_shift(1)',
                '--repo-dir', str(repo), '--base-ref', 'HEAD'], cwd=temporary, env=env, capture_output=True, text=True)
            self.assertEqual(0, init.returncode, init.stderr)
            command = [sys.executable, str(ROOT / 'scripts/apply_patch_plan.py'),
                '--patch-plan', str(run / 'patch-plan.json'), '--context-pack', str(run / 'context.json'),
                '--spec-change', str(run / 'spec.json'), '--evidence', str(run / 'evidence.json'),
                '--output-dir', str(run / 'patch-apply'), '--required-test', suite,
                '--regression-test-action', 'modify_existing', '--regression-test-path', suite,
                '--regression-golden-output', 'required', '--force']
            initial = subprocess.run(command, cwd=temporary, env=env, capture_output=True, text=True)
            self.assertEqual(0, initial.returncode, initial.stderr)
            value = json.loads(selected.read_text())
            value['source_reviews'][0]['path'] = source
            selected.write_text(json.dumps(value))
            proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
            approved = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Fixture reviewer')
            result = subprocess.run(command + ['--localization-review', str(approved)], cwd=temporary,
                                    env=env, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
            self.assertEqual([source], manifest['allowed_files'])
            self.assertEqual([suite], manifest['required_tests'])
            self.assertEqual('bound', manifest['artifact_metadata']['lineage_status'])
            self.assertEqual(str(approved), manifest['inputs']['localization_review'])


if __name__ == '__main__':
    unittest.main()
