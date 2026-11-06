import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_clean_duties import consume

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/evidence/0.18.0/clean-6e08091-v1'


class CleanDutyEvidenceTest(unittest.TestCase):
    def test_clean_replay_retains_actual_single_approval_and_explicit_comparison_correction(self):
        result = consume(PACKET)
        self.assertEqual('6e08091309c420dc9c1dcead4729bb6a8f1fc50b', result['control_commit'])
        self.assertEqual(251, result['files'])
        self.assertEqual('blocked', result['quality_status'])
        self.assertFalse(result['release_ready'])

    def test_rehashed_acceptance_cannot_claim_runtime_or_quality(self):
        with tempfile.TemporaryDirectory() as directory:
            packet = Path(directory) / 'packet'
            shutil.copytree(PACKET, packet)
            path = packet / 'acceptance.json'
            value = json.loads(path.read_bytes())
            value['quality_metrics_calculated'] = True
            path.write_text(json.dumps(value))
            manifest = packet / 'inventory.json'
            inventory = json.loads(manifest.read_bytes())
            row = next(r for r in inventory['files'] if r['path'] == 'acceptance.json')
            row.update(size_bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            manifest.write_text(json.dumps(inventory))
            with self.assertRaises(AssertionError):
                consume(packet)


if __name__ == '__main__':
    unittest.main()
