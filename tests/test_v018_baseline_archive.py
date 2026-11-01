import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InvestigationBaselineArchiveTest(unittest.TestCase):
    def test_exact_inventory_and_original_blockers(self):
        root = ROOT / 'evaluation/evidence/0.18.0/old-control-0d6317b-v1'
        inventory = json.loads((root/'inventory.json').read_bytes())
        names = set()
        for item in inventory['files']:
            self.assertNotIn(item['path'], names)
            self.assertEqual(Path(item['path']).name, item['path'])
            names.add(item['path'])
            raw = (root/item['path']).read_bytes()
            self.assertEqual(item['sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(item['size_bytes'], len(raw))
        self.assertEqual(names | {'inventory.json','replay-command.py','provenance.json'},
                         {p.name for p in root.iterdir()})
        for item in json.loads((root/'provenance.json').read_bytes())['files']:
            self.assertEqual(item['sha256'], hashlib.sha256((root/item['path']).read_bytes()).hexdigest())
        summary = json.loads((root/'summary.json').read_bytes())
        self.assertEqual('0d6317bfff5cca18b2976a8a799b19dca196087a', summary['control_commit'])
        self.assertEqual(15, len(summary['cases']))
        self.assertEqual(2, sum(c['outcome'] == 'blocked' for c in summary['cases']))
        self.assertEqual(8, sum(c.get('investigation_status') == 'clues_found' for c in summary['cases']))
        self.assertFalse(summary['runtime_executed'] or summary['held_out_claim'])
        self.assertTrue(summary['source_worktrees_unchanged'])
        for path in root.glob('*.report.json'):
            report = json.loads(path.read_bytes())
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])
