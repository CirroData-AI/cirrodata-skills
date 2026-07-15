from __future__ import annotations

import argparse
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import run_manifest, workflow_smoke_test


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def init_repo(path: Path) -> None:
    path.mkdir()
    git(path, "init")
    git(path, "config", "user.email", "tests@example.invalid")
    git(path, "config", "user.name", "CirroData Tests")
    (path / "README.md").write_text("fixture\n", encoding="utf-8")
    git(path, "add", "README.md")
    git(path, "commit", "-m", "fixture")


def finding_codes(payload: dict) -> set[str]:
    return {str(item.get("code")) for item in payload.get("findings", [])}


def smoke_args(run_dir: Path, repo_dir: Path, base_ref: str, require_lineage: bool = False) -> argparse.Namespace:
    return argparse.Namespace(
        run_dir=str(run_dir),
        repo_dir=str(repo_dir),
        base_ref=base_ref,
        release_id="",
        require_lineage=require_lineage,
    )


class WorkflowSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_git_preflight_rejects_missing_repo(self) -> None:
        result = workflow_smoke_test.inspect_git_repo(str(self.root / "missing"), "HEAD")

        self.assertEqual(result["status"], "repo_missing")
        self.assertEqual(result["changed_files"], [])

    def test_git_preflight_rejects_non_git_directory(self) -> None:
        repo = self.root / "plain"
        repo.mkdir()

        result = workflow_smoke_test.inspect_git_repo(str(repo), "HEAD")

        self.assertEqual(result["status"], "not_git_repo")

    def test_git_preflight_rejects_invalid_base_ref(self) -> None:
        repo = self.root / "repo"
        init_repo(repo)

        result = workflow_smoke_test.inspect_git_repo(str(repo), "refs/heads/does-not-exist")

        self.assertEqual(result["status"], "base_ref_invalid")

    def test_git_preflight_distinguishes_clean_and_changed_repo(self) -> None:
        repo = self.root / "repo"
        init_repo(repo)
        git(repo, "branch", "base")

        clean = workflow_smoke_test.inspect_git_repo(str(repo), "base")
        self.assertEqual(clean["status"], "ok")
        self.assertEqual(clean["changed_files"], [])

        (repo / "change.txt").write_text("changed\n", encoding="utf-8")
        git(repo, "add", "change.txt")
        git(repo, "commit", "-m", "change")

        changed = workflow_smoke_test.inspect_git_repo(str(repo), "base")
        self.assertEqual(changed["status"], "ok")
        self.assertEqual(changed["changed_files"], ["change.txt"])

    def test_analyze_marks_missing_repo_as_failure(self) -> None:
        run_dir = self.root / "run"
        run_dir.mkdir()

        payload = workflow_smoke_test.analyze(smoke_args(run_dir, self.root / "missing", "HEAD"))

        self.assertEqual(payload["overall_status"], "failure")
        self.assertIn("SMOKE-GIT-002", finding_codes(payload))
        self.assertEqual(payload["summary"]["git_preflight"]["status"], "repo_missing")

    def test_main_strict_returns_nonzero_for_missing_repo(self) -> None:
        output_json = self.root / "smoke.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = workflow_smoke_test.main([
                "--run-dir", str(self.root / "run"),
                "--repo-dir", str(self.root / "missing"),
                "--base-ref", "HEAD",
                "--output-md", str(self.root / "smoke.md"),
                "--output-json", str(output_json),
                "--strict",
            ])

        self.assertEqual(rc, 1)
        payload = json.loads(output_json.read_text(encoding="utf-8"))
        self.assertEqual(payload["overall_status"], "failure")

    def test_analyze_verifies_valid_lineage(self) -> None:
        repo = self.root / "repo"
        init_repo(repo)
        git(repo, "branch", "base")
        run_dir = self.root / "run"
        manifest_path = run_dir / "run-manifest.json"
        inventory_path = run_dir / "artifact-inventory.json"
        run_manifest.create_or_refresh_manifest(
            manifest_path,
            "run-001",
            "smoke_test",
            "query",
            str(repo),
            "base",
        )
        run_manifest.create_inventory(run_dir, manifest_path, inventory_path)

        payload = workflow_smoke_test.analyze(smoke_args(run_dir, repo, "base", require_lineage=True))

        self.assertIn("SMOKE-LINEAGE-003", finding_codes(payload))


if __name__ == "__main__":
    unittest.main()
