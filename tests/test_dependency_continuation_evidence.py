import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_dependency_navigation import consume


ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'evaluation/evidence/0.18.0/dependency-continuation-development-v1'


class DependencyContinuationEvidenceTest(unittest.TestCase):
    def test_development_archive_is_portable_and_never_claims_quality_or_release(self):
        self.assertEqual('8974c2f29bb957bda40bc29bab0f7155c8ba25a10dc6f47974a4df704a09cc6e',
                         hashlib.sha256((PACKET/'inventory.json').read_bytes()).hexdigest())
        result=consume(PACKET)
        self.assertEqual(217,result['files'])
        self.assertFalse(result['formal_clean_replay'] or result['quality_metrics_calculated'] or result['release_ready'])
        summary=json.loads((PACKET/'latest/summary.json').read_bytes())
        self.assertEqual(17,len(summary['cases']))
        self.assertEqual(2,len(summary['continuation_cycles']))
        by_commit={row['baseline_commit']:row for row in summary['index_checks']}
        self.assertEqual(0,len(by_commit['5dbec55b399c2c4323f565bb2c6745cacb574416']['build_examples']))
        self.assertTrue(all(row['relation_bytes']<=33554432 for row in by_commit.values()))

    def test_rehashed_inventory_cannot_hide_changed_continuation_evidence_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            copy=Path(directory)/'packet';shutil.copytree(PACKET,copy)
            summary=json.loads((copy/'latest/summary.json').read_bytes())
            cycle=summary['continuation_cycles'][0]
            proposal=copy/'latest/workspace/inputs'/cycle['case_id']/'investigation-proposals'/cycle['continuation_id']/'proposal.json'
            value=json.loads(proposal.read_bytes())
            value['discriminating_evidence']['fragment_report_sha256']='0'*64
            proposal.write_text(json.dumps(value,indent=2)+'\n')
            for base in (copy/'latest',copy):
                inventory=base/'inventory.json';document=json.loads(inventory.read_bytes())
                for row in document['files']:
                    path=base/row['path'];row['size_bytes']=path.stat().st_size
                    row['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
                inventory.write_text(json.dumps(document,indent=2)+'\n')
            with self.assertRaises(AssertionError):consume(copy)


if __name__=='__main__':
    unittest.main()
