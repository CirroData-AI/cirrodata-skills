import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InvestigationFollowupTest(unittest.TestCase):
    def test_all_frozen_predictions_bound_without_promoting_labels(self):
        packet = json.loads((ROOT/'evaluation/global-investigation-labels-v2/followup-draft.json').read_bytes())
        lock = json.loads((ROOT/'evaluation/global-investigation-v1/input-lock.json').read_bytes())
        expected = {c['case_id']:c for c in lock['cases']}
        self.assertEqual(set(expected), {c['case_id'] for c in packet['cases']})
        self.assertEqual(len(expected), len(packet['cases']))
        self.assertFalse(packet['prediction_input'] or packet['historical_patch_used'])
        self.assertFalse(packet['automatic_mutation_authorized'])
        self.assertEqual([], packet['allowed_files'])
        self.assertEqual([], packet['allowed_test_files'])
        self.assertIsNone(packet['responsibility_recall'])
        self.assertIsNone(packet['unrelated_context_fraction'])
        for case in packet['cases']:
            frozen = expected[case['case_id']]
            self.assertEqual(frozen['baseline_commit'], case['baseline_commit'])
            self.assertEqual(frozen['sha256'], case['input_sha256'])
            path = ROOT/'evaluation/evidence/0.18.0/clean-a4e2b9e-v2'/(case['case_id']+'.report.json')
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), case['prediction_sha256'])
            self.assertEqual(json.loads(path.read_bytes())['status'], case['original_status'])
            self.assertTrue(case['gap_types'])
            self.assertTrue(case['prediction_visible_to_analyst'])
            for key in ('independent_review','human_approved','metric_eligible','root_cause_confirmed'):
                self.assertIs(case[key], False)

    def test_citations_keep_counterevidence_and_assistance_provenance(self):
        packet = json.loads((ROOT/'evaluation/global-investigation-labels-v2/followup-draft.json').read_bytes())
        reviewed = [c for c in packet['cases'] if c['citations']]
        self.assertEqual(5, len(reviewed))
        self.assertEqual(14, sum(len(c['citations']) for c in reviewed))
        self.assertGreaterEqual(sum(x['role']=='counterevidence' for c in reviewed for x in c['citations']), 3)
        for case in reviewed:
            for cite in case['citations']:
                self.assertEqual('post_prediction_analyst_selected', cite['discovery'])
                self.assertEqual(hashlib.sha256(cite['excerpt'].encode()).hexdigest(), cite['excerpt_sha256'])
                self.assertEqual(cite['end_line']-cite['start_line']+1, len(cite['excerpt'].splitlines()))
                self.assertFalse(Path(cite['path']).is_absolute())
                self.assertNotIn('..', Path(cite['path']).parts)
