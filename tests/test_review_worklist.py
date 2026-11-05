import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.review_worklist import prepare_worklist


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
PREDICTIONS = ROOT / 'evaluation/evidence/0.18.0/clean-758b02e-v1/investigation'
SUMMARY = 'review-submissions/2026-11-04-summary-v4.json'
MANIFEST = 'review-requests/2026-11-04-structured-roles/prediction-context-manifest.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ReviewWorklistTest(unittest.TestCase):
    def prepare(self, packet=PACKET, predictions=PREDICTIONS):
        return prepare_worklist(packet, packet / SUMMARY, sha(packet / SUMMARY), predictions,
                                packet / MANIFEST, sha(packet / MANIFEST))

    def fixture(self, root):
        packet, predictions = root / 'packet', root / 'predictions'
        shutil.copytree(PACKET, packet)
        predictions.mkdir()
        for ref in json.loads((packet / MANIFEST).read_bytes())['reports'].values():
            for item in (ref, ref['contract'], ref['input']):
                target = predictions / item['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(PREDICTIONS / item['path'], target)
        return packet, predictions

    def test_actual_reviews_are_rank_blind_unapproved_work_not_metric_success(self):
        report = self.prepare()
        saved = PACKET / 'review-requests/2026-11-04-structured-roles/worklist.json'
        self.assertEqual(json.loads(saved.read_bytes()), report)
        self.assertEqual(17, report['total_attempts'])
        self.assertEqual(11, report['independent_responses'])
        self.assertEqual(9, report['structured_reviews_required'])
        self.assertFalse(report['quality_metrics_calculated'])
        self.assertIsNone(report['responsibility_recall'])
        self.assertEqual([], report['allowed_files'])
        self.assertEqual([], report['required_tests'])
        self.assertFalse(report['automatic_mutation_authorized'] or report['prediction_input'])
        for case in report['cases']:
            self.assertFalse(case['citation_is_role_approval'])
            context = case['unclassified_context']
            self.assertEqual(sorted(c['path'] for c in context), [c['path'] for c in context])
            self.assertTrue(all(c['classification'] == 'unreviewed' for c in context))
            template = case['structured_label_template']
            if template:
                for field in ('responsibility_groups', 'relevant_context_paths', 'unrelated_paths',
                              'source_blobs', 'human_approval'):
                    self.assertIsNone(template[field])

    def test_participant_and_inapplicable_cases_remain_in_attempt_inventory(self):
        report = self.prepare()
        participant = [c for c in report['cases'] if c['consumption_status'] == 'participant_response']
        unsupported = [c for c in report['cases'] if c['consumption_status'] == 'baseline_not_applicable']
        self.assertEqual(6, len(participant))
        self.assertEqual(2, len(unsupported))
        self.assertTrue(all(c['structured_label_template'] is None for c in participant + unsupported))
        self.assertIn('issue-51008-distribution-column-length', {c['case_id'] for c in participant})
        self.assertIn('issue-51188-mysql-local-infile', {c['case_id'] for c in participant})

    def test_report_hash_drift_is_not_accepted_as_a_new_frozen_prediction(self):
        with tempfile.TemporaryDirectory() as directory:
            packet, predictions = self.fixture(Path(directory))
            ref = next(iter(json.loads((packet / MANIFEST).read_bytes())['reports'].values()))
            path = predictions / ref['path']
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                self.prepare(packet, predictions)

    def test_truncating_inventory_to_successes_or_relabeling_cases_is_rejected(self):
        for mutation in ('missing', 'unknown', 'schema'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                packet, predictions = self.fixture(Path(directory))
                path = packet / MANIFEST
                data = json.loads(path.read_bytes())
                if mutation == 'missing':
                    data['reports'].pop('development-69490-41-v1')
                elif mutation == 'unknown':
                    data['reports']['unknown'] = copy.deepcopy(next(iter(data['reports'].values())))
                else:
                    data['format'] = 'unbound-debug'
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    self.prepare(packet, predictions)

    def test_even_rehashed_predictions_cannot_change_input_authority_or_blob_identity(self):
        for mutation in ('input', 'baseline', 'mode', 'permission', 'editable', 'blob', 'duplicate', 'path'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                packet, predictions = self.fixture(Path(directory))
                manifest = json.loads((packet / MANIFEST).read_bytes())
                ref = next(iter(manifest['reports'].values()))
                path = predictions / ref['path']
                data = json.loads(path.read_bytes())
                if mutation == 'input':
                    data['input_sha256'] = '0' * 64
                elif mutation == 'baseline':
                    data['baseline_commit'] = '0' * 40
                elif mutation == 'mode':
                    data['mode'] = 'patch_allowed'
                elif mutation == 'permission':
                    data['required_tests'] = ['invented-test']
                elif mutation == 'editable':
                    data['files'][0]['editable'] = True
                elif mutation == 'blob':
                    data['files'][0]['blob_id'] = 'missing'
                elif mutation == 'duplicate':
                    data['files'].append(copy.deepcopy(data['files'][0]))
                else:
                    data['files'][0]['path'] = '../outside.cpp'
                path.write_text(json.dumps(data))
                ref['sha256'] = sha(path)
                (packet / MANIFEST).write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    self.prepare(packet, predictions)

    def test_external_or_symlink_report_material_is_rejected(self):
        for mutation in ('escape', 'symlink'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                packet, predictions = self.fixture(root)
                path = packet / MANIFEST
                data = json.loads(path.read_bytes())
                ref = next(iter(data['reports'].values()))
                target = predictions / ref['path']
                outside = root / 'outside.json'
                outside.write_bytes(target.read_bytes())
                if mutation == 'escape':
                    ref['path'] = '../outside.json'
                else:
                    target.unlink()
                    target.symlink_to(outside)
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    self.prepare(packet, predictions)

    def test_contract_and_raw_input_are_distinct_and_both_verified_without_old_absolute_paths(self):
        for mutation in ('contract', 'raw_input', 'evidence', 'run', 'policy'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                packet, predictions = self.fixture(Path(directory))
                manifest_path = packet / MANIFEST
                manifest = json.loads(manifest_path.read_bytes())
                ref = next(iter(manifest['reports'].values()))
                target = predictions / ref['contract']['path']
                if mutation == 'contract':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif mutation == 'raw_input':
                    raw = predictions / ref['input']['path']
                    raw.write_bytes(raw.read_bytes() + b'\n')
                    ref['input']['sha256'] = sha(raw)
                else:
                    contract = json.loads(target.read_bytes())
                    if mutation == 'evidence':
                        contract['evidence'][0]['sha256'] = '0' * 64
                    elif mutation == 'run':
                        contract['run_id'] = 'different-run'
                    else:
                        contract['source_policy']['historical_fix_used'] = True
                    target.write_text(json.dumps(contract))
                    ref['contract']['sha256'] = sha(target)
                manifest_path.write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    self.prepare(packet, predictions)


if __name__ == '__main__':
    unittest.main()
