"""Bind engineering, limiting reviews and new historical assets without promotion."""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.operators.consume_v018_remaining_sufficiency import parse


ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'evaluation/evidence/0.18.0/clean-f86ca92-v1'
AUTH = ROOT / 'evaluation/evidence/0.18.0/auth-domain-assets-v1'
REVIEW = ROOT / 'evaluation/global-investigation-labels-v4'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class F86EvidenceTest(unittest.TestCase):
    def test_development_boundary_probe_is_not_clean_commit_acceptance(self):
        packet = ROOT / 'evaluation/evidence/0.18.0/evidence-boundary-development-v2'
        self.assertEqual('5a719ec2b3319b3cfde1f449805cfaed513186c3281f37d555efa88784930211', sha(packet / 'inventory.json'))
        self.assertEqual(61, verify_inventory(packet))
        value = read(packet / 'summary.json')
        self.assertFalse(value['product_worktree_clean'])
        self.assertFalse(value['release_ready'])
        self.assertFalse(value['quality_metrics_calculated'])
        self.assertEqual(3, len(value['cases']))
        for row in value['cases']:
            self.assertTrue(row['selected_paths_identical'])
            self.assertEqual(row['source_read_bytes_before'], row['source_read_bytes_after'])
            self.assertTrue(row['permissions_empty'])
        row = next(r for r in value['cases'] if r['case_id'] == 'community-69062-v1')
        dependency = next(r for r in row['dependency_boundaries']['entries'] if r['path'] == 'contrib/clucene')
        self.assertEqual('08d45e541fef1e48dc4ab00d2d5fde9569b49ee3', dependency['commit'])
        self.assertFalse(dependency['dependency_source_read'])
        self.assertFalse(dependency['editable'])

    def test_clean_engineering_pass_does_not_equal_quality_or_release_pass(self):
        self.assertEqual('15383301261c29ae7370e9dc7d8485c042e096a3f2d70e10b2da1f1c48dd6a44', sha(PACK / 'inventory.json'))
        self.assertEqual(670, verify_inventory(PACK))
        acceptance = read(PACK / 'acceptance.json')
        self.assertEqual('f86ca922dc8b4ddd70dbc1610f50f7c5e95bc6ba', acceptance['control_commit'])
        self.assertEqual(847, acceptance['tests'])
        self.assertEqual('passed', acceptance['engineering_acceptance'])
        self.assertEqual(1, acceptance['scored_cases_on_new_candidate'])
        self.assertEqual('blocked', acceptance['quality_status'])
        self.assertFalse(acceptance['release_ready'])
        self.assertFalse(acceptance['runtime_executed'])
        self.assertFalse(acceptance['quality_metrics_calculated'])
        self.assertEqual(17, read(PACK / 'quality/quality.json')['attempt_denominator'])

    def test_necessary_roles_retained_but_new_context_cannot_reuse_old_signatures(self):
        rows = read(PACK / 'quality/necessary-path-diagnostics.json')['cases']
        self.assertEqual(5, len(rows))
        self.assertTrue(all(r['complete_necessary_group_in_top5_parent_proxies'] for r in rows))
        self.assertEqual(18, sum(len(r['new_context_needing_classification']) for r in rows))
        self.assertEqual(4, sum(bool(r['new_context_needing_classification']) for r in rows))
        self.assertTrue(all(not r['formal_quality_result'] for r in rows))
        self.assertIsNone(read(PACK / 'review/context-supplement.json')['human_approval'])
        quality = read(PACK / 'quality/quality.json')
        self.assertEqual(6, quality['structured_labels_verified'])
        self.assertEqual(13, quality['independent_responses'])
        self.assertIsNone(quality['original_metrics'])

    def test_six_responses_are_consumed_as_limits_not_new_approvals(self):
        packet = REVIEW / 'review-submissions/2026-11-08-remaining-sufficiency-v1'
        self.assertEqual('3623316112b20d1ccd1923dce24fd2bcc84d42effcbd8a87eba041e3d505173b', sha(packet / 'inventory.json'))
        self.assertEqual(3, verify_inventory(packet))
        value = read(packet / 'consumption.json')
        self.assertEqual(6, len(value['cases']))
        self.assertEqual(0, value['new_positive_structured_labels'])
        self.assertEqual(0, value['new_coverage_approvals'])
        for row in value['cases']:
            self.assertIsNone(row['human_approval'])
            self.assertFalse(row['root_cause_verified'])
            self.assertFalse(row['new_independence_attestation_created'])
            self.assertTrue(row['next_evidence_actions'])

    def test_limiting_intake_rejects_missing_hash_or_case_and_cannot_promote(self):
        pending = read(REVIEW / 'review-requests/2026-11-07-remaining-domains-source-v3/pending.json')
        text = (REVIEW / 'review-submissions/2026-11-07-remaining-domains-response.md').read_text()
        self.assertEqual(6, len(parse(text, pending)))
        changed = copy.deepcopy(pending)
        changed['cases'].pop()
        with self.assertRaises(ValueError):
            parse(text, changed)
        with self.assertRaises(ValueError):
            parse(text.replace('证据不足', '支持精确 payload'), pending)
        digest = pending['cases'][0]['coverage_proposal']['payload_sha256']
        with self.assertRaises(ValueError):
            parse(text.replace(digest, '0' * 64), pending)

    def test_auth_first_predictions_and_inputs_remain_exact_without_qualification(self):
        self.assertEqual('3b87c87fa1cb429d1135dda16e4406e5235ce2e9668aa7cbc2c9ceab41095725', sha(AUTH / 'inventory.json'))
        self.assertEqual(28, verify_inventory(AUTH))
        lock, summary = read(AUTH / 'input-lock.json'), read(AUTH / 'summary.json')
        self.assertEqual(2, len(lock['cases']))
        for row, result in zip(lock['cases'], summary['cases']):
            self.assertEqual(row['sha256'], sha(AUTH / row['input']))
            self.assertFalse(row['eligible_for_quality_gate'])
            self.assertIsNone(row['independent_role_and_coverage_approval'])
            for arm, binding in result['arms'].items():
                report = AUTH / 'predictions' / (row['case_id'] + '.' + arm + '.json')
                self.assertEqual(binding['report_sha256'], sha(report))
                value = read(report)
                self.assertEqual(row['baseline_commit'], value['baseline_commit'])
                self.assertFalse(any(value[k] for k in ('allowed_files', 'allowed_test_files',
                    'required_tests', 'automatic_mutation_authorized')))
        self.assertFalse(summary['runtime_executed'])
        self.assertFalse(summary['held_out_claim'])
        self.assertTrue(summary['counterfactual_old_control_replay_generated_today'])
        self.assertEqual(2, len(list(AUTH.glob('index-binding-*.json'))))
        self.assertFalse(any(p.is_dir() for p in AUTH.glob('index-*')))
        self.assertTrue(read(AUTH / 'export.json')['original_temporary_inventory_not_complete_export'])
