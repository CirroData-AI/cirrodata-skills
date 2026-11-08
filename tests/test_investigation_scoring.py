import copy
import json
from pathlib import Path
import unittest

from evaluation.investigation_quality import aggregate, score_arm
from evaluation.investigation_scoring import PROTOCOL_V2, bound_test_evidence, score_separated, validate_protocol


class SeparatedInvestigationScoringTest(unittest.TestCase):
    def label(self):
        return {'responsibility_groups': [{'required_files': ['impl/owner.cpp'],
            'required_companions': ['impl/guard.cpp', 'tests/check.groovy', 'tests/check.out'],
            'read_only_context': []}], 'source_blobs': {p: 'b'*40 for p in
                ['impl/owner.cpp', 'impl/guard.cpp', 'tests/check.groovy', 'tests/check.out']},
            'unrelated_paths': []}

    def arm(self):
        files = [{'path': p, 'kind': 'test' if p.startswith('tests/') else 'source', 'blob_id': 'b'*40}
                 for p in ('tests/check.groovy', 'impl/owner.cpp', 'impl/guard.cpp')]
        files[0]['sql_assertion_evidence'] = [{'tag_unique_in_source': True, 'query_sha256': 'a'*64,
            'golden': {'status': 'bound_static', 'path': 'tests/check.out', 'blob_id': 'b'*40,
                'block_line': 2, 'block_sha256': 'c'*64}}]
        return {'context': files, 'test_evidence': bound_test_evidence(files)}

    def test_all_companions_retained_joint_hit_uses_same_report_and_fixed_top5(self):
        label, arm = self.label(), self.arm()
        before = copy.deepcopy(label)
        actual = score_separated(label, arm, 5)
        self.assertTrue(actual['complete_responsibility_hit'])
        self.assertEqual(['impl'], actual['ranked_groups'])
        self.assertEqual(before, label)
        self.assertFalse(actual['required_test_authority'])
        self.assertFalse(actual['runtime_verified'])
        self.assertEqual('not_evaluated', actual['assertion_coverage'])
        with self.assertRaisesRegex(ValueError, 'explicit scoring protocol'):
            score_arm(label, arm, 5)
        with self.assertRaisesRegex(ValueError, 'top-5'):
            score_separated(label, arm, 6)

    def test_missing_test_or_golden_is_a_joint_miss_not_a_source_miss(self):
        for path in ('tests/check.groovy', 'tests/check.out'):
            arm = self.arm()
            arm['context'] = [i for i in arm['context'] if i['path'] != path]
            arm['test_evidence'] = [i for i in arm['test_evidence'] if i['path'] != path]
            actual = score_separated(self.label(), arm, 5)
            self.assertTrue(actual['source_responsibility_hit'])
            self.assertFalse(actual['necessary_test_evidence_hit'])
            self.assertFalse(actual['complete_responsibility_hit'])

    def test_sixth_source_group_remains_a_miss_with_all_tests_present(self):
        arm = self.arm()
        arm['context'] = [{'path': f'noise{i}/a.cpp', 'kind': 'source', 'blob_id': 'b'*40}
                          for i in range(5)] + arm['context']
        actual = score_separated(self.label(), arm, 5)
        self.assertFalse(actual['complete_responsibility_hit'])
        self.assertTrue(actual['necessary_test_evidence_hit'])
        self.assertEqual(5, len(actual['ranked_groups']))

    def test_cannot_mix_source_and_tests_from_different_alternatives(self):
        label = self.label()
        label['responsibility_groups'].append({'required_files': ['other/a.cpp'],
            'required_companions': ['tests/other.groovy'], 'read_only_context': []})
        arm = self.arm()
        arm['test_evidence'] = []
        arm['context'] = [i for i in arm['context'] if i['kind'] == 'source']
        arm['context'].append({'path': 'tests/other.groovy', 'kind': 'test', 'blob_id': 'b'*40})
        self.assertFalse(score_separated(label, arm, 5)['complete_responsibility_hit'])

    def test_wrong_blob_or_test_kind_cannot_supply_necessary_evidence(self):
        arm = self.arm()
        arm['test_evidence'][0]['blob_id'] = 'f'*40
        with self.assertRaisesRegex(ValueError, 'approved blob'):
            score_separated(self.label(), arm, 5)
        arm = self.arm()
        arm['context'][0]['kind'] = 'source'
        with self.assertRaisesRegex(ValueError, 'production source'):
            score_separated(self.label(), arm, 5)

    def test_unbound_or_ambiguous_golden_never_counts_and_malformed_binding_rejected(self):
        files = self.arm()['context']
        for field in ('tag_unique_in_source', 'golden'):
            changed = copy.deepcopy(files)
            if field == 'golden':
                changed[0]['sql_assertion_evidence'][0]['golden']['status'] = 'unavailable'
            else:
                changed[0]['sql_assertion_evidence'][0][field] = False
            self.assertEqual(['tests/check.groovy'], [i['path'] for i in bound_test_evidence(changed)])
        files[0]['sql_assertion_evidence'][0]['golden']['block_sha256'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'exact static'):
            bound_test_evidence(files)

    def test_versioned_policy_cannot_lower_thresholds_or_expand_top5(self):
        root = Path(__file__).resolve().parents[1]
        stored = json.loads((root / 'evaluation/global-investigation-v1/scoring-protocol-v2.json').read_bytes())
        self.assertEqual(PROTOCOL_V2, stored)
        class Reader:
            def read(self, ref):
                return ref
        self.assertEqual(stored, validate_protocol(Reader(), stored))
        for key, value in [('source_top_k', 6), ('frozen_thresholds_sha256', '0'*64)]:
            changed = copy.deepcopy(stored)
            changed[key] = value
            with self.assertRaisesRegex(ValueError, 'exact versioned'):
                validate_protocol(Reader(), changed)

    def test_joint_metric_stays_strict_while_components_are_visible(self):
        hit = score_separated(self.label(), self.arm(), 5)
        arm = self.arm()
        arm['test_evidence'] = []
        arm['context'] = [i for i in arm['context'] if i['kind'] == 'source']
        miss = score_separated(self.label(), arm, 5)
        actual = aggregate([{'baseline': miss, 'candidate': hit}, {'baseline': miss, 'candidate': miss}])
        self.assertEqual(0.5, actual['candidate']['responsibility_group_recall'])
        self.assertEqual(1.0, actual['candidate']['source_responsibility_recall'])
        self.assertEqual(0.5, actual['candidate']['necessary_test_evidence_recall'])
