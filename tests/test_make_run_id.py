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

    def test_run_scoped_optional_inputs_do_not_fall_back_to_legacy_paths(self) -> None:
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")

        self.assertIn("--selected-tests-file $(SELECTED_TESTS_JSON)", makefile)
        self.assertIn("--test-execution-report $(TEST_EXECUTION_REPORT)", makefile)
        self.assertIn("--evidence-file $(EVIDENCE_FILE)", makefile)
        self.assertIn("--regression-report-json $(REGRESSION_EVIDENCE_JSON)", makefile)
        self.assertNotIn("$(if $(wildcard $(EVIDENCE_FILE)),--evidence $(EVIDENCE_FILE),)", makefile)
        self.assertIn("--json-output $(PR_CHECK_JSON)", makefile)
        self.assertIn("agent-patch-loop: prepare-run-dir", makefile)
        self.assertIn("--profile $(ARTIFACT_PROFILE)", makefile)
        self.assertIn("--changed-files-file $(CHANGED_FILES_OUTPUT)", makefile)
        self.assertIn("patch-executor-preflight: prepare-run-dir check-patch-executor-inputs", makefile)
        self.assertIn("--approval-token \"$(PATCH_EXECUTOR_APPROVAL_TOKEN)\"", makefile)


if __name__ == "__main__":
    unittest.main()
