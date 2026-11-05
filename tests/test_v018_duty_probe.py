import json
from pathlib import Path
import subprocess
import sys
import unittest


class DutyProbeTest(unittest.TestCase):
    def test_development_probe_preserves_all_attempts_and_does_not_claim_quality(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run([sys.executable,'-B',str(root/'evaluation/evidence/0.18.0/duty-questions-development-v1/reconsume.py')],
                              cwd=root,check=True,capture_output=True,text=True)
        value=json.loads(result.stdout)
        self.assertEqual(17,value['reports'])
        self.assertEqual(4,value['action_cycles'])
        self.assertFalse(value['quality_acceptance'] or value['formal_clean_replay'])
