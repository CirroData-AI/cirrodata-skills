import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_duty_chains import consume

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / 'evaluation/evidence/0.18.0/duty-chains-development-v1'


class DutyChainEvidenceTest(unittest.TestCase):
    def test_two_development_arms_preserve_permissions_and_not_quality_claims(self):
        result = consume(PACKET)
        self.assertEqual({'before-business-calls', 'latest'}, set(result['changed_context_cases']))
        self.assertFalse(result['quality_metrics_calculated'] or result['release_ready'])

    def test_rehashed_source_review_cannot_be_promoted_without_actual_review(self):
        with tempfile.TemporaryDirectory() as directory:
            packet = Path(directory) / 'packet'
            shutil.copytree(PACKET, packet)
            path = packet / 'source-blobs.json'
            value = json.loads(path.read_bytes())
            self.assertTrue(value['files'])
            value['files'][0]['review_status'] = 'approved'
            path.write_text(json.dumps(value))
            manifest = packet / 'inventory.json'
            inventory = json.loads(manifest.read_bytes())
            row = next(r for r in inventory['files'] if r['path'] == 'source-blobs.json')
            row.update(size_bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            manifest.write_text(json.dumps(inventory))
            with self.assertRaises(AssertionError):
                consume(packet)


if __name__ == '__main__':
    unittest.main()
