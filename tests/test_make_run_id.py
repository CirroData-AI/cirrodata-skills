from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MakeRunIdTest(unittest.TestCase):
    def test_generated_run_id_is_stable_within_one_make_invocation(self) -> None:
        proc = subprocess.run(
            ["make", "help"],
            cwd=ROOT,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        run_id_match = re.search(r"^Run ID: (.+)$", proc.stdout, flags=re.MULTILINE)
        run_dir_match = re.search(r"^Runtime output directory: (.+)$", proc.stdout, flags=re.MULTILINE)
        self.assertIsNotNone(run_id_match)
        self.assertIsNotNone(run_dir_match)
        run_id = run_id_match.group(1)
        run_dir = run_dir_match.group(1)
        self.assertTrue(run_dir.endswith("/" + run_id), (run_id, run_dir))

    def test_explicit_run_id_is_preserved(self) -> None:
        proc = subprocess.run(
            ["make", "help", "RUN_ID=issue-123-attempt-1"],
            cwd=ROOT,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        self.assertIn("Run ID: issue-123-attempt-1", proc.stdout)
        self.assertIn("Runtime output directory: ./.skill-runs/runs/issue-123-attempt-1", proc.stdout)


if __name__ == "__main__":
    unittest.main()
