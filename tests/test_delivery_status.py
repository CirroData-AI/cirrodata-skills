from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import delivery_status


class DeliveryStatusTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        (self.repo / "fix.txt").write_text("before\n", encoding="utf-8")
        self.git("add", "fix.txt")
        self.git("commit", "-m", "initial")
        (self.repo / "fix.txt").write_text("after\n", encoding="utf-8")
        self.git("add", "fix.txt")
        self.git("commit", "-m", "fix: verified")
        self.sha = self.git("rev-parse", "HEAD").strip()
        self.plan_path = self.root / "commit-plan.json"
        self.plan = {
            "status": "committed",
            "repository": {"path": str(self.repo), "base_ref": "HEAD~1"},
            "verification": {"path": "verification.json", "sha256": "a" * 64, "status": "verified"},
            "allowed_paths": ["fix.txt"],
            "commit": {"sha": self.sha, "message": "fix: verified"},
            "artifact_metadata": {"run_id": "run-1"},
        }
        self.plan_path.write_text("{}", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def test_local_commit_is_closed_default(self) -> None:
        report = delivery_status.build_report(
            self.repo, self.plan, self.plan_path, delivery_state="committed_local"
        )

        self.assertEqual("closed", report["status"], report)
        self.assertEqual("committed_local", report["delivery"]["state"])
        self.assertFalse(report["delivery"]["submitted_to_upstream"])

    def test_upstream_state_requires_separate_authorization(self) -> None:
        report = delivery_status.build_report(
            self.repo,
            self.plan,
            self.plan_path,
            delivery_state="submitted_upstream",
            remote_url="https://github.com/apache/doris.git",
            remote_ref="topic",
            pull_request_url="https://github.com/apache/doris/pull/1",
            external_delivery_confirmed=True,
            upstream_submission_authorized=False,
        )

        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("authorization" in blocker for blocker in report["blockers"]))


if __name__ == "__main__":
    unittest.main()
