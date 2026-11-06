import json
from pathlib import Path
import unittest

from evaluation.operators.accept_v018_personal_response import fields
from evaluation.operators.archive_v018_member_navigation import inventory


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
IMPORTED = PACKET / 'review-submissions/2026-11-06-personal-import-v1'
PENDING = PACKET / 'review-requests/2026-11-06-clean-3e39b40-v1/pending-five-source-roles.json'


class PersonalResponseImportTest(unittest.TestCase):
    def setUp(self):
        self.text = (IMPORTED / 'source-response.md').read_text()
        self.expected = {r['case_id']: r['payload_sha256'] for r in json.loads(PENDING.read_bytes())['rows']}

    def test_partial_import_accepts_one_exact_case_and_not_agent_hashes(self):
        parsed = fields(self.text, self.expected)
        self.assertEqual({cid for cid, row in parsed.items() if row['exact_approval_complete']}, {'community-68749-v1'})
        for cid in ('community-68714-v1', 'issue-51008-distribution-column-length'):
            self.assertTrue(parsed[cid]['independence_complete'])
            self.assertEqual(parsed[cid]['personal_payload_sha256'], '')
            self.assertFalse(parsed[cid]['exact_approval_complete'])
        self.assertIsNone(parsed['issue-51188-mysql-local-infile']['prediction_rankings_viewed_before_conclusion'])

    def test_personal_hash_drift_and_duplicate_heading_rejected(self):
        digest = self.expected['community-68749-v1']
        text = self.text.replace('仅支持时填写）：' + digest, '仅支持时填写）：' + '0' * 64)
        with self.assertRaises(ValueError):
            fields(text, self.expected)
        with self.assertRaises(ValueError):
            fields(self.text + '\n### #68749：community-68749-v1\n', self.expected)

    def test_blank_rank_statement_is_not_inferred_from_support(self):
        text = self.text.replace('- 形成结论前是否看过预测排名：没有', '- 形成结论前是否看过预测排名：')
        parsed = fields(text, self.expected)
        self.assertFalse(any(row['exact_approval_complete'] for row in parsed.values()))
        self.assertFalse(any(row['independence_complete'] for row in parsed.values()))

    def test_new_bundle_retains_prior_approval_without_fabricating_coverage(self):
        self.assertEqual(inventory(IMPORTED), 13)
        labels = json.loads((IMPORTED / 'structured-labels.json').read_bytes())
        self.assertEqual({row['case_id'] for row in labels['cases']}, {'community-66024-v1', 'community-68749-v1'})
        old = json.loads((PACKET / 'review-submissions/2026-11-05-66024-kingstar158-approved-v2/structured-labels.json').read_bytes())
        self.assertEqual(next(row for row in labels['cases'] if row['case_id'] == 'community-66024-v1'), old['cases'][0])
        quality = json.loads((IMPORTED / 'quality.json').read_bytes())
        self.assertEqual((quality['independent_responses'], quality['structured_labels_verified']), (12, 2))
        self.assertEqual(quality['status'], 'blocked')
        self.assertEqual(quality['scored_autonomous_cases'] + quality['scored_assisted_cases'], 0)
        self.assertFalse(quality['quality_metrics_calculated'])
        self.assertIsNone(quality['original_metrics'])

    def test_completed_followup_retains_old_approvals_and_counts_only_new_cases(self):
        latest = PACKET / 'review-submissions/2026-11-06-personal-import-v2'
        inventory(latest)
        parsed = fields((latest / 'source-response.md').read_text(), self.expected)
        self.assertTrue(all(row['exact_approval_complete'] for row in parsed.values()))
        receipt = json.loads((latest / 'approval-receipt.json').read_bytes())
        self.assertEqual(len(receipt['new_exact_payload_approvals']), 4)
        self.assertEqual(receipt['previous_exact_approvals_retained_without_recounting'], ['community-68749-v1'])
        self.assertEqual(receipt['new_independent_case_responses'], ['issue-51188-mysql-local-infile'])
        old_labels = json.loads((IMPORTED / 'structured-labels.json').read_bytes())
        new_labels = json.loads((latest / 'structured-labels.json').read_bytes())
        by_id = {row['case_id']: row for row in new_labels['cases']}
        self.assertEqual(len(by_id), 6)
        for old in old_labels['cases']:
            self.assertEqual(by_id[old['case_id']], old)
        quality = json.loads((latest / 'quality.json').read_bytes())
        self.assertEqual((quality['independent_responses'], quality['structured_labels_verified']), (13, 6))
        self.assertEqual(quality['status'], 'blocked')
        self.assertEqual(quality['scored_autonomous_cases'] + quality['scored_assisted_cases'], 0)
        self.assertFalse(quality['quality_metrics_calculated'])
        for row in quality['cases']:
            if row['case_id'] in self.expected:
                self.assertEqual(row['unclassified_context_paths'], [])
                self.assertEqual(row['gaps'], ['approved_coverage_required'])


if __name__ == '__main__':
    unittest.main()
