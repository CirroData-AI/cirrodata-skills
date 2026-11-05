import copy
import hashlib
import json
from pathlib import Path
import unittest

from evaluation.investigation_quality import classify_context, score_arm
from evaluation.review_role_normalization import normalize_context_payload


class ReviewRoleNormalizationTest(unittest.TestCase):
    def fixture(self):
        return {'case_id': 'fixture', 'baseline_commit': '1'*40, 'input_sha256': '2'*64,
            'responsibility_groups': [{'required_files': ['src/root.cc'],
                'required_companions': ['src/bridge.cc'], 'read_only_context': ['src/read.cc']}],
            'relevant_context_paths': ['src/root.cc', 'src/bridge.cc', 'src/read.cc', 'src/extra.cc'],
            'unrelated_paths': ['src/unrelated.cc'],
            'source_blobs': {p: '3'*40 for p in
                ['src/root.cc', 'src/bridge.cc', 'src/read.cc', 'src/extra.cc', 'src/unrelated.cc']}}

    def test_normalization_is_pure_idempotent_and_preserves_roles_and_relevance_union(self):
        original = self.fixture()
        saved = copy.deepcopy(original)
        normalized, receipt = normalize_context_payload(original)
        self.assertEqual(saved, original)
        self.assertEqual(['src/extra.cc'], normalized['relevant_context_paths'])
        self.assertEqual(original['responsibility_groups'], normalized['responsibility_groups'])
        self.assertEqual(original['source_blobs'], normalized['source_blobs'])
        self.assertEqual(original['unrelated_paths'], normalized['unrelated_paths'])
        self.assertEqual(['src/root.cc'], receipt['removed_required_duplicates'])
        self.assertEqual(['src/bridge.cc'], receipt['removed_companion_duplicates'])
        self.assertEqual(['src/read.cc'], receipt['removed_read_only_duplicates'])
        self.assertFalse(receipt['human_approved'] or receipt['automatic_mutation_authorized'])
        again, second = normalize_context_payload(normalized)
        self.assertEqual(normalized, again)
        self.assertEqual(second['old_payload_sha256'], second['new_payload_sha256'])

    def test_read_only_and_extra_context_never_satisfy_necessary_roles(self):
        label = self.fixture()
        normalized, _ = normalize_context_payload(label)
        only_context = {'context': [{'path': p, 'kind': 'source', 'blob_id': '3'*40}
                                   for p in ('src/read.cc', 'src/extra.cc')]}
        pair = {'baseline': only_context, 'candidate': only_context}
        self.assertEqual(set(), classify_context(label, pair))
        self.assertEqual(set(), classify_context(normalized, pair))
        before, after = score_arm(label, only_context, 5), score_arm(normalized, only_context, 5)
        self.assertEqual(before, after)
        self.assertFalse(before['complete_responsibility_hit'])
        self.assertEqual(0.0, before['necessary_path_recall'])

    def test_semantic_conflicts_missing_bindings_and_approval_are_not_silently_repaired(self):
        for kind in ('conflicting_role', 'unrelated', 'missing_blob', 'approval'):
            with self.subTest(kind=kind):
                value = self.fixture()
                if kind == 'conflicting_role':
                    value['responsibility_groups'][0]['read_only_context'].append('src/root.cc')
                elif kind == 'unrelated':
                    value['unrelated_paths'].append('src/read.cc')
                elif kind == 'missing_blob':
                    del value['source_blobs']['src/root.cc']
                else:
                    value['human_approval'] = {'reviewer': 'not-authorized'}
                with self.assertRaises(ValueError):
                    normalize_context_payload(value)

    def test_actual_v1_required_roles_are_already_disjoint_and_v2_preserves_all_sources(self):
        sub = Path(__file__).resolve().parents[1]/'evaluation/global-investigation-labels-v4/review-submissions'
        raw = (sub/'2026-11-05-source-roles-pending-v1.json').read_bytes()
        self.assertEqual('3cc69c46281f96c35156792d24a0af1ed8eba6e4d643592b1a708dd1fb091c49',
                         hashlib.sha256(raw).hexdigest())
        old = json.loads(raw)
        new = json.loads((sub/'2026-11-05-source-roles-pending-v2.json').read_bytes())
        self.assertEqual(6, len(new['rows']))
        for before, after in zip(old['rows'], new['rows']):
            normalized, receipt = normalize_context_payload(before['payload'])
            self.assertEqual([], receipt['removed_required_duplicates'])
            self.assertEqual([], receipt['removed_companion_duplicates'])
            self.assertEqual(normalized, after['payload'])
            self.assertEqual(receipt, after['context_normalization'])
            self.assertEqual(receipt['new_payload_sha256'], after['payload_sha256'])
            self.assertIsNone(after['human_approval'])
        self.assertFalse(new['human_approved'] or new['quality_metrics_calculated'])
        self.assertEqual([], new['allowed_files'])
        self.assertEqual([], new['required_tests'])


if __name__ == '__main__':
    unittest.main()
