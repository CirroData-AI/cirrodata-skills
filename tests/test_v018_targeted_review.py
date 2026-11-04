import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
REQUEST_ROOT = PACKET / 'review-requests/2026-11-04-gaotianpeng-two-case'


class TargetedReviewTest(unittest.TestCase):
    def request(self):
        return json.loads((REQUEST_ROOT / 'request.json').read_bytes())

    def test_request_is_exactly_two_pending_cases_and_does_not_reuse_old_attestation(self):
        request = self.request()
        self.assertEqual('gaotianpeng', request['reviewer'])
        self.assertEqual('pending_per_case_review', request['status'])
        self.assertEqual({'issue-51008-distribution-column-length', 'issue-51188-mysql-local-infile'},
                         {c['case_id'] for c in request['cases']})
        self.assertFalse(request['independence_attestation_reused_from_other_cases'])
        for case in request['cases']:
            self.assertEqual('pending', case['decision'])
            self.assertIsNone(case['independent_review'])
            self.assertFalse(case['human_approved'] or case['metric_eligible'])
        self.assertEqual([], request['allowed_files'])
        self.assertEqual([], request['allowed_test_files'])
        self.assertFalse(request['automatic_mutation_authorized'] or request['approval_authorizes_editing']
                         or request['approval_authorizes_release'])

    def test_bound_material_retains_source_counterevidence_and_excludes_prediction_fields(self):
        request = self.request()
        for key in ('source_material', 'review_form'):
            value = request[key]
            self.assertEqual(value['sha256'], hashlib.sha256((REQUEST_ROOT / value['path']).read_bytes()).hexdigest())
        self.assertEqual(request['source_packet_sha256'], hashlib.sha256((ROOT / request['source_packet']).read_bytes()).hexdigest())
        self.assertEqual(request['source_summary_sha256'], hashlib.sha256((ROOT / request['source_summary']).read_bytes()).hexdigest())
        packet = json.loads((ROOT / request['source_packet']).read_bytes())
        lock = json.loads((ROOT / 'evaluation/global-investigation-v1/input-lock.json').read_bytes())
        material = (REQUEST_ROOT / request['source_material']['path']).read_text()
        self.assertNotIn('prediction_sha256', material)
        for case in request['cases']:
            original = next(c for c in packet['cases'] if c['case_id'] == case['case_id'])
            frozen = next(c for c in lock['cases'] if c['case_id'] == case['case_id'])
            self.assertEqual(frozen['sha256'], case['input_sha256'])
            self.assertEqual(frozen['baseline_commit'], case['baseline_commit'])
            self.assertIn('counterevidence', {c['role'] for c in case['citations']})
            for cite in original['citations']:
                self.assertIn(cite['excerpt'].rstrip(), material)
                self.assertEqual(cite['excerpt_sha256'], hashlib.sha256(cite['excerpt'].encode()).hexdigest())
            self.assertNotIn('original_retrieval_observations', case)
            self.assertNotIn('prediction_sha256', case)
        self.assertFalse(request['material_contains_prediction_rankings'] or request['material_contains_participant_decisions']
                         or request['material_contains_historical_patch'])

    def test_source_verification_and_conditional_count_are_not_human_or_release_acceptance(self):
        audit = json.loads((REQUEST_ROOT / 'source-audit.json').read_bytes())
        self.assertEqual(5, audit['audit']['verified_citations'])
        self.assertTrue(audit['source_worktree_clean'])
        self.assertFalse(audit['human_approval_recorded'] or audit['runtime_executed'])
        self.assertEqual(0, audit['audit']['approved_labels'])
        projection = self.request()['conditional_projection_if_both_independently_support']
        self.assertTrue(projection['not_actual_acceptance'])
        self.assertEqual(13, projection['independently_reviewed_responses'])
        self.assertEqual(11, projection['independent_responsibility_supports'])
        self.assertFalse(projection['all_domain_qualification_satisfied'] or projection['quality_metrics_calculated'])
