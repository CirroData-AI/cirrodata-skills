from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def make_help_environment(**overrides: str) -> dict[str, str]:
    env = os.environ.copy()
    # These tests exercise Make defaults independently of an enclosing CLI or
    # recursive make invocation. Explicit caller-owned overrides are tested below.
    for name in (
        "RUN_ID", "RUNS_ROOT", "RUN_DIR", "RUN_MANIFEST", "CIRRODATA_WORKSPACE",
        "MAKEFLAGS", "MAKEOVERRIDES", "MFLAGS", "GNUMAKEFLAGS",
    ):
        env.pop(name, None)
    env.update(overrides)
    return env


class MakeRunIdTest(unittest.TestCase):
    def test_generated_run_id_is_stable_within_one_make_invocation(self) -> None:
        proc = subprocess.run(
            ["make", "help"],
            cwd=ROOT,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=make_help_environment(),
        )

        run_id_match = re.search(r"^Run ID: (.+)$", proc.stdout, flags=re.MULTILINE)
        run_dir_match = re.search(r"^Runtime output directory: (.+)$", proc.stdout, flags=re.MULTILINE)
        self.assertIsNotNone(run_id_match)
        self.assertIsNotNone(run_dir_match)
        run_id = run_id_match.group(1)
        run_dir = run_dir_match.group(1)
        self.assertRegex(run_id, r"^\d{8}T\d{6}Z-[0-9a-f]{8}$")
        self.assertTrue(run_dir.endswith("/" + run_id), (run_id, run_dir))
        self.assertEqual("./.skill-runs/runs/" + run_id, run_dir)

    def test_explicit_run_id_is_preserved(self) -> None:
        proc = subprocess.run(
            ["make", "help", "RUN_ID=issue-123-attempt-1"],
            cwd=ROOT,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=make_help_environment(),
        )

        self.assertIn("Run ID: issue-123-attempt-1", proc.stdout)
        self.assertIn("Runtime output directory: ./.skill-runs/runs/issue-123-attempt-1", proc.stdout)

    def test_caller_owned_runs_root_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runs_root = str(Path(temporary) / "caller-runs")
            proc = subprocess.run(
                ["make", "help"], cwd=ROOT, check=True, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env=make_help_environment(RUN_ID="caller-run", RUNS_ROOT=runs_root),
            )
            self.assertIn("Run ID: caller-run", proc.stdout)
            self.assertIn(f"Runtime output directory: {runs_root}/caller-run", proc.stdout)
            self.assertNotIn("Runtime output directory: ./.skill-runs/", proc.stdout)

    def test_explicit_run_id_overrides_inherited_run_id_without_changing_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runs_root = str(Path(temporary) / "caller-runs")
            proc = subprocess.run(
                ["make", "help", "RUN_ID=explicit-run"], cwd=ROOT, check=True, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env=make_help_environment(RUN_ID="inherited-run", RUNS_ROOT=runs_root),
            )
            self.assertIn("Run ID: explicit-run", proc.stdout)
            self.assertIn(f"Runtime output directory: {runs_root}/explicit-run", proc.stdout)
            self.assertNotIn(f"Runtime output directory: {runs_root}/inherited-run", proc.stdout)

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
