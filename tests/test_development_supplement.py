from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import unittest

import yaml

from cirrodata_skills import evaluation_registry


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v1'
V2 = ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v2'
CASES = ('development-68716-41-v1', 'development-69490-41-v1')


class DevelopmentSupplementTest(unittest.TestCase):
    def test_frozen_bundle_members_match_and_inventory_is_complete(self):
        for archive in (EVIDENCE, V2):
            with self.subTest(archive=archive.name):
                seen = set()
                for line in (archive / 'SHA256SUMS').read_text().splitlines():
                    digest, relative = line.split('  ', 1)
                    self.assertFalse(Path(relative).is_absolute())
                    self.assertNotIn('..', Path(relative).parts)
                    self.assertNotIn(relative, seen)
                    seen.add(relative)
                    self.assertEqual(digest, hashlib.sha256((archive / relative).read_bytes()).hexdigest())
                actual = {p.relative_to(archive).as_posix() for p in archive.rglob('*') if p.is_file()}
                self.assertEqual(actual - {'SHA256SUMS'}, seen)

    def test_public_exposed_cases_remain_development_with_blocked_first_results(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            shutil.copytree(EVIDENCE / 'registry/evaluation', workspace / 'evaluation')
            result = evaluation_registry.summarize(ROOT, workspace)
        self.assertEqual(result['registered_cases'], 2)
        self.assertEqual(result['distinct_families'], 2)
        self.assertEqual(result['by_role'], {'development': {'cases': 2, 'families': 2}})
        self.assertEqual(result['decisions'], {'planning_blocked': 2})
        self.assertEqual(result['held_out_acceptance'], 'not_evaluated')
        for row in result['cases']:
            self.assertTrue(row['first_attempt_recorded'])
            self.assertFalse(row['prediction_recorded'])
            self.assertEqual(row['initial_admission']['exposure'], 'public_solution')
        comparison = json.loads((V2 / 'comparison.json').read_text())
        self.assertFalse(comparison['new_evaluation_first_record'])
        self.assertFalse(comparison['control_plane']['worktree_clean'])
        self.assertTrue(comparison['v1_archive_unchanged'])
        self.assertEqual(comparison['v1_file_hashes'], {
            p.relative_to(EVIDENCE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in EVIDENCE.rglob('*') if p.is_file()})

    def test_producer_inputs_exclude_public_implementation_and_fix_text(self):
        manifest = json.loads((EVIDENCE / 'manifest.json').read_text())
        self.assertEqual(manifest['full_manifest_predictions'], 0)
        self.assertFalse(manifest['candidate_generated'])
        self.assertFalse(manifest['runtime_executed'])
        self.assertFalse(manifest['routing_modified'])
        for case in CASES:
            path = EVIDENCE / 'frozen-inputs-v2' / case / 'input.yaml'
            value = yaml.safe_load(path.read_text())
            self.assertEqual(value['case_id'], case)
            self.assertEqual(value['source_policy'], {'historical_patch_available': False, 'labels_available': False})
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             json.loads((EVIDENCE / 'registry/evaluation/cases' / case / 'input.json').read_text())['payload']['input_sha256'])
            for forbidden in ('Root cause', 'Suggested fix', 'be/src/', 'fe/fe-core/', 'EliminateLimitUnderApply', 'StringArithmetic.java'):
                self.assertNotIn(forbidden, path.read_text())
            for name, digest in manifest['first_result_receipts'][case].items():
                self.assertEqual(digest, hashlib.sha256((EVIDENCE / 'registry/evaluation/cases' / case / name).read_bytes()).hexdigest())
            v2_input = V2 / 'replay/inputs' / case.replace('-v1', '-v2') / 'input.yaml'
            self.assertEqual(path.read_bytes(), v2_input.read_bytes())

    def test_source_and_required_test_proposals_do_not_claim_approved_labels(self):
        proposals = json.loads((EVIDENCE / 'source-review/proposals.json').read_text())
        self.assertEqual(proposals['review_status'], 'proposed_not_human_approved')
        self.assertEqual(proposals['runtime_verification'], 'not_executed')
        self.assertEqual(proposals['version_applicability'], 'unknown')
        self.assertTrue(proposals['created_after_first_result'])
        self.assertEqual({c['case_id'] for c in proposals['cases']}, set(CASES))
        for case in proposals['cases']:
            self.assertFalse(case['exact_required_tests_approved'])
            self.assertEqual(len(case['required_test_proposals']), 1)
        comparison = json.loads((V2 / 'comparison.json').read_text())
        for relative, digest in comparison['source_files'].items():
            self.assertEqual(digest, hashlib.sha256((V2 / 'source-snapshot' / relative).read_bytes()).hexdigest())
        for row in comparison['cases']:
            self.assertTrue(row['query_equal_v1'])
            self.assertEqual(row['v2_planning_code'], 'BRANCH_MAPPING_PENDING')
            self.assertFalse(row['full_manifest_generated'])
            report = json.loads((V2 / f"{row['issue']}-06-investigate.json").read_text())
            self.assertEqual(report['problem_features']['query_source']['kind'], 'bound_localization_input')
            self.assertNotIn('master', report['search_terms'])
            self.assertEqual(report['allowed_files'], [])
            self.assertEqual(report['allowed_test_files'], [])
            self.assertEqual(report['required_tests'], [])
            self.assertFalse(report['automatic_mutation_authorized'])
            self.assertLessEqual(report['budget']['total_search_probes'], report['budget']['max_terms'])


if __name__ == '__main__':
    unittest.main()
