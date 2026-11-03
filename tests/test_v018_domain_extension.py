import hashlib,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

class DomainExtensionTest(unittest.TestCase):
    def test_new_inputs_preserve_original_denominator_and_first_predictions(self):
        base=ROOT/'evaluation/global-investigation-v2'
        lock=json.loads((base/'input-lock.json').read_bytes())
        old=ROOT/'evaluation/global-investigation-v1/input-lock.json'
        self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),lock['parent_input_lock_sha256'])
        self.assertEqual(15,lock['prior_cases_preserved'])
        self.assertEqual(2,len(lock['cases']))
        self.assertFalse(lock['held_out_claim'])
        archive=ROOT/'evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'
        result=json.loads((archive/'summary.json').read_bytes())
        self.assertFalse(result['labels_consumed'] or result['runtime_executed'] or result['held_out_claim'])
        for case in lock['cases']:
            raw=(base/case['input']).read_bytes()
            self.assertEqual(case['sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(case['size_bytes'],len(raw))
            self.assertEqual('development',case['classification'])
            self.assertTrue(case['public_analysis_exposure'])
            report=json.loads((archive/(case['case_id']+'.report.json')).read_bytes())
            self.assertEqual([],report['allowed_files'])
            self.assertFalse(report['automatic_mutation_authorized'])

    def test_public_snapshots_and_failed_bootstrap_are_preserved_separately(self):
        for relative in ('evaluation/global-investigation-v2','evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'):
            root=ROOT/relative
            for item in json.loads((root/'provenance.json').read_bytes())['files']:
                self.assertEqual(item['sha256'],hashlib.sha256((root/item['path']).read_bytes()).hexdigest())
        archive=ROOT/'evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'
        self.assertIn('evidence file must be inside',(archive/'predict.log').read_text())
