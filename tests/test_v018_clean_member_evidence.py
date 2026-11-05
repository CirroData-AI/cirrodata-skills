import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT=Path(__file__).resolve().parents[1]


class CleanMemberEvidenceTest(unittest.TestCase):
    def test_clean_archive_reconsumes_without_runtime_or_quality_authority(self):
        path=ROOT/'evaluation/evidence/0.18.0/clean-570fb18-v1/reconsume.py'
        result=subprocess.run([sys.executable,'-B',str(path)],cwd=ROOT,
                              capture_output=True,text=True)
        self.assertEqual(0,result.returncode,result.stderr)
        value=json.loads(result.stdout)
        self.assertEqual(17,value['investigation_reports'])
        self.assertEqual(4,value['action_cycles'])
        self.assertEqual(2,value['recovery_comparisons'])
        self.assertFalse(value['quality_metrics_calculated'])
        self.assertFalse(value['runtime_executed'])

    def test_changed_context_packet_is_rank_blind_unapproved_and_blob_bound(self):
        base=ROOT/'evaluation/global-investigation-labels-v4/review-requests/2026-11-05-clean-570fb18-context-v1'
        inventory=json.loads((base/'inventory.json').read_bytes())
        actual={str(p.relative_to(base)) for p in base.rglob('*') if p.is_file() and p!=base/'inventory.json'}
        # Only the filled human form is mutable. Its exact original must stay
        # bound by the pre-fill backup; source bytes and inventory are not reset.
        self.assertEqual(actual,{r['path'] for r in inventory['files']}|{'review-form.pre-fill.bak.md'})
        for item in inventory['files']:
            path=base/('review-form.pre-fill.bak.md' if item['path']=='review-form.md' else item['path'])
            self.assertEqual(item['size_bytes'],path.stat().st_size)
            self.assertEqual(item['sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
        packet=json.loads((base/'source-review.json').read_bytes())
        self.assertEqual('path_sorted_not_prediction_rank',packet['classification_order'])
        self.assertFalse(packet['structured_labels_approved'])
        self.assertFalse(packet['automatic_mutation_authorized'])
        self.assertEqual(1,len(packet['cases']))
        for case in packet['cases']:
            self.assertIsNone(case['human_approval'])
            self.assertEqual('unavailable',case['baseline_outcome'])
            self.assertEqual(sorted(r['path'] for r in case['context']),[r['path'] for r in case['context']])
            for item in case['context']:
                self.assertIsNone(item['classification'])
                source=(base/item['source']).read_bytes()
                self.assertEqual(item['blob_id'],hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest())


if __name__=='__main__':
    unittest.main()
