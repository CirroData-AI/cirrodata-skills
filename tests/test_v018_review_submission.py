import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
SUMMARY = PACKET / 'review-submissions/2026-11-04-summary.json'


class ReviewSubmissionTest(unittest.TestCase):
    def summary(self):
        return json.loads(SUMMARY.read_bytes())

    def test_submission_is_byte_bound_and_original_request_remains_unapproved(self):
        summary = self.summary()
        source = PACKET / summary['source_submission']
        self.assertEqual('ba967ec841a5637a785780d3889deca37ce3db60b0614eca7aca5f54fbe9f612',
                         hashlib.sha256(source.read_bytes()).hexdigest())
        request = json.loads((PACKET / 'independent-review-request.json').read_bytes())
        self.assertEqual('4e0433e13e8df88b4d738e4d57c50abfe1724d5d2edc21815316d26f2cd1d52f',
                         hashlib.sha256((PACKET / 'review-packet.json').read_bytes()).hexdigest())
        self.assertEqual(request['packet_sha256'], summary['packet_sha256'])
        self.assertFalse(request['approved'] or request['metric_eligible'] or request['independence_attested'])

    def test_all_seventeen_responses_are_covered_without_promoting_labels(self):
        summary = self.summary()
        records = summary['records']
        request = json.loads((PACKET / 'independent-review-request.json').read_bytes())
        self.assertEqual(17, len(records))
        self.assertEqual(set(request['required_case_ids']), {r['case_id'] for r in records})
        self.assertEqual(15, sum(r['decision'] == 'supports_responsibility_draft' for r in records))
        self.assertEqual(2, sum(r['decision'] == 'baseline_not_applicable' for r in records))
        self.assertEqual(0, summary['independent_approved_labels'])
        self.assertIsNone(summary['responsibility_recall'])
        self.assertIsNone(summary['unrelated_context_fraction'])
        for flag in ('metrics_calculated', 'predictions_rewritten', 'labels_promoted',
                     'approval_authorizes_editing', 'approval_authorizes_release'):
            self.assertFalse(summary[flag])
        for row in records:
            path = PACKET / row['record']
            self.assertEqual(row['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
            value = json.loads(path.read_bytes())
            self.assertEqual(row['case_id'], value['case_id'])
            self.assertEqual(row['decision'], value['decision'])
            self.assertFalse(value['independent_review'] or value['metric_eligible'])
            self.assertFalse(value['root_cause_confirmed'] or value['runtime_verified'])
            self.assertFalse(value['approval_authorizes_editing'] or value['approval_authorizes_release'])

    def test_new_rows_keep_verbatim_nonparticipation_and_nonindependence_separate(self):
        summary = self.summary()
        source = (PACKET / summary['source_submission']).read_text()
        new = [r for r in summary['records'] if '2026-11-04' in r['record']]
        self.assertEqual(11, len(new))
        for row in new:
            value = json.loads((PACKET / row['record']).read_bytes())
            self.assertIn(value['verbatim_reply'], source)
            self.assertIn('未参与定位，非独立审查，不计入独立指标', value['verbatim_reply'])
            self.assertFalse(value['participated_in_localization'])
            self.assertFalse(value['independent_review'])
            self.assertEqual('reviewer_explicitly_declared_non_independent', value['independence_basis'])
            self.assertEqual(summary['source_submission_sha256'], value['source_submission_sha256'])

    def test_inapplicable_cases_are_not_reclassified_as_successful_repairs(self):
        summary = self.summary()
        excluded = {r['case_id'] for r in summary['records'] if r['decision'] == 'baseline_not_applicable'}
        self.assertEqual({'development-69490-41-v1', 'community-55729-v1'}, excluded)
        semantics = json.loads((PACKET / 'review-decisions/68716-kingstar158-2026-11-04.json').read_bytes())
        self.assertIn('产品层面需要再讨论最终函数行为', semantics['verbatim_reply'])
        self.assertFalse(semantics['root_cause_confirmed'] or semantics['approval_authorizes_editing'])

    def test_template_correction_is_append_only_and_neither_rejects_nor_autoapproves_independence(self):
        previous = self.summary()
        updated = json.loads((PACKET / 'review-submissions/2026-11-04-summary-v2.json').read_bytes())
        correction = json.loads((PACKET / updated['correction_record']).read_bytes())
        self.assertEqual('延用了模版', correction['verbatim_reply'])
        self.assertEqual(hashlib.sha256(SUMMARY.read_bytes()).hexdigest(), updated['supersedes_summary_sha256'])
        self.assertEqual(updated['supersedes_summary_sha256'], correction['prior_summary_sha256'])
        self.assertEqual(11, len(correction['affected_case_ids']))
        self.assertEqual(11, updated['independence_pending_case_count'])
        self.assertEqual(6, updated['confirmed_non_independent_case_count'])
        self.assertEqual([r['record'] for r in previous['records']], [r['record'] for r in updated['records']])
        self.assertEqual([r['sha256'] for r in previous['records']], [r['sha256'] for r in updated['records']])
        for row in updated['records']:
            if row['case_id'] in correction['affected_case_ids']:
                self.assertIsNone(row['independent_review'])
                self.assertEqual('pending_actual_review_process_confirmation', row['independence_status'])
            else:
                self.assertIs(row['independent_review'], False)
            self.assertFalse(row['metric_eligible'])
        self.assertIsNone(updated['responsibility_recall'])
        self.assertIsNone(updated['unrelated_context_fraction'])
        self.assertFalse(updated['labels_promoted'] or updated['metrics_calculated'])

    def test_reviewer_identity_correction_applies_only_to_eleven_new_rows(self):
        prior_path = PACKET / 'review-submissions/2026-11-04-summary-v2.json'
        prior = json.loads(prior_path.read_bytes())
        current = json.loads((PACKET / 'review-submissions/2026-11-04-summary-v3.json').read_bytes())
        correction_path = PACKET / current['attribution_correction_record']
        correction = json.loads(correction_path.read_bytes())
        self.assertEqual(hashlib.sha256(prior_path.read_bytes()).hexdigest(), current['supersedes_summary_sha256'])
        self.assertEqual(hashlib.sha256(correction_path.read_bytes()).hexdigest(), current['attribution_correction_sha256'])
        self.assertEqual(current['supersedes_summary_sha256'], correction['prior_summary_sha256'])
        self.assertEqual('gaotianpeng', correction['corrected_reviewer'])
        self.assertEqual(11, len(correction['affected_case_ids']))
        self.assertEqual([r['sha256'] for r in prior['records']], [r['sha256'] for r in current['records']])
        self.assertEqual({'kingstar158', 'gaotianpeng'}, set(current['reviewers']))
        for row in current['records']:
            if row['case_id'] in correction['affected_case_ids']:
                self.assertEqual('gaotianpeng', row['reviewer'])
                self.assertIsNone(row['independent_review'])
            else:
                self.assertEqual('kingstar158', row['reviewer'])
                self.assertIs(row['independent_review'], False)
            self.assertFalse(row['metric_eligible'])
        self.assertFalse(correction['independence_attested'] or correction['decisions_changed'])
        self.assertFalse(current['metrics_calculated'] or current['labels_promoted'])

    def test_explicit_independence_confirmation_accepts_nine_drafts_and_two_inapplicable_decisions(self):
        prior_path = PACKET / 'review-submissions/2026-11-04-summary-v3.json'
        current = json.loads((PACKET / 'review-submissions/2026-11-04-summary-v4.json').read_bytes())
        attestation_path = PACKET / current['independence_attestation_record']
        attestation = json.loads(attestation_path.read_bytes())
        self.assertEqual(hashlib.sha256(prior_path.read_bytes()).hexdigest(), current['supersedes_summary_sha256'])
        self.assertEqual(hashlib.sha256(attestation_path.read_bytes()).hexdigest(), current['independence_attestation_sha256'])
        self.assertEqual(current['supersedes_summary_sha256'], attestation['prior_summary_sha256'])
        self.assertEqual('确认', attestation['verbatim_reply'])
        self.assertEqual('gaotianpeng', attestation['reviewer'])
        self.assertTrue(attestation['independence_attested'])
        self.assertFalse(attestation['participated_in_localization'] or attestation['participated_in_rule_changes'])
        self.assertFalse(attestation['prediction_rankings_viewed_before_conclusion'])
        self.assertEqual(11, sum(r['independent_review'] for r in current['records']))
        self.assertEqual(9, sum(r['responsibility_draft_independently_approved'] for r in current['records']))
        self.assertEqual(2, sum(r['baseline_inapplicability_independently_reviewed'] for r in current['records']))
        for row in current['records']:
            self.assertEqual(row['reviewer'] == 'gaotianpeng', row['independent_review'])
            self.assertFalse(row['metric_eligible'])
        self.assertFalse(current['metrics_calculated'] or current['approval_authorizes_editing'] or current['approval_authorizes_release'])

    def test_independent_subset_does_not_pass_frozen_case_or_domain_prerequisites(self):
        check = json.loads((PACKET / 'review-submissions/2026-11-04-prerequisites.json').read_bytes())
        thresholds = ROOT / check['thresholds']
        self.assertEqual(hashlib.sha256(thresholds.read_bytes()).hexdigest(), check['thresholds_sha256'])
        self.assertEqual(12, json.loads(thresholds.read_bytes())['prerequisites']['reviewed_real_cases_min'])
        self.assertEqual(11, check['independently_reviewed_responses'])
        self.assertFalse(check['minimum_case_count_met'])
        self.assertEqual([2, 2, 1, 2, 1, 1], [len(d['supported_responsibility_case_ids']) for d in check['domains']])
        self.assertEqual(2, sum(len(d['baseline_not_applicable_case_ids']) for d in check['domains']))
        self.assertTrue(all(not d['qualified'] for d in check['domains']))
        self.assertEqual(6, len(check['participant_only_case_ids']))
        self.assertIsNone(check['responsibility_recall'])
        self.assertIsNone(check['unrelated_context_fraction'])
        self.assertFalse(check['metrics_calculated'] or check['held_out_claim'])
