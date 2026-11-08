"""Real reviewer classifications remain pending until their new payload is approved."""
import hashlib
import json
from pathlib import Path
import unittest

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_consumption import payload_digest


ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / 'evaluation/global-investigation-labels-v4'
EXTENSION = LABELS / 'review-submissions/2026-11-07-context-extension-pending-v1'
REMAINING = LABELS / 'review-requests/2026-11-07-remaining-domains-source-v3'


def read(path):
    return json.loads(path.read_bytes())


class ContextReviewPacketsTest(unittest.TestCase):
    def test_exact_extended_payloads_are_unsigned_and_do_not_reuse_old_approval(self):
        self.assertEqual('99ddcf891da979a3ac8c7b699d82f324e14ebd92e8fce4dac1b4d13174146792',
                         hashlib.sha256((EXTENSION / 'inventory.json').read_bytes()).hexdigest())
        self.assertEqual(5, verify_inventory(EXTENSION))
        binding = read(EXTENSION / 'binding.json')
        self.assertEqual({'relevant_context': 1, 'read_only_context': 2, 'unrelated': 40},
                         binding['classification_counts'])
        pending = read(EXTENSION / 'pending-context-labels.json')
        self.assertIsNone(pending['human_approval'])
        self.assertFalse(pending['quality_metrics_calculated'])
        self.assertEqual(5, len(pending['rows']))
        for row in pending['rows']:
            self.assertIsNone(row['human_approval'])
            self.assertEqual('pending', row['status'])
            self.assertEqual(payload_digest(row['payload']), row['payload_sha256'])
            self.assertNotEqual(row['supersedes_only_after_explicit_exact_approval'], row['payload_sha256'])
        self.assertFalse(read(EXTENSION / 'ranking-response.json')['prediction_rankings_viewed_before_conclusion'])

    def test_remaining_domain_handoff_adds_exact_sources_not_human_conclusions(self):
        self.assertEqual('25c4682b3fd6c7ecb74cf8094b1442b6afaef27f7911118d30ce071d889f222b',
                         hashlib.sha256((REMAINING / 'inventory.json').read_bytes()).hexdigest())
        self.assertEqual(79, verify_inventory(REMAINING))
        binding = read(REMAINING / 'binding.json')
        self.assertEqual(13, len(binding['missing_blob_bindings_added_from_exact_tree']))
        self.assertEqual(0, binding['new_human_approvals_created'])
        pending = read(REMAINING / 'pending.json')
        self.assertFalse(pending['prediction_rankings_included'])
        self.assertFalse(pending['quality_metrics_calculated'])
        self.assertEqual(6, len(pending['cases']))
        for case in pending['cases']:
            self.assertIsNone(case['human_approval'])
            self.assertIsNone(case['coverage_proposal']['human_approval'])
            if case['source_role_proposal']:
                proposal = case['source_role_proposal']
                self.assertIsNone(proposal['human_approval'])
                self.assertEqual(payload_digest(proposal['payload']), proposal['payload_sha256'])
            else:
                self.assertEqual('community-66024-v1', case['case_id'])
                self.assertTrue(case['existing_source_approval_preserved'])

    def test_source_packets_have_complete_blob_bytes_and_preserve_failed_preparations(self):
        refs = read(REMAINING / 'source-references.json')['rows']
        self.assertEqual(83, len(refs))
        for row in refs:
            raw = (REMAINING / row['source']).read_bytes()
            self.assertEqual(row['size_bytes'], len(raw))
            self.assertEqual(row['sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(row['blob_id'], hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())
        for version in (1, 2):
            failed = REMAINING.with_name('2026-11-07-remaining-domains-source-v' + str(version))
            self.assertTrue((failed / 'FAILURE.md').is_file())
            self.assertFalse((failed / 'inventory.json').exists())
