from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from scripts import patch_executor, run_manifest, validate_artifact_contract


ROOT = Path(__file__).resolve().parents[1]


class PatchExecutorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test User")
        (self.repo / "allowed.txt").write_text("one\n", encoding="utf-8")
        (self.repo / "other.txt").write_text("alpha\n", encoding="utf-8")
        self.git("add", "allowed.txt", "other.txt")
        self.git("commit", "-m", "initial")

        self.run_dir = self.root / "runs" / "run-001"
        self.run_dir.mkdir(parents=True)
        self.run_manifest_path = self.run_dir / "run-manifest.json"
        self.manifest_path = self.run_dir / "patch-apply" / "patch-edit-manifest.json"
        self.manifest_path.parent.mkdir()
        self.output_dir = self.run_dir / "patch-execution"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def git(self, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        return proc.stdout

    def make_patch(self, path: str, new_content: str) -> Path:
        target = self.repo / path
        original = target.read_text(encoding="utf-8")
        target.write_text(new_content, encoding="utf-8")
        patch_text = self.git("diff", "--binary", "--", path)
        target.write_text(original, encoding="utf-8")
        patch_path = self.root / (path.replace("/", "_") + ".patch")
        patch_path.write_text(patch_text, encoding="utf-8")
        return patch_path

    def write_bound_manifest(self, allowed: list[str]) -> None:
        state = run_manifest.collect_repo_state(str(self.repo), "HEAD")
        run_payload = {
            "schema_version": "cirrodata.run-manifest/v1",
            "run_id": "run-001",
            "workflow": "patch_executor_test",
            "query": "test constrained patch executor",
            "query_sha256": run_manifest.sha256_text("test constrained patch executor"),
            "created_at": "2026-07-15T00:00:00Z",
            "updated_at": "2026-07-15T00:00:00Z",
            "repo": state,
            "repo_checkpoints": [],
            "generator": {"name": "test", "version": "1"},
        }
        self.run_manifest_path.write_text(json.dumps(run_payload), encoding="utf-8")
        manifest = {
            "schema_version": "cirrodata.patch-edit-manifest/v1",
            "artifact_metadata": {
                "schema_version": "cirrodata.artifact-metadata/v1",
                "run_id": "run-001",
                "artifact_type": "patch_edit_manifest",
                "generated_at": "2026-07-15T00:00:00Z",
                "producer": {"name": "test", "version": "1"},
                "run_manifest": str(self.run_manifest_path),
                "repo_state_sha256": state["state_sha256"],
                "parent_artifacts": [],
                "lineage_status": "bound",
            },
            "script_version": "test",
            "mode": "patch_manifest",
            "patch_permission": {"status": "patch_allowed"},
            "blocked_reasons": [],
            "allowed_files": allowed,
            "allowed_test_files": [],
            "forbidden_files": [],
            "required_tests": [],
            "inputs": {},
        }
        self.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    def execute(self, patch: Path, *extra: str) -> int:
        args = [
            "--repo-dir", str(self.repo),
            "--manifest", str(self.manifest_path),
            "--patch", str(patch),
            "--output-dir", str(self.output_dir),
            "--force",
            *extra,
        ]
        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.run_manifest_path)}, clear=False):
            return patch_executor.main(args)

    def read_report(self) -> dict:
        return json.loads((self.output_dir / "patch-execution-report.json").read_text(encoding="utf-8"))

    def test_preflight_then_approved_apply(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch), 0)
        preflight = self.read_report()
        self.assertEqual(preflight["status"], "ready")
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "one\n")

        token = preflight["approval"]["expected_token"]
        self.assertEqual(self.execute(patch, "--execute", "--approval-token", token), 0)
        applied = self.read_report()

        self.assertEqual(applied["status"], "applied")
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "two\n")
        self.assertTrue((self.output_dir / "applied.patch").is_file())
        self.assertTrue((self.output_dir / "rollback.patch").is_file())
        refreshed_manifest = json.loads(self.run_manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(len(refreshed_manifest["repo_checkpoints"]), 1)
        self.assertEqual(applied["repository"]["post_state_sha256"], refreshed_manifest["repo"]["state_sha256"])
        contract = validate_artifact_contract.validate_path(
            self.output_dir / "patch-execution-report.json",
            ROOT / "schemas",
        )
        self.assertEqual(contract["status"], "pass", contract)
        with redirect_stdout(StringIO()):
            strict_status = validate_artifact_contract.main([
                "--run-dir", str(self.run_dir),
                "--schema-dir", str(ROOT / "schemas"),
                "--strict",
                "--profile", "patch-executed",
            ])
        self.assertEqual(strict_status, 0)
        inventory_path = self.run_dir / "artifact-inventory.json"
        run_manifest.create_inventory(self.run_dir, self.run_manifest_path, inventory_path)
        verification = run_manifest.verify_lineage(
            self.run_dir,
            self.run_manifest_path,
            inventory_path,
            str(self.repo),
            "HEAD",
        )
        self.assertEqual(verification["status"], "pass", verification)

    def test_retry_cannot_overwrite_applied_execution_report(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch), 0)
        token = self.read_report()["approval"]["expected_token"]
        self.assertEqual(self.execute(patch, "--execute", "--approval-token", token), 0)
        applied_report = (self.output_dir / "patch-execution-report.json").read_bytes()

        with redirect_stdout(StringIO()):
            self.assertEqual(self.execute(patch, "--execute", "--approval-token", token), 2)

        self.assertEqual((self.output_dir / "patch-execution-report.json").read_bytes(), applied_report)
        self.assertEqual(self.read_report()["status"], "applied")
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "two\n")

    def test_approved_patch_can_create_allowlisted_regular_file(self) -> None:
        patch = self.root / "new-file.patch"
        patch.write_text(
            "diff --git a/new.txt b/new.txt\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            "+++ b/new.txt\n"
            "@@ -0,0 +1 @@\n"
            "+created\n",
            encoding="utf-8",
        )
        self.write_bound_manifest(["new.txt"])

        self.assertEqual(self.execute(patch), 0)
        token = self.read_report()["approval"]["expected_token"]
        self.assertEqual(self.execute(patch, "--execute", "--approval-token", token), 0)

        self.assertEqual((self.repo / "new.txt").read_text(encoding="utf-8"), "created\n")
        report = self.read_report()
        self.assertEqual(report["status"], "applied")
        self.assertFalse(report["before"][0]["exists"])
        self.assertTrue(report["after"][0]["exists"])

    def test_wrong_approval_token_does_not_modify_repo(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch, "--execute", "--approval-token", "0" * 64), 2)

        self.assertEqual(self.read_report()["status"], "blocked")
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "one\n")

    def test_post_apply_audit_failure_rolls_patch_back(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.assertEqual(self.execute(patch), 0)
        token = self.read_report()["approval"]["expected_token"]

        with mock.patch.object(patch_executor, "create_or_refresh_manifest", side_effect=RuntimeError("audit write failed")):
            status = self.execute(patch, "--execute", "--approval-token", token)

        self.assertEqual(status, 2)
        report = self.read_report()
        self.assertEqual(report["status"], "rolled_back")
        self.assertTrue(report["rollback"]["succeeded"])
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "one\n")

    def test_make_preflight_target(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])

        proc = subprocess.run(
            [
                "make", "patch-executor-preflight",
                f"PYTHON={sys.executable}",
                "RUN_ID=run-001",
                f"RUN_DIR={self.run_dir}",
                f"RUN_MANIFEST={self.run_manifest_path}",
                f"CIRRODATA_REPO={self.repo}",
                f"PATCH_EDIT_MANIFEST={self.manifest_path}",
                f"PATCH_INPUT={patch}",
                f"PATCH_EXECUTION_DIR={self.output_dir}",
            ],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.read_report()["status"], "ready")
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "one\n")

    def test_disallowed_patch_path_is_rejected(self) -> None:
        patch = self.make_patch("other.txt", "beta\n")
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch), 2)

        report = self.read_report()
        self.assertEqual(report["status"], "blocked")
        self.assertTrue(any("outside manifest allowlist" in error for error in report["errors"]), report)
        self.assertEqual((self.repo / "other.txt").read_text(encoding="utf-8"), "alpha\n")

    def test_repo_state_drift_is_rejected(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        (self.repo / "other.txt").write_text("drift\n", encoding="utf-8")

        self.assertEqual(self.execute(patch), 2)

        report = self.read_report()
        self.assertTrue(any("state drifted" in error for error in report["errors"]), report)
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "one\n")

    def test_dirty_allowed_target_is_rejected_even_when_recorded_in_run_state(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        (self.repo / "allowed.txt").write_text("local work\n", encoding="utf-8")
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch), 2)

        report = self.read_report()
        self.assertTrue(any("already dirty" in error for error in report["errors"]), report)
        self.assertEqual((self.repo / "allowed.txt").read_text(encoding="utf-8"), "local work\n")

    def test_symlink_target_is_rejected(self) -> None:
        (self.repo / "allowed.txt").unlink()
        (self.repo / "allowed.txt").symlink_to("other.txt")
        self.git("add", "allowed.txt")
        self.git("commit", "-m", "make allowed a symlink")
        patch = self.root / "symlink.patch"
        patch.write_text(
            "diff --git a/allowed.txt b/allowed.txt\n"
            "--- a/allowed.txt\n"
            "+++ b/allowed.txt\n"
            "@@ -1 +1 @@\n"
            "-alpha\n"
            "+beta\n",
            encoding="utf-8",
        )
        self.write_bound_manifest(["allowed.txt"])

        self.assertEqual(self.execute(patch), 2)

        report = self.read_report()
        self.assertTrue(any("symlink" in error for error in report["errors"]), report)
        self.assertTrue((self.repo / "allowed.txt").is_symlink())

    def test_parser_rejects_traversal_and_delete_operations(self) -> None:
        with self.assertRaises(patch_executor.PatchExecutorError):
            patch_executor.parse_patch_paths("diff --git a/../escape b/../escape\n")
        with self.assertRaises(patch_executor.PatchExecutorError):
            patch_executor.parse_patch_paths(
                "diff --git a/allowed.txt b/allowed.txt\n"
                "deleted file mode 100644\n"
            )
        with self.assertRaises(patch_executor.PatchExecutorError):
            patch_executor.parse_patch_paths(
                "diff --git a/link b/link\n"
                "new file mode 120000\n"
            )
        with self.assertRaises(patch_executor.PatchExecutorError):
            patch_executor.normalize_repo_path(".GIT/config")


if __name__ == "__main__":
    unittest.main()
