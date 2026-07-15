from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import run_manifest


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return proc.stdout.strip()


def init_repo(path: Path) -> None:
    path.mkdir()
    git(path, "init")
    git(path, "config", "user.email", "tests@example.invalid")
    git(path, "config", "user.name", "CirroData Tests")
    (path / "tracked.txt").write_text("initial\n", encoding="utf-8")
    git(path, "add", "tracked.txt")
    git(path, "commit", "-m", "initial")
    git(path, "branch", "base")


class RunManifestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.repo = self.root / "repo"
        self.run_dir = self.root / "runs" / "run-001"
        self.manifest_path = self.run_dir / "run-manifest.json"
        self.inventory_path = self.run_dir / "artifact-inventory.json"
        init_repo(self.repo)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def create_manifest(self, query: str = "fix issue") -> dict:
        return run_manifest.create_or_refresh_manifest(
            self.manifest_path,
            "run-001",
            "post_patch",
            query,
            str(self.repo),
            "base",
        )

    def test_changed_files_include_committed_staged_unstaged_and_untracked(self) -> None:
        (self.repo / "committed.txt").write_text("committed\n", encoding="utf-8")
        git(self.repo, "add", "committed.txt")
        git(self.repo, "commit", "-m", "committed change")
        (self.repo / "staged.txt").write_text("staged\n", encoding="utf-8")
        git(self.repo, "add", "staged.txt")
        (self.repo / "tracked.txt").write_text("unstaged\n", encoding="utf-8")
        (self.repo / "untracked.txt").write_text("untracked\n", encoding="utf-8")

        state = run_manifest.collect_repo_state(str(self.repo), "base")

        self.assertEqual(state["changed_files"]["committed"], ["committed.txt"])
        self.assertEqual(state["changed_files"]["staged"], ["staged.txt"])
        self.assertEqual(state["changed_files"]["unstaged"], ["tracked.txt"])
        self.assertEqual(state["changed_files"]["untracked"], ["untracked.txt"])
        self.assertEqual(
            state["changed_files"]["all"],
            ["committed.txt", "staged.txt", "tracked.txt", "untracked.txt"],
        )

    def test_manifest_rejects_query_identity_conflict(self) -> None:
        self.create_manifest("first query")

        with self.assertRaises(run_manifest.ManifestError):
            self.create_manifest("different query")

    def test_manifest_refreshes_repo_checkpoint_after_source_change(self) -> None:
        first = self.create_manifest()
        (self.repo / "tracked.txt").write_text("changed\n", encoding="utf-8")

        second = self.create_manifest()

        self.assertNotEqual(first["repo"]["state_sha256"], second["repo"]["state_sha256"])
        self.assertEqual(len(second["repo_checkpoints"]), 1)

    def test_inventory_verification_detects_artifact_tampering(self) -> None:
        self.create_manifest()
        report = self.run_dir / "patch-plan.json"
        report.write_text(json.dumps({"status": "ready"}), encoding="utf-8")
        run_manifest.create_inventory(self.run_dir, self.manifest_path, self.inventory_path)

        clean = run_manifest.verify_lineage(self.run_dir, self.manifest_path, self.inventory_path)
        self.assertEqual(clean["status"], "pass")

        report.write_text(json.dumps({"status": "tampered"}), encoding="utf-8")
        tampered = run_manifest.verify_lineage(self.run_dir, self.manifest_path, self.inventory_path)
        self.assertEqual(tampered["status"], "failure")
        codes = {item["code"] for item in tampered["findings"]}
        self.assertIn("LINEAGE-ARTIFACT-HASH-MISMATCH", codes)

    def test_changed_files_command_writes_combined_list(self) -> None:
        (self.repo / "untracked.txt").write_text("untracked\n", encoding="utf-8")
        output = self.root / "changed-files.txt"

        state = run_manifest.write_changed_files(str(self.repo), "base", output)

        self.assertEqual(state["changed_files"]["all"], ["untracked.txt"])
        self.assertEqual(output.read_text(encoding="utf-8"), "untracked.txt\n")

    def test_untracked_directory_is_not_expanded(self) -> None:
        vendor = self.repo / "vendor"
        vendor.mkdir()
        (vendor / "one.txt").write_text("one\n", encoding="utf-8")
        (vendor / "two.txt").write_text("two\n", encoding="utf-8")

        state = run_manifest.collect_repo_state(str(self.repo), "base")

        self.assertEqual(state["changed_files"]["untracked"], ["vendor"])
        self.assertEqual(state["changed_files"]["all"], ["vendor"])


if __name__ == "__main__":
    unittest.main()
