import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.operators.audit_v018_review_provenance import input_facts, portable_read
from evaluation.operators.build_v018_consolidated_review import arm_availability
from evaluation.operators.prepare_v018_consolidated_payloads import review_contract_facts


class ReviewProvenanceTest(unittest.TestCase):
    def test_blocked_report_does_not_invalidate_existing_contract(self):
        value = arm_availability({'outcome': 'blocked', 'contract': {'sha256': 'bound'}, 'report': None})
        self.assertFalse(value['old_contract_unavailable_preserved'])
        self.assertTrue(value['old_report_unavailable_preserved'])
        self.assertEqual('blocked', value['old_arm_outcome'])

    def test_report_does_not_reconstruct_unavailable_contract(self):
        value = arm_availability({'outcome': 'unavailable', 'contract': None, 'report': {'sha256': 'bound'}})
        self.assertTrue(value['old_contract_unavailable_preserved'])
        self.assertFalse(value['old_report_unavailable_preserved'])

    def test_portable_material_requires_exact_path_digest_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / 'blob'
            file.write_bytes(b'exact source')
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            binding = {'original_relative_path': 'old/location', 'sha256': digest,
                       'archive_path': 'blob', 'size_bytes': 12}
            reference = {'path': 'old/location', 'sha256': digest}
            self.assertEqual(file, portable_read(root, [binding, binding], reference))
            with self.assertRaisesRegex(ValueError, 'missing'):
                portable_read(root, [binding], {**reference, 'path': 'another/location'})
            file.write_bytes(b'drift source')
            with self.assertRaisesRegex(ValueError, 'drift'):
                portable_read(root, [binding], reference)

    def test_portable_material_rejects_escape_and_ambiguous_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            binding = {'original_relative_path': 'a', 'sha256': 'sha',
                       'archive_path': '../outside', 'size_bytes': 0}
            reference = {'path': 'a', 'sha256': 'sha'}
            with self.assertRaisesRegex(ValueError, 'escapes'):
                portable_read(Path(tmp), [binding], reference)
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                portable_read(Path(tmp), [binding, {**binding, 'archive_path': 'another'}], reference)

    def test_missing_label_receipt_does_not_become_false_or_autonomous(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'input'
            file.write_text('original behavior only')
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            contract = {'query': 'MOD returns wrong result', 'evidence': [{'sha256': digest}],
                        'source_policy': {'historical_fix_used': False}}
            result = {'input_sha256': digest, 'outcome': 'report_produced'}
            value = input_facts(file, contract, result, {})
            self.assertIsNone(value['labels_consumed_receipt'])
            self.assertIsNone(value['assistance'])
            self.assertIsNone(value['human_approval'])
            self.assertEqual([], value['query_source_path_mentions'])
            self.assertFalse(input_facts(file, contract, {**result, 'labels_consumed': False}, {})[
                'labels_consumed_receipt'])
            with self.assertRaisesRegex(ValueError, 'contract/frozen'):
                input_facts(file, {**contract, 'evidence': []}, result, {})
            with self.assertRaisesRegex(ValueError, 'result/frozen'):
                input_facts(file, contract, {**result, 'input_sha256': 'other'}, {})

    def test_missing_contract_retains_unknown_query_and_source_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'input'
            file.write_text('{}')
            result = {'input_sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'outcome': 'unavailable'}
            value = input_facts(file, None, result, {})
            self.assertIsNone(value['query'])
            self.assertIsNone(value['source_policy'])
            self.assertIsNone(value['assistance'])
            missing_result = input_facts(file, None, None, {}, 'unavailable')
            self.assertFalse(missing_result['result_receipt_present'])
            self.assertEqual('unavailable', missing_result['result_outcome'])

    def test_normalizer_consumes_bound_contract_facts_not_old_report_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            packet = root / 'evaluation/labels/review-requests/packet'
            packet.mkdir(parents=True)
            (packet / 'inventory.json').write_text('{}')
            contract = root / 'contract.json'
            contract.write_text('{}')
            contract_sha = hashlib.sha256(contract.read_bytes()).hexdigest()
            manifest = root / 'baseline.json'
            manifest.write_text(json.dumps({'cases': {'blocked': {'contract': {'sha256': contract_sha}},
                                                     'unavailable': {'contract': None}}}))
            manifest_ref = {'path': 'baseline.json', 'sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}
            folder = root / 'appendix'
            folder.mkdir()
            appendix = folder / 'audit.json'
            data = {'status': 'factual_provenance_appendix_not_approval',
                    'sealed_packet_inventory_sha256': hashlib.sha256((packet / 'inventory.json').read_bytes()).hexdigest(),
                    'response_sha256': 'response', 'human_approval': None, 'new_approved_labels': 0,
                    'prediction_input_audit': {
                        'blocked': {'baseline': {'materials': {'contract': {'path': 'contract.json', 'sha256': contract_sha}},
                                                 'manifest': manifest_ref}},
                        'unavailable': {'baseline': {'materials': {'contract': None}, 'manifest': manifest_ref}}}}

            def save():
                appendix.write_text(json.dumps(data))
                (folder / 'inventory.json').write_text(json.dumps({'files': [
                    {'path': 'audit.json', 'size_bytes': appendix.stat().st_size,
                     'sha256': hashlib.sha256(appendix.read_bytes()).hexdigest()}]}))

            save()
            self.assertEqual({'blocked': False, 'unavailable': True},
                             review_contract_facts(appendix, packet, 'response'))
            with self.assertRaisesRegex(ValueError, 'binding'):
                review_contract_facts(appendix, packet, 'different response')
            data['human_approval'] = True
            save()
            with self.assertRaisesRegex(ValueError, 'unsigned'):
                review_contract_facts(appendix, packet, 'response')
            data['human_approval'] = None
            data['prediction_input_audit']['blocked']['baseline']['materials']['contract'] = None
            save()
            with self.assertRaisesRegex(ValueError, 'availability'):
                review_contract_facts(appendix, packet, 'response')


if __name__ == '__main__':
    unittest.main()
