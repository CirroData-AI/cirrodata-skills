from __future__ import annotations

import json
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.global_investigation import ROOT, validate_inventory

DATA = ROOT / 'evaluation/global-investigation-v1'


class GlobalInvestigationInputTest(unittest.TestCase):
    def test_frozen_sources_are_exact_and_not_acceptance(self):
        self.assertEqual('c6309d6c7d642a0f3791f8789334cfb1bc60e08824dde3ffe96714018f8b9713',
                         hashlib.sha256((DATA / 'input-lock.json').read_bytes()).hexdigest())
        report = validate_inventory(DATA)
        self.assertEqual(15, report['inputs'])
        self.assertEqual({'known_rule_non_regression': 9, 'known_development_comparison': 2,
                          'cross_family_diagnostic': 4}, report['cohorts'])
        self.assertEqual('not_evaluated', report['baseline_replay'])
        self.assertEqual('incomplete', report['coverage'])
        self.assertEqual([], report['allowed_files'])
        self.assertFalse(report['held_out_claim'])

    def test_drift_extra_inputs_duplicates_escape_and_authority_are_rejected(self):
        for mutation in ('bytes', 'extra', 'duplicate', 'escape', 'authority', 'symlink', 'label'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                copy = Path(temporary) / 'data'
                shutil.copytree(DATA, copy)
                lock_path = copy / 'input-lock.json'
                lock = json.loads(lock_path.read_text())
                path = copy / lock['cases'][0]['input']
                if mutation == 'bytes':
                    path.write_bytes(path.read_bytes() + b'\n')
                elif mutation == 'extra':
                    (copy / 'inputs/label.yaml').write_text('root_cause: secret')
                elif mutation == 'duplicate':
                    lock['cases'].append(lock['cases'][0])
                elif mutation == 'escape':
                    lock['cases'][0]['input'] = '../outside.yaml'
                elif mutation == 'authority':
                    lock['execution_authorized'] = True
                elif mutation == 'symlink':
                    path.unlink()
                    path.symlink_to(DATA / lock['cases'][0]['input'])
                else:
                    raw = path.read_bytes() + b'root_cause: secret\n'
                    path.write_bytes(raw)
                    lock['cases'][0].update(sha256=hashlib.sha256(raw).hexdigest(), size_bytes=len(raw))
                lock_path.write_text(json.dumps(lock))
                with self.assertRaises(ValueError):
                    validate_inventory(copy)

    def test_existing_projection_limitation_is_preserved_not_repaired_in_inputs(self):
        from cirrodata_skills.localization_investigation import bound_problem
        from cirrodata_skills.qualification import QualificationError
        lock = json.loads((DATA / 'input-lock.json').read_text())
        blocked = []
        for case in lock['cases']:
            contract = {'query': 'unused fallback', 'evidence': [
                {'path': str(DATA / case['input']), 'sha256': case['sha256']}]}
            try:
                bound_problem(contract)
            except QualificationError as exc:
                self.assertIn('requires explicit reproduction.sql', str(exc))
                blocked.append(case['case_id'])
        self.assertEqual(['issue-51188-mysql-local-infile', 'issue-60213-cloud-restore-state'], blocked)
