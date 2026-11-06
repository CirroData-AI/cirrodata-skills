import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.operators.archive_v018_business_development import diagnose, verify_inventory


class BusinessArchiveTest(unittest.TestCase):
    def test_exact_inventory_rejects_extra_member_and_byte_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            member = root / 'report.json'
            member.write_bytes(b'{}')
            (root / 'inventory.json').write_text(json.dumps({'files': [{'path': member.name,
                'size_bytes': 2, 'sha256': hashlib.sha256(b'{}').hexdigest()}]}))
            self.assertEqual(1, verify_inventory(root))
            member.write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError, 'digest'):
                verify_inventory(root)
            member.write_bytes(b'{}')
            (root / 'unexpected').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'members'):
                verify_inventory(root)

    def test_companion_is_necessary_and_new_context_needs_classification(self):
        label = {'responsibility_groups': [{'required_files': ['engine/A.java'],
            'required_companions': ['wire/B.java'], 'read_only_context': []}],
            'unrelated_paths': [], 'relevant_context_paths': []}
        report = {'files': [{'path': 'engine/A.java', 'kind': 'source'},
            {'path': 'new/C.java', 'kind': 'source'}]}
        result = diagnose(report, label)
        self.assertFalse(result['complete_necessary_group_in_top5_parent_proxies'])
        self.assertEqual(['wire/B.java'], result['necessary_paths_missing'])
        self.assertEqual(['new/C.java'], result['new_context_needing_classification'])
        self.assertIsNone(result['unrelated_context_rate'])
        report['files'].append({'path': 'wire/B.java', 'kind': 'source'})
        self.assertTrue(diagnose(report, label)['complete_necessary_group_in_top5_parent_proxies'])
