"""Persistent source-only evidence must remain portable and bounded."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class CleanCeaReplayTest(unittest.TestCase):
    def test_archived_evidence_reconsumes_without_runtime_or_quality_claim(self):
        root = Path(__file__).resolve().parents[1]
        script = root / 'evaluation/evidence/0.18.0/clean-cea00d7-v1/reconsume.py'
        result = subprocess.run([sys.executable, '-B', str(script)], cwd=root,
                                capture_output=True, text=True, check=True)
        summary = json.loads(result.stdout)
        self.assertEqual(summary['control_commit'], 'cea00d731769497beb62074000bffdd2da279ecb')
        self.assertEqual(summary['investigation_reports'], 17)
        self.assertEqual(summary['action_cycles'], 4)
        self.assertEqual(summary['recovery_comparisons'], 2)
        self.assertEqual(summary['cross_branch_comparisons'], 6)
        self.assertFalse(summary['quality_metrics_calculated'])
        self.assertFalse(summary['runtime_executed'])
        self.assertFalse(summary['held_out_claim'])
