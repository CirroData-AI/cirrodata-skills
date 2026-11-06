import hashlib
import json
from pathlib import Path
import unittest

from evaluation.investigation_quality import validate_coverage
from evaluation.operators.archive_v018_member_navigation import inventory
from evaluation.review_consumption import payload_digest

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
DRAFT = PACKET / 'review-requests/2026-11-06-coverage-v2'
APPROVED = PACKET / 'review-submissions/2026-11-06-personal-import-v2'


class CoverageReviewTest(unittest.TestCase):
    def test_all_precise_drafts_stay_unsigned_and_rejected_by_strict_consumer(self):
        self.assertEqual(inventory(DRAFT), 11)
        draft = json.loads((DRAFT / 'coverage-draft.json').read_bytes())
        binding = json.loads((DRAFT / 'binding.json').read_bytes())
        consumed = json.loads((APPROVED / 'consumption.json').read_bytes())
        reviews = {r['case_id']: r for r in consumed['cases']}
        self.assertEqual(len(draft['cases']), 5)
        for row in draft['cases']:
            self.assertIsNone(row['human_approval'])
            self.assertEqual(payload_digest({k: v for k, v in row.items() if k != 'human_approval'}),
                             binding['payload_hashes'][row['case_id']])
        with self.assertRaisesRegex(ValueError, 'actual coverage approval required'):
            validate_coverage(draft, draft['summary_sha256'], reviews)

    def test_dedicated_rule_coverage_and_cross_layer_are_not_keyword_counts(self):
        evidence = json.loads((DRAFT / 'evidence.json').read_bytes())
        rows = {r['case_id']: r for r in evidence['cases']}
        draft = {r['case_id']: r for r in json.loads((DRAFT / 'coverage-draft.json').read_bytes())['cases']}
        for cid in ('community-68714-v1', 'community-68749-v1'):
            self.assertTrue(rows[cid]['semantic_matches'])
            self.assertEqual(rows[cid]['applicable_dedicated_path_rules'], [])
            self.assertTrue(draft[cid]['without_dedicated_path_rule'])
        for cid in ('issue-51008-distribution-column-length', 'issue-51188-mysql-local-infile',
                    'issue-66419-mysql-load-reserved-identifier'):
            self.assertTrue(rows[cid]['applicable_dedicated_path_rules'])
            self.assertFalse(draft[cid]['without_dedicated_path_rule'])
            self.assertFalse(draft[cid]['cross_layer'])
        self.assertTrue(draft['community-68714-v1']['cross_layer'])
        self.assertTrue(all(r['assistance'] == 'autonomous' for r in draft.values()))
        for source in evidence['rules'].values():
            self.assertTrue(source['same_bytes'])
            self.assertEqual(hashlib.sha256((DRAFT / source['snapshot']).read_bytes()).hexdigest(), source['sha256'])

    def test_asset_upper_bound_is_not_a_pass_or_relaxed_threshold(self):
        analysis = json.loads((DRAFT / 'readiness-gap-analysis.json').read_bytes())
        self.assertEqual(analysis['actual']['approved_coverage_cases'], 0)
        self.assertEqual(analysis['actual']['scored_cases'], 0)
        self.assertFalse(analysis['actual']['quality_metrics_calculated'])
        self.assertEqual(analysis['auth_transaction_structurally_comparable'], 0)
        self.assertEqual(analysis['minimum_additional_auth_transaction_assets'], 2)
        self.assertEqual(sum(analysis['draft_coverage_if_later_approved_structural_upper_bounds_not_passes'].values()), 5)
        self.assertFalse(analysis['overall_release_ready'])
        self.assertTrue(analysis['frozen_thresholds_unchanged'])
        auth = [r for r in analysis['asset_domain_proposals'] if r['domain_proposal_not_approved'] == 'auth/transaction']
        self.assertEqual(len(auth), 2)
        self.assertTrue(all(r['structural_disqualifiers'] for r in auth))

    def test_unavailable_original_arm_is_excluded_not_guessed_autonomous(self):
        inventory(PACKET / 'review-requests/2026-11-06-coverage-v1')
        draft = json.loads((DRAFT / 'coverage-draft.json').read_bytes())
        self.assertNotIn('community-66024-v1', [r['case_id'] for r in draft['cases']])
        evidence = json.loads((DRAFT / 'evidence.json').read_bytes())
        self.assertEqual(len(evidence['excluded_approved_source_roles']), 1)
        excluded = evidence['excluded_approved_source_roles'][0]
        self.assertEqual(excluded['case_id'], 'community-66024-v1')
        self.assertEqual(excluded['assistance'], 'unconfirmed_for_unavailable_original_arm')
        self.assertFalse(excluded['coverage_payload_generated'])
        self.assertFalse(excluded['additional_signature_requested'])


if __name__ == '__main__':
    unittest.main()
