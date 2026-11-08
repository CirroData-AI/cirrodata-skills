"""Personal fields and exact confirmation, not Agent hash notes, authorize context labels."""
import hashlib
import json
from pathlib import Path
import unittest

from evaluation.operators.accept_v018_context_extension import DESCRIPTIVE_ANSWERS, parse_personal_response
from evaluation.operators.archive_v018_business_development import verify_inventory


ROOT = Path(__file__).resolve().parents[1]
APPROVED = ROOT / ('evaluation/global-investigation-labels-v4/review-submissions/'
                   '2026-11-08-context-approved-v1')


class ContextApprovalTest(unittest.TestCase):
    def test_real_context_approval_is_append_only_without_inflating_independent_case_count(self):
        self.assertEqual('3329b9318316cd4c402dc9cca24705304199ee5591dad581a04767660c884932',
                         hashlib.sha256((APPROVED / 'inventory.json').read_bytes()).hexdigest())
        self.assertEqual(10, verify_inventory(APPROVED))
        receipt = json.loads((APPROVED / 'approval-receipt.json').read_bytes())
        self.assertEqual(0, receipt['new_independent_case_responses'])
        self.assertEqual(0, receipt['new_source_role_labels'])
        self.assertEqual(5, receipt['extended_context_payloads'])
        self.assertTrue(receipt['existing_coverage_unchanged'])
        for row in receipt['supersessions']:
            self.assertNotEqual(row['old_approval']['approved_payload_sha256'], row['new_approval']['approved_payload_sha256'])
            self.assertTrue(row['source_roles_unchanged'])
        self.assertTrue(all(not row['agent_note_used_as_approval'] for row in receipt['parsed_personal_fields'].values()))

    def test_five_scored_cases_do_not_become_full_cohort_quality_or_new_code_acceptance(self):
        quality = json.loads((APPROVED / 'quality.json').read_bytes())
        self.assertEqual(13, quality['independent_responses'])
        self.assertEqual(6, quality['structured_labels_verified'])
        self.assertEqual(5, quality['scored_autonomous_cases'])
        self.assertEqual(17, quality['attempt_denominator'])
        self.assertEqual('blocked', quality['status'])
        self.assertFalse(quality['quality_metrics_calculated'])
        self.assertIsNone(quality['original_metrics'])
        scored = [r for r in quality['cases'] if r['candidate'] is not None]
        self.assertEqual(5, len(scored))
        self.assertTrue(all(r['candidate']['complete_responsibility_hit'] for r in scored))
        self.assertEqual(6, len(quality['unscored_supported_cases']))
        self.assertFalse(quality['checks']['six_domain_coverage'])
        provenance = json.loads((APPROVED / 'provenance.json').read_bytes())
        self.assertFalse(provenance['new_predictions_generated'])
        self.assertFalse(provenance['formal_new_development_code_acceptance'])
        self.assertFalse(provenance['context_labels_used_during_prediction'])

    def fixture(self):
        pending = {'rows': [{'case_id': cid, 'payload_sha256': str(i) * 64}
                           for i, cid in enumerate(DESCRIPTIVE_ANSWERS, 1)]}
        sections = []
        for row in pending['rows']:
            cid, digest = row['case_id'], row['payload_sha256']
            sections.append('\n'.join(['## ' + cid,
                '- Agent核对（非本人确认）：' + digest,
                '- 本人姓名：gaotianpeng', '- 本人独立重算的 payload SHA256：' + digest,
                '- 结论（支持精确 payload／驳回／证据不足）：' + DESCRIPTIVE_ANSWERS[cid],
                '- 参与及排名声明（确认或修订）：确认', '- 限制／修订：未运行Doris']))
        return pending, '\n\n'.join(sections)

    def test_descriptive_personal_confirmation_is_retained_without_requiring_magic_word(self):
        pending, form = self.fixture()
        parsed = parse_personal_response(form, pending, '确认')
        self.assertEqual(5, len(parsed))
        self.assertTrue(all(not row['agent_note_used_as_approval'] for row in parsed.values()))
        self.assertTrue(all(row['limitations_or_changes'] == '未运行Doris' for row in parsed.values()))

    def test_agent_hash_and_bare_user_confirmation_do_not_replace_missing_personal_fields(self):
        pending, form = self.fixture()
        for bad in (form.replace('- 本人姓名：gaotianpeng', '- 本人姓名：', 1),
                    form.replace('- 本人独立重算的 payload SHA256：' + '1' * 64,
                                 '- 本人独立重算的 payload SHA256：', 1),
                    form.replace(DESCRIPTIVE_ANSWERS[pending['rows'][0]['case_id']], '', 1),
                    form.replace('参与及排名声明（确认或修订）：确认', '参与及排名声明（确认或修订）：待确认', 1)):
            with self.assertRaises(ValueError):
                parse_personal_response(bad, pending, '确认')
        with self.assertRaises(ValueError):
            parse_personal_response(form, pending, '')

    def test_hash_drift_rejection_and_duplicate_or_incomplete_cases_fail_closed(self):
        pending, form = self.fixture()
        for bad in (form.replace('1' * 64, '0' * 64), form + '\n\n' + form,
                    form.rsplit('\n\n', 1)[0], form.replace('职责与 companion 未变', '驳回职责草案', 1)):
            with self.assertRaises(ValueError):
                parse_personal_response(bad, pending, '确认')
