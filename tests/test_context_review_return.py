import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.context_review_return import consume, validate_return, recompute_noise
from evaluation.review_batches import FLAGS


ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/r1-scheduling-fix-20261116'


def write(root, name, value):
    path = root / name
    path.write_text(json.dumps(value, ensure_ascii=False))
    return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


class ContextReviewReturnTest(unittest.TestCase):
    def fixture(self, root):
        request = json.loads((PACKET / 'review-context/request.json').read_text())
        prediction = json.loads((ROOT / request['frozen_prediction']['path']).read_text())
        request['frozen_prediction'] = write(root, 'prediction.json', prediction)
        raw_input = PACKET / 'review-context' / request['input']['path']
        (root / 'input.yaml').write_bytes(raw_input.read_bytes())
        request['input']['path'] = 'input.yaml'
        request_ref = write(root, 'request.json', request)
        comparison = json.loads((PACKET / 'revision-2/comparison.json').read_text())
        subject = next(r for r in comparison['cases'] if r['case_id'] == request['case_id'])
        subject['reports_sha256']['r1_scheduling_fix'] = request['frozen_prediction']['sha256']
        comparison_ref = write(root, 'comparison.json', comparison)
        result = {'format': 'investigation-context-review-return/v1', 'request_sha256': request_ref['sha256'],
            'reviewer': request['reviewer'], 'source': 'explicit_human_response',
            'independence': dict.fromkeys(FLAGS, False), 'reviewed_at_utc': '2026-11-17T00:00:00Z',
            'case_id': request['case_id'], 'baseline_commit': request['baseline_commit'],
            'input_sha256': request['input']['sha256'], 'prediction_commit': request['prediction_commit'],
            'prediction_sha256': request['frozen_prediction']['sha256'],
            'human_response': write(root, 'reply.md', 'Synthetic independent test response.'),
            'items': [{'path': r['path'], 'blob_id': r['blob_id'], 'classification': 'relevant',
                       'reason': 'Synthetic test judgment, not a real review.'} for r in request['items']]}
        return request, request_ref, comparison, comparison_ref, result

    def test_missing_result_stays_unknown_and_does_not_approve_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _, req, _, comp, _ = self.fixture(root)
            result = consume(root, req, comp)
            self.assertIsNone(result['reviewer'])
            self.assertFalse(result['engineering_progress_passed'])
            self.assertEqual(8, result['original_metrics']['r1_scheduling_fix/shared_role_bridge']['unclassified_context_count'])
            self.assertEqual({}, result['context_classifications'])

    def test_relevant_results_resolve_only_five_unknowns_without_changing_hits(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _, req, before, comp, reply = self.fixture(root)
            result = consume(root, req, comp, write(root, 'result.json', reply))
            after = result['original_metrics']['r1_scheduling_fix/shared_role_bridge']
            self.assertEqual((43, 3, 7), (after['known_unrelated'], after['unclassified_context_count'], after['complete_hits']))
            self.assertTrue(result['engineering_progress_passed'])
            self.assertFalse(result['release_ready'] or result['predictions_rerun'])
            self.assertEqual(before, json.loads((root / 'comparison.json').read_text()))
            self.assertFalse(result['responsibility_groups_changed'] or result['test_evidence_changed'])

    def test_unrelated_and_insufficient_results_cannot_pass_noise_gate(self):
        for judgment in ('unrelated', 'insufficient'):
            with self.subTest(judgment=judgment), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                _, req, _, comp, reply = self.fixture(root)
                for row in reply['items']:
                    row['classification'] = judgment
                result = consume(root, req, comp, write(root, 'result.json', reply))
                self.assertFalse(result['engineering_progress_passed'])
                values = result['original_metrics']['r1_scheduling_fix/shared_role_bridge']
                self.assertEqual((48, 3) if judgment == 'unrelated' else (43, 8),
                                 (values['known_unrelated'], values['unclassified_context_count']))

    def test_date_only_utc_return_preserves_precision(self):
        with tempfile.TemporaryDirectory() as d:
            request, req, _, _, result = self.fixture(Path(d))
            result['reviewed_at_utc'] = '2026-11-18'
            self.assertEqual(len(request['items']), len(validate_return(request, req['sha256'], result)))
            for value in ('2026-02-30', '2026-11-18T08:00:00+08:00', '2026-11-18T00:00:00'):
                result['reviewed_at_utc'] = value
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'UTC review'):
                    validate_return(request, req['sha256'], result)

    def test_wrong_identity_blob_scope_or_participation_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            request, req, _, _, result = self.fixture(Path(d))
            for mutation in ('reviewer', 'request', 'commit', 'blob', 'duplicate', 'extra', 'missing',
                             'participation', 'source', 'time', 'reason'):
                reply = copy.deepcopy(result)
                if mutation == 'reviewer': reply['reviewer'] = 'developer'
                elif mutation == 'request': reply['request_sha256'] = '0' * 64
                elif mutation == 'commit': reply['prediction_commit'] = '0' * 40
                elif mutation == 'blob': reply['items'][0]['blob_id'] = '0' * 40
                elif mutation == 'duplicate': reply['items'][1] = reply['items'][0]
                elif mutation == 'extra': reply['items'][0]['path'] = 'other/File.java'
                elif mutation == 'missing': reply['items'].pop()
                elif mutation == 'participation': reply['independence'][FLAGS[0]] = True
                elif mutation == 'source': reply['source'] = 'agent_draft'
                elif mutation == 'time': reply['reviewed_at_utc'] = None
                elif mutation == 'reason': reply['items'][0]['reason'] = ' '
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    validate_return(request, req['sha256'], reply)

    def test_drifted_prediction_and_response_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            _, req, _, comp, reply = self.fixture(root)
            response_ref = write(root, 'result.json', reply)
            (root / 'result.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                consume(root, req, comp, response_ref)
            (root / 'reply.md').write_text('Changed human response')
            response_ref = write(root, 'result.json', reply)
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                consume(root, req, comp, response_ref)
            (root / 'prediction.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash drift'):
                consume(root, req, comp)

    def test_same_context_truth_applies_to_every_arm_where_previously_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            request, _, comparison, _, reply = self.fixture(Path(d))
            subject = next(r for r in comparison['cases'] if r['case_id'] == request['case_id'])
            path = reply['items'][0]['path']
            subject['unknown_context']['d5cadfc0'].append(path)
            judgments = {path: 'unrelated'}
            before = recompute_noise(comparison, request, {})
            after = recompute_noise(comparison, request, judgments)
            for arm in ('d5cadfc0', 'r1_scheduling_fix'):
                a = after['original_metrics'][arm + '/shared_role_bridge']
                b = before['original_metrics'][arm + '/shared_role_bridge']
                self.assertEqual(b['known_unrelated'] + 1, a['known_unrelated'])
                self.assertEqual(b['unclassified_context_count'] - 1, a['unclassified_context_count'])
