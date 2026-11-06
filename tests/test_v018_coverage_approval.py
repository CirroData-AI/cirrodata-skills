import copy
import json
from pathlib import Path
import unittest

from evaluation.investigation_quality import validate_coverage
from evaluation.operators.accept_v018_coverage import personal_reply
from evaluation.operators.archive_v018_member_navigation import inventory

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
APPROVED = PACKET / 'review-submissions/2026-11-06-coverage-approved-v1'
SOURCE = PACKET / 'review-submissions/2026-11-06-personal-import-v2'
DRAFT = PACKET / 'review-requests/2026-11-06-coverage-v2'


class CoverageApprovalTest(unittest.TestCase):
    def setUp(self):
        self.text = (APPROVED / 'source-response.md').read_text()
        self.binding = json.loads((DRAFT / 'binding.json').read_bytes())
        self.coverage = json.loads((APPROVED / 'coverage.json').read_bytes())

    def test_personal_reply_requires_exact_scope_name_and_bound_hashes(self):
        reply = personal_reply(self.text, self.binding, self.coverage['summary_sha256'])
        self.assertEqual(reply['reviewer'], 'gaotianpeng')
        for bad in (
            self.text.replace('- 本人姓名：gaotianpeng', '- 本人姓名：Agent'),
            self.text.replace('：支持本节所列五例精确覆盖payload\n', '：\n'),
            self.text.replace(self.binding['draft_sha256'], '0' * 64),
            self.text.replace('：2026-11-06\n', '：2026-11-06，有例外\n'),
        ):
            with self.assertRaises(ValueError):
                personal_reply(bad, self.binding, self.coverage['summary_sha256'])

    def test_five_coverage_approvals_are_consumed_without_changing_unsigned_draft(self):
        inventory(APPROVED)
        draft = json.loads((DRAFT / 'coverage-draft.json').read_bytes())
        self.assertTrue(all(r['human_approval'] is None for r in draft['cases']))
        reviews = {r['case_id']: r for r in json.loads((SOURCE / 'consumption.json').read_bytes())['cases']}
        actual = validate_coverage(self.coverage, self.coverage['summary_sha256'], reviews)
        self.assertEqual(set(actual), set(self.binding['payload_hashes']))
        self.assertNotIn('community-66024-v1', actual)
        for row in self.coverage['cases']:
            before = next(r for r in draft['cases'] if r['case_id'] == row['case_id'])
            self.assertEqual({k: v for k, v in row.items() if k != 'human_approval'},
                             {k: v for k, v in before.items() if k != 'human_approval'})

    def test_altered_coverage_payload_or_summary_cannot_reuse_personal_approval(self):
        reviews = {r['case_id']: r for r in json.loads((SOURCE / 'consumption.json').read_bytes())['cases']}
        bad = copy.deepcopy(self.coverage)
        bad['cases'][0]['domain'] = 'BE scalar/execution'
        with self.assertRaises(ValueError):
            validate_coverage(bad, self.coverage['summary_sha256'], reviews)
        with self.assertRaises(ValueError):
            validate_coverage(self.coverage, '0' * 64, reviews)

    def test_actual_scoring_preserves_misses_and_never_claims_complete_cohort_metrics(self):
        quality = json.loads((APPROVED / 'quality.json').read_bytes())
        self.assertEqual((quality['independent_responses'], quality['structured_labels_verified'],
                          quality['scored_autonomous_cases'], quality['scored_assisted_cases']), (13, 6, 5, 0))
        scored = [row for row in quality['cases'] if row['candidate'] is not None]
        self.assertEqual(len(scored), 5)
        self.assertTrue(all(not row['candidate']['complete_responsibility_hit'] for row in scored))
        self.assertEqual(quality['status'], 'blocked')
        self.assertFalse(quality['quality_metrics_calculated'])
        self.assertIsNone(quality['original_metrics'])
        self.assertFalse(quality['checks']['reviewed_real_cases'])
        self.assertFalse(quality['checks']['six_domain_coverage'])
        self.assertTrue(quality['checks']['cross_layer_families'])
        self.assertEqual(quality['domain_counts'], {'FE analysis/rewrite': 1, 'BE scalar/execution': 0,
            'LOAD/protocol': 2, 'storage/recovery': 0, 'catalog/schema-change': 2, 'auth/transaction': 0})
        self.assertIn('community-66024-v1', quality['unscored_supported_cases'])


if __name__ == '__main__':
    unittest.main()
