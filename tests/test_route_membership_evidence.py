import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_route_membership import consume

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'evaluation/evidence/0.18.0/route-membership-development-v1'


class RouteMembershipEvidenceTest(unittest.TestCase):
    def test_real_diagnostics_have_bound_sources_but_no_quality_or_runtime_approval(self):
        result=consume(PACKET)
        self.assertEqual(17,result['cases'])
        self.assertEqual(6,result['route_queries']);self.assertEqual(6,result['explicit_file_queries'])
        self.assertFalse(result['quality_metrics_calculated'] or result['release_ready'])

    def test_rehashed_test_membership_cannot_be_promoted_to_assertion_coverage(self):
        with tempfile.TemporaryDirectory() as directory:
            packet=Path(directory)/'packet';shutil.copytree(PACKET,packet)
            path=packet/'probe/summary.json';data=json.loads(path.read_bytes())
            data['baselines'][0]['explicit_file_examples'][0]['memberships'][0]['test_coverage_status']='verified'
            path.write_text(json.dumps(data))
            for base in (packet/'probe',packet):
                inventory=base/'inventory.json';data=json.loads(inventory.read_bytes())
                for row in data['files']:
                    item=base/row['path'];row.update(size_bytes=item.stat().st_size,
                        sha256=hashlib.sha256(item.read_bytes()).hexdigest())
                inventory.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):consume(packet)


if __name__=='__main__':unittest.main()
