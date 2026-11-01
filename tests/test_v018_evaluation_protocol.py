import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EvaluationProtocolTest(unittest.TestCase):
    def test_review_drafts_are_separate_and_cannot_count_as_labels(self):
        inputs = json.loads((ROOT/'evaluation/global-investigation-v1/input-lock.json').read_bytes())
        review = json.loads((ROOT/'evaluation/global-investigation-labels-v1/responsibility-review.json').read_bytes())
        self.assertFalse(review['prediction_input'])
        self.assertEqual({c['case_id'] for c in inputs['cases']}, {c['case_id'] for c in review['cases']})
        self.assertEqual(2, sum(bool(c['citations']) for c in review['cases']))
        for case in review['cases']:
            self.assertFalse(case['metric_eligible'] or case['human_approved'] or case['root_cause_confirmed'])
            for citation in case['citations']:
                self.assertEqual(citation['excerpt_sha256'], hashlib.sha256(citation['excerpt'].encode()).hexdigest())

    def test_frozen_thresholds_block_missing_labels_and_separate_manual_hints(self):
        thresholds = json.loads((ROOT/'evaluation/global-investigation-v1/thresholds-v1.json').read_bytes())
        gates = thresholds['gates']
        self.assertEqual(0, gates['automatic_edit_permissions_max'])
        self.assertEqual(0.8, gates['responsibility_group_recall_min'])
        self.assertEqual(5, gates['top_k'])
        self.assertEqual(12, thresholds['prerequisites']['reviewed_real_cases_min'])
        policy = thresholds['measurement_policy']
        self.assertEqual('not_evaluated_not_pass', policy['missing_label_action'])
        self.assertEqual('assisted_cohort_separate_from_autonomous_discovery', policy['manual_file_or_symbol_hints'])
