import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.investigation_readiness import git
from evaluation.review_consumption import consume_reviews, payload_digest, validate_structured_label
from tests import test_localization_investigation as fixtures


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
SUMMARY = 'review-submissions/2026-11-04-summary-v4.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ReviewConsumptionTest(unittest.TestCase):
    def snapshot(self, root):
        target = root / 'packet'
        shutil.copytree(PACKET, target)
        return target, target / SUMMARY

    def test_current_independent_supports_do_not_become_necessary_file_or_unrelated_labels(self):
        report = consume_reviews(PACKET, PACKET / SUMMARY, sha(PACKET / SUMMARY))
        self.assertEqual(11, report['independent_responses'])
        self.assertEqual(9, report['independent_supports'])
        self.assertEqual(0, report['structured_labels_verified'])
        states = [row['consumption_status'] for row in report['cases']]
        self.assertEqual(9, states.count('structured_label_required'))
        self.assertEqual(6, states.count('participant_response'))
        self.assertEqual(2, states.count('baseline_not_applicable'))
        self.assertTrue(all(row['structured_label'] is None for row in report['cases']))
        self.assertEqual([], report['allowed_files'])
        self.assertEqual([], report['required_tests'])
        self.assertIsNone(report['responsibility_recall'])
        self.assertFalse(report['prediction_input'] or report['automatic_mutation_authorized'])

    def test_51008_supplement_is_append_only_participant_feedback_not_a_twelfth_independent_review(self):
        summary = PACKET / 'review-submissions/2026-11-05-summary-v5.json'
        data = json.loads(summary.read_bytes())
        report = consume_reviews(PACKET,summary,sha(summary))
        self.assertEqual(11,report['independent_responses'])
        self.assertEqual(9,report['independent_supports'])
        self.assertEqual(0,report['structured_labels_verified'])
        case = next(c for c in report['cases'] if c['case_id']=='issue-51008-distribution-column-length')
        self.assertEqual('participant_response',case['consumption_status'])
        self.assertFalse(case['independent_review'])
        row = next(c for c in data['records'] if c['case_id']==case['case_id'])
        record = json.loads((PACKET/row['record']).read_bytes())
        self.assertIn('参与此例定位',record['verbatim_reply'])
        self.assertEqual(record['supersedes_review_sha256'],sha(PACKET/record['supersedes_review_record']))
        self.assertFalse(report['quality_metrics_calculated'] or report['automatic_mutation_authorized'])

    def test_51188_reconfirmation_retains_participant_status_and_original_receipt(self):
        summary = PACKET / 'review-submissions/2026-11-05-summary-v6.json'
        data = json.loads(summary.read_bytes())
        report = consume_reviews(PACKET, summary, sha(summary))
        self.assertEqual(11, report['independent_responses'])
        self.assertEqual(0, report['structured_labels_verified'])
        case = next(c for c in report['cases'] if c['case_id']=='issue-51188-mysql-local-infile')
        self.assertEqual('participant_response', case['consumption_status'])
        row = next(c for c in data['records'] if c['case_id']==case['case_id'])
        record = json.loads((PACKET / row['record']).read_bytes())
        previous = PACKET / record['supersedes_review_record']
        self.assertEqual(record['supersedes_review_sha256'], sha(previous))
        self.assertEqual(record['verbatim_reply'], json.loads(previous.read_bytes())['verbatim_reply'])
        self.assertTrue(record['participated_in_localization'])
        self.assertFalse(case['independent_review'])
        self.assertFalse(report['quality_metrics_calculated'] or report['automatic_mutation_authorized'])

    def test_forged_independence_or_identity_cannot_override_bound_human_receipts(self):
        for field, value in [('independent_review', True), ('reviewer', 'another-reviewer')]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                packet, summary = self.snapshot(Path(directory))
                data = json.loads(summary.read_bytes())
                data['records'][0][field] = value
                summary.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, 'independence drift|override lacks'):
                    consume_reviews(packet, summary, sha(summary))

    def test_receipt_drift_and_external_paths_fail_closed(self):
        for mutation in ('receipt', 'record', 'escape', 'duplicate_attestation'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                packet, summary = self.snapshot(Path(directory))
                data = json.loads(summary.read_bytes())
                if mutation == 'receipt':
                    target = packet / data['independence_attestation_record']
                    target.write_bytes(target.read_bytes() + b'\n')
                elif mutation == 'record':
                    target = packet / data['records'][0]['record']
                    target.write_bytes(target.read_bytes() + b'\n')
                elif mutation == 'escape':
                    data['records'][0]['record'] = '../outside.json'
                else:
                    ref = {'path': data['independence_attestation_record'],
                           'sha256': data['independence_attestation_sha256']}
                    data['independence_attestations'] = [ref, ref]
                summary.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    consume_reviews(packet, summary, sha(summary))

    def test_structured_inputs_require_paired_hash_and_known_unique_cases(self):
        with tempfile.TemporaryDirectory() as directory:
            packet, summary = self.snapshot(Path(directory))
            labels = packet / 'labels.json'
            labels.write_text(json.dumps({'format': 'investigation-structured-labels/v1',
                                         'summary_sha256': sha(summary), 'cases': [{'case_id': 'unknown'}]}))
            with self.assertRaisesRegex(ValueError, 'path and hash'):
                consume_reviews(packet, summary, sha(summary), structured_path=labels)
            with self.assertRaisesRegex(ValueError, 'unknown or duplicate'):
                consume_reviews(packet, summary, sha(summary), structured_path=labels, structured_sha256=sha(labels))

    def test_multiple_disjoint_receipts_can_be_consumed_without_reapproving_earlier_cases(self):
        with tempfile.TemporaryDirectory() as directory:
            packet, summary = self.snapshot(Path(directory))
            data = json.loads(summary.read_bytes())
            original = json.loads((packet / data['independence_attestation_record']).read_bytes())
            refs = []
            for index, ids in enumerate((original['affected_case_ids'][:5], original['affected_case_ids'][5:])):
                receipt = copy.deepcopy(original)
                receipt['affected_case_ids'] = ids
                path = packet / f'synthetic-receipt-{index}.json'
                path.write_text(json.dumps(receipt))
                refs.append({'path': path.name, 'sha256': sha(path)})
            data['independence_attestations'] = refs
            summary.write_text(json.dumps(data))
            report = consume_reviews(packet, summary, sha(summary))
            self.assertEqual(11, report['independent_responses'])
            self.assertEqual(9, report['independent_supports'])

    def test_a_new_independent_case_response_is_append_only_and_may_be_insufficient(self):
        with tempfile.TemporaryDirectory() as directory:
            packet, summary = self.snapshot(Path(directory))
            previous = packet / 'synthetic-previous-summary.json'
            previous.write_bytes(summary.read_bytes())
            data = json.loads(summary.read_bytes())
            old = copy.deepcopy(data['records'][0])
            new = json.loads((packet / old['record']).read_bytes())
            new.update(reviewer='gaotianpeng', participated_in_localization=False,
                       verbatim_reply='Synthetic fixture: independent evidence-insufficient decision.',
                       decision='evidence_insufficient', independent_review=True,
                       supersedes_review_record=old['record'], supersedes_review_sha256=old['sha256'])
            new_path = packet / 'synthetic-new-case-review.json'
            new_path.write_text(json.dumps(new))
            data['records'][0].update(record=new_path.name, sha256=sha(new_path),
                                     reviewer='gaotianpeng', independent_review=True, decision=new['decision'])
            receipt = json.loads((packet / data['independence_attestation_record']).read_bytes())
            receipt.update(affected_case_ids=[old['case_id']], prior_summary=previous.name,
                           prior_summary_sha256=sha(previous))
            receipt_path = packet / 'synthetic-new-case-receipt.json'
            receipt_path.write_text(json.dumps(receipt))
            data['independence_attestations'] = [
                {'path': data['independence_attestation_record'], 'sha256': data['independence_attestation_sha256']},
                {'path': receipt_path.name, 'sha256': sha(receipt_path)}]
            data.update(supersedes_summary=previous.name, supersedes_summary_sha256=sha(previous))
            summary.write_text(json.dumps(data))
            report = consume_reviews(packet, summary, sha(summary))
            self.assertEqual(12, report['independent_responses'])
            self.assertEqual(9, report['independent_supports'])
            self.assertEqual('evidence_insufficient', report['cases'][0]['consumption_status'])
            self.assertEqual([], report['allowed_files'])
            self.assertFalse(report['quality_metrics_calculated'])

    def label_fixture(self, root):
        _, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'read-only label',
                    {'src/Companion.h': 'int decimal_shift(int);\n'})
        baseline = git(repo, 'rev-parse', 'HEAD').decode().strip()
        case = {'case_id': 'example', 'baseline_commit': baseline, 'input_sha256': 'a' * 64}
        label = {**case, 'responsibility_groups': [{'required_files': ['src/Decimal.cpp'],
                  'required_companions': ['src/Companion.h'], 'read_only_context': ['src/CheckInputType.java']}],
                 'relevant_context_paths': ['src/CheckInputType.java'], 'unrelated_paths': ['src/Noise.cpp'],
                 'source_blobs': {path: git(repo, 'rev-parse', baseline + ':' + path).decode().strip()
                                  for path in ('src/Decimal.cpp', 'src/Companion.h',
                                               'src/CheckInputType.java', 'src/Noise.cpp')}}
        self.approve(label)
        return repo, case, label

    def approve(self, label):
        payload = {k: v for k, v in label.items() if k != 'human_approval'}
        label['human_approval'] = {'reviewer': 'reviewer', 'independence_attested': True,
                                  'source': 'explicit_human_response', 'approved_payload_sha256': payload_digest(payload)}

    def test_explicit_labels_keep_companions_read_only_and_unrelated_roles_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, case, label = self.label_fixture(Path(directory))
            result = validate_structured_label(label, case, 'reviewer', {case['baseline_commit']: repo})
            self.assertEqual(['src/Companion.h'], result['responsibility_groups'][0]['required_companions'])
            self.assertNotIn('src/CheckInputType.java', result['responsibility_groups'][0]['required_files'])
            self.assertEqual(['src/Noise.cpp'], result['unrelated_paths'])
            self.assertNotIn('allowed_files', result)
            self.assertEqual(b'', git(repo, 'status', '--porcelain'))

    def test_scope_role_path_and_blob_errors_are_rejected_even_with_a_matching_payload_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, case, original = self.label_fixture(Path(directory))
            for mutation in ('unsafe', 'overlap', 'blob', 'missing_companion_binding', 'duplicate', 'unapproved'):
                with self.subTest(mutation=mutation):
                    label = copy.deepcopy(original)
                    if mutation == 'unsafe':
                        label['responsibility_groups'][0]['required_files'] = ['../outside.cpp']
                    elif mutation == 'overlap':
                        label['unrelated_paths'].append('src/Decimal.cpp')
                    elif mutation == 'blob':
                        label['source_blobs']['src/Decimal.cpp'] = '0' * 40
                    elif mutation == 'missing_companion_binding':
                        del label['source_blobs']['src/Companion.h']
                    elif mutation == 'duplicate':
                        label['responsibility_groups'].append(copy.deepcopy(label['responsibility_groups'][0]))
                    self.approve(label)
                    if mutation == 'unapproved':
                        label['human_approval']['approved_payload_sha256'] = '0' * 64
                    with self.assertRaises(ValueError):
                        validate_structured_label(label, case, 'reviewer', {case['baseline_commit']: repo})

    def test_structured_labels_require_exact_clean_source_and_matching_reviewer(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, case, label = self.label_fixture(Path(directory))
            with self.assertRaises(ValueError):
                validate_structured_label(label, case, 'other', {case['baseline_commit']: repo})
            with self.assertRaises(ValueError):
                validate_structured_label(label, case, 'reviewer', {})
            (repo / 'untracked.txt').write_text('dirty')
            with self.assertRaisesRegex(ValueError, 'not clean'):
                validate_structured_label(label, case, 'reviewer', {case['baseline_commit']: repo})
