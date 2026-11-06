import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from evaluation.operators.archive_v018_rpc_build_provenance import consume

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'evaluation/evidence/0.18.0/rpc-build-provenance-development-v1'


class RpcBuildEvidenceTest(unittest.TestCase):
    def test_archive_binds_two_source_baselines_and_static_examples_without_quality_claim(self):
        self.assertEqual('b98386f274d5fe01a493da1b98fc45b6b164078834a886bf010949aeb6b88dd4',
                         hashlib.sha256((PACKET/'inventory.json').read_bytes()).hexdigest())
        result=consume(PACKET)
        self.assertEqual(248,result['files'])
        self.assertFalse(result['formal_clean_replay'] or result['quality_metrics_calculated'] or result['release_ready'])
        self.assertTrue(all(not cases for cases in result['changed_context_cases'].values()))
        sources=json.loads((PACKET/'navigation-sources.json').read_bytes())
        self.assertEqual(30,len(sources['files']))
        self.assertTrue(all(row['review_status']=='not_evaluated' for row in sources['files']))

    def test_rehashed_static_build_evidence_cannot_claim_configuration_was_evaluated(self):
        with tempfile.TemporaryDirectory() as directory:
            copy=Path(directory)/'packet';shutil.copytree(PACKET,copy)
            path=copy/'latest/summary.json';summary=json.loads(path.read_bytes())
            edge=summary['index_checks'][0]['build_examples'][0]['chains'][0]['edges'][0]
            edge['configuration_status']='evaluated'
            path.write_text(json.dumps(summary,indent=2)+'\n')
            for base in (copy/'latest',copy):
                inventory=base/'inventory.json';value=json.loads(inventory.read_bytes())
                for row in value['files']:
                    item=base/row['path'];row['size_bytes']=item.stat().st_size
                    row['sha256']=hashlib.sha256(item.read_bytes()).hexdigest()
                inventory.write_text(json.dumps(value,indent=2)+'\n')
            with self.assertRaises(AssertionError):consume(copy)


if __name__=='__main__':unittest.main()
