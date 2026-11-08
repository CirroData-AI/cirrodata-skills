"""Guard the clean 5d18efb engineering evidence without inventing quality approval."""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from evaluation.operators.archive_v018_business_development import verify_inventory


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'evaluation/evidence/0.18.0/clean-5d18efb-v1'
COMMIT = '5d18efb224fcf1652fc15809dafbe90a014e0886'
INVENTORY_SHA = 'c37912082f9d29e0972603dc4112a4b9ff7b227f2c2b78339304bc3438c02128'


def read(path):
    return json.loads(path.read_bytes())


def bound_outcomes(acceptance, quality):
    assert acceptance['control_commit'] == COMMIT and acceptance['control_worktree_clean']
    assert acceptance['engineering_acceptance'] == 'passed' and acceptance['tests'] == 829
    assert acceptance['investigations'] == 17 and acceptance['supplemental_non_defect_semantic_assets'] == 2
    assert acceptance['quality_status'] == quality['status'] == 'blocked'
    assert not acceptance['release_ready'] and not quality['release_ready']
    assert acceptance['source_labels_verified'] == quality['structured_labels_verified'] == 6
    assert acceptance['independent_responses'] == quality['independent_responses'] == 13
    assert quality['scored_autonomous_cases'] == quality['scored_assisted_cases'] == 0
    assert not quality['quality_metrics_calculated'] and quality['original_metrics'] is None
    assert not acceptance['runtime_executed'] and not acceptance['held_out_claim']
    assert not acceptance['automatic_mutation_authorized']


class CleanBoundReplayTest(unittest.TestCase):
    def test_inventory_and_accurate_clean_control_are_frozen(self):
        self.assertEqual(INVENTORY_SHA, hashlib.sha256((PACK / 'inventory.json').read_bytes()).hexdigest())
        self.assertEqual(670, verify_inventory(PACK))
        bound_outcomes(read(PACK / 'acceptance.json'), read(PACK / 'quality/quality.json'))
        comparison = read(PACK / 'investigation/comparison.json')
        self.assertEqual(COMMIT, comparison['control_commit'])
        for row in comparison['cases']:
            self.assertTrue(all(row[k] for k in ('frozen_input_equal', 'query_equal', 'baseline_equal',
                'initial_budget_limits_equal', 'permissions_empty')))

    def test_new_context_stays_pending_while_necessary_groups_are_retained(self):
        diagnostics = read(PACK / 'quality/necessary-path-diagnostics.json')
        self.assertEqual(5, len(diagnostics['cases']))
        self.assertTrue(all(row['complete_necessary_group_in_top5_parent_proxies'] for row in diagnostics['cases']))
        supplement = read(PACK / 'review/context-supplement.json')
        self.assertIsNone(supplement['human_approval'])
        self.assertEqual(5, len(supplement['cases']))
        for row in supplement['cases']:
            self.assertIsNone(row['human_approval'])
            self.assertTrue(row['existing_source_label_approval'])
            self.assertTrue(row['existing_coverage_approval'])
            self.assertTrue(all(item['classification'] is None for item in row['new_classification_rows']))

    def test_engineering_pass_cannot_promote_blocked_quality_or_runtime_claims(self):
        acceptance, quality = read(PACK / 'acceptance.json'), read(PACK / 'quality/quality.json')
        for field in ('release_ready', 'runtime_executed', 'held_out_claim', 'automatic_mutation_authorized'):
            changed = copy.deepcopy(acceptance)
            changed[field] = True
            with self.assertRaises(AssertionError):
                bound_outcomes(changed, quality)
        changed = copy.deepcopy(quality)
        changed['status'] = 'passed'
        with self.assertRaises(AssertionError):
            bound_outcomes(acceptance, changed)
