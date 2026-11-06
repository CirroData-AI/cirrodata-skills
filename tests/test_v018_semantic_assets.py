"""Semantic scenarios remain distinct from defect/held-out qualification."""
import hashlib
import json
from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]


class SemanticAssetsTest(unittest.TestCase):
    def test_frozen_scenarios_are_bound_and_not_claimed_as_defects(self):
        base = ROOT / 'evaluation/global-investigation-v3'
        lock = json.loads((base / 'input-lock.json').read_bytes())
        self.assertEqual(2, len(lock['cases']))
        self.assertFalse(lock['labels_in_prediction_inputs'])
        self.assertFalse(lock['held_out_claim'])
        self.assertFalse(lock['runtime_executed'])
        for case in lock['cases']:
            data = (base / case['input']).read_bytes()
            self.assertEqual(case['sha256'], hashlib.sha256(data).hexdigest())
            self.assertEqual(case['size_bytes'], len(data))
            self.assertFalse(case['real_defect_claim'])
            self.assertFalse(case['eligible_for_original_real_case_gate'])
            self.assertFalse(case['independent_coverage_approved'])
            value = yaml.safe_load(data)
            self.assertFalse(value['source_policy']['historical_patch_available'])
            self.assertFalse(value['source_policy']['labels_available'])
            self.assertIn('Not executed', value['reproduction']['actual'])
            self.assertNotIn('required_files', value)

    def test_scenarios_include_operations_expected_results_and_cleanup(self):
        base = ROOT / 'evaluation/global-investigation-v3/inputs'
        auth = yaml.safe_load((base / 'scenario-auth-select-revoke-31-v1.yaml').read_bytes())
        txn = yaml.safe_load((base / 'scenario-transaction-rollback-31-v1.yaml').read_bytes())
        self.assertIn('REVOKE SELECT_PRIV', auth['reproduction']['sql'])
        self.assertIn('fresh', auth['reproduction']['operation'])
        self.assertIn('Cleanup', auth['reproduction']['operation'])
        self.assertIn('ROLLBACK', txn['reproduction']['sql'])
        self.assertIn('COMMIT', txn['reproduction']['sql'])
        self.assertIn('cleaning up', txn['reproduction']['operation'])
