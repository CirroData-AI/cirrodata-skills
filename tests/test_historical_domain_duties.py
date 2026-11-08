import hashlib
import json
from pathlib import Path
import unittest

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.operators.freeze_v018_domain_duties import method


class HistoricalDomainDutiesTest(unittest.TestCase):
    def packet(self):
        root = Path(__file__).resolve().parents[1] / 'evaluation/evidence/0.18.0/historical-domain-duties-v2'
        return root, json.loads((root / 'domain-duties.json').read_bytes())

    def test_historical_inputs_and_full_git_blobs_remain_exact(self):
        root, data = self.packet()
        self.assertEqual(34, verify_inventory(root))
        self.assertEqual(4, len(data['cases']))
        for case in data['cases']:
            self.assertEqual(case['input_sha256'], hashlib.sha256((root / case['input']).read_bytes()).hexdigest())
            for source in case['sources']:
                raw = (root / source['source']).read_bytes()
                self.assertEqual(source['sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(source['blob_id'], hashlib.sha1(
                    b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())

    def test_supplemental_evidence_cannot_become_truth_runtime_or_new_predictions(self):
        _, data = self.packet()
        self.assertEqual(0, data['quality_cases_added'])
        self.assertEqual(0, data['source_labels_added'])
        self.assertEqual([], data['required_tests'])
        self.assertEqual([], data['allowed_files'])
        self.assertFalse(data['runtime_executed'])
        self.assertFalse(data['release_ready'])
        for case in data['cases']:
            self.assertIsNone(case['new_human_approval'])
            self.assertTrue(case['original_predictions_preserved'])
            self.assertTrue(case['remaining_evidence_gaps'])
        self.assertFalse(data['signed_zero_probe']['runtime_cluster_reproduction'])
        self.assertFalse(data['signed_zero_probe']['unique_fix_side_determined'])

    def test_microprobe_uses_exact_methods_and_preserves_counterevidence(self):
        root, data = self.packet()
        case = next(c for c in data['cases'] if c['case_id'] == 'historical-storage-68715-v1')
        source = next(s for s in case['sources'] if s['path'] == 'be/src/storage/key_coder.h')
        original = (root / source['source']).read_text()
        probe = (root / 'signed-zero-probe.cpp').read_text()
        for name, binding in zip(('encode_float', 'float_to_int_bits', 'sortable_float_bits'),
                                 data['signed_zero_probe']['methods']):
            body, line = method(original, name)
            self.assertIn(body, probe)
            self.assertEqual(line, binding['line'])
            self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), binding['sha256'])
        self.assertIn('Existing FloatOrdering/FloatSpecialValues', '\n'.join(case['analyst_observations']))

    def test_numeric_method_extractor_rejects_absent_ambiguous_or_unclosed_source(self):
        fixture = '    static UnsignedCppType encode_float(T v) { return v; }'
        for text in ('', fixture + '\n' + fixture, fixture[:-1]):
            with self.assertRaises(ValueError):
                method(text, 'encode_float')
