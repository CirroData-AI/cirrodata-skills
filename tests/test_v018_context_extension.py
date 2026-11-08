"""Context additions require a new exact approval, never the old source signature."""
import copy
import unittest

from evaluation.operators.prepare_v018_context_extension import extend_label, parse_response
from evaluation.review_consumption import payload_digest


def label():
    value = {'case_id': 'case-one', 'baseline_commit': 'a' * 40, 'input_sha256': 'b' * 64,
             'responsibility_groups': [{'required_files': ['src/required.cpp'],
                 'required_companions': ['src/companion.h'], 'read_only_context': []}],
             'relevant_context_paths': [], 'unrelated_paths': [],
             'source_blobs': {'src/required.cpp': 'c' * 40, 'src/companion.h': 'd' * 40}}
    value['human_approval'] = {'approved_payload_sha256': payload_digest(value)}
    return value


class ContextExtensionTest(unittest.TestCase):
    def test_classification_extends_context_without_promoting_necessary_roles(self):
        old = label()
        before = copy.deepcopy(old)
        rows = [{'path': path, 'blob_id': 'e' * 40, 'classification': category}
                for path, category in [('src/read.cpp', 'read_only_context'),
                                       ('test/context.sql', 'relevant_context'), ('src/noise.cpp', 'unrelated')]]
        payload = extend_label(old, rows)
        self.assertEqual(before, old)
        self.assertNotIn('human_approval', payload)
        self.assertNotEqual(old['human_approval']['approved_payload_sha256'], payload_digest(payload))
        group = payload['responsibility_groups'][0]
        self.assertEqual(['src/required.cpp'], group['required_files'])
        self.assertEqual(['src/companion.h'], group['required_companions'])
        self.assertEqual(['src/read.cpp'], group['read_only_context'])
        self.assertEqual(['test/context.sql'], payload['relevant_context_paths'])
        self.assertEqual(['src/noise.cpp'], payload['unrelated_paths'])

    def test_conflicting_old_paths_unknown_classes_and_duplicate_additions_refused(self):
        row = {'path': 'src/required.cpp', 'blob_id': 'e' * 40, 'classification': 'unrelated'}
        with self.assertRaises(ValueError):
            extend_label(label(), [row])
        row['path'] = 'src/new.cpp'
        row['classification'] = 'required_file'
        with self.assertRaises(ValueError):
            extend_label(label(), [row])
        row['classification'] = 'unrelated'
        with self.assertRaises(ValueError):
            extend_label(label(), [row, row])

    def test_old_payload_drift_and_alternative_read_only_placement_refused(self):
        old = label()
        old['relevant_context_paths'].append('src/unbound.cpp')
        with self.assertRaises(ValueError):
            extend_label(old, [])
        old = label()
        old['responsibility_groups'].append(copy.deepcopy(old['responsibility_groups'][0]))
        old['human_approval']['approved_payload_sha256'] = payload_digest({k: v for k, v in old.items() if k != 'human_approval'})
        with self.assertRaises(ValueError):
            extend_label(old, [])

    def test_response_requires_exact_frozen_case_path_blob_set_and_old_hash(self):
        old_hash = 'f' * 64
        blob = 'a' * 40
        supplement = {'cases': [{'case_id': 'case-one', 'existing_source_label_approval': {
            'approved_payload_sha256': old_hash}, 'new_classification_rows': [
                {'path': 'src/new.cpp', 'candidate_blob_id': blob}]}]}
        text = '## case-one\n`' + old_hash + '`\n| `src/new.cpp` | `' + blob + '` | 无关 | 同名无关 |\n'
        self.assertEqual('unrelated', parse_response(text, supplement)['case-one'][0]['classification'])
        for bad in (text.replace(blob, 'b' * 40), text.replace('src/new.cpp', 'src/other.cpp'),
                    text.replace(old_hash, '0' * 64), text.replace('无关', '证据不足'),
                    text + text, text.split('| `src/new.cpp`')[0]):
            with self.assertRaises(ValueError):
                parse_response(bad, supplement)
