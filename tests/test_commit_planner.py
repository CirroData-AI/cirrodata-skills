from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import commit_planner, run_manifest


class CommitPlannerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        self.git("init")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test User")
        (self.repo / "allowed.txt").write_text("before\n", encoding="utf-8")
        self.git("add", "allowed.txt")
        self.git("commit", "-m", "initial")
        (self.repo / "allowed.txt").write_text("after\n", encoding="utf-8")
        self.verification_path = Path(self.temp.name) / "verification.json"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def verification(self) -> dict:
        digest = hashlib.sha256((self.repo / "allowed.txt").read_bytes()).hexdigest()
        payload = {
            "status": "issue_verified",
            "decision": {"patch_verified": True, "issue_reproduction_verified": True, "commit_allowed": True},
            "repository": {"path": str(self.repo), "base_ref": "HEAD"},
            "file_snapshots": [{"path": "allowed.txt", "sha256": digest}],
        }
        self.verification_path.write_text(json.dumps(payload), encoding="utf-8")
        return payload

    def test_exact_verified_change_is_ready(self) -> None:
        plan = commit_planner.build_plan(self.repo, self.verification(), self.verification_path, "fix: verified")
        self.assertEqual("ready", plan["status"], plan)
        self.assertEqual(["allowed.txt"], plan["allowed_paths"])
        self.assertTrue(plan["approval"]["required"])
        self.assertTrue(plan["approval"]["expected_token"])

    def test_unrelated_change_blocks_plan(self) -> None:
        (self.repo / "other.txt").write_text("other\n", encoding="utf-8")
        plan = commit_planner.build_plan(self.repo, self.verification(), self.verification_path, "fix: verified")
        self.assertEqual("blocked", plan["status"])
        self.assertEqual(["other.txt"], plan["unrelated_paths"])
        self.assertFalse(plan["approval"]["required"])
        self.assertEqual("", plan["approval"]["expected_token"])

    def test_contract_only_verification_never_issues_token(self) -> None:
        verification = self.verification()
        verification["status"] = "contractually_verified"
        verification["decision"] = {"patch_verified": False, "issue_reproduction_verified": False, "commit_allowed": False}
        self.verification_path.write_text(json.dumps(verification), encoding="utf-8")
        plan = commit_planner.build_plan(self.repo, verification, self.verification_path, "fix: verified")
        self.assertEqual("blocked", plan["status"])
        self.assertEqual("", plan["approval"]["expected_token"])

    def test_token_binds_message(self) -> None:
        first = commit_planner.approval_token("a", "b", "one")
        second = commit_planner.approval_token("a", "b", "two")
        self.assertNotEqual(first, second)

    def test_repository_mismatch_blocks_plan(self) -> None:
        verification = self.verification()
        verification["repository"]["path"] = str(Path(self.temp.name) / "another-repo")
        self.verification_path.write_text(json.dumps(verification), encoding="utf-8")
        plan = commit_planner.build_plan(self.repo, verification, self.verification_path, "fix: verified")
        self.assertEqual("blocked", plan["status"])
        self.assertTrue(any("repository mismatch" in item for item in plan["blockers"]))

    def test_execute_plan_commits_only_verified_path(self) -> None:
        plan = commit_planner.build_plan(self.repo, self.verification(), self.verification_path, "fix: verified")
        result = commit_planner.execute_plan(self.repo, plan, plan["approval"]["expected_token"])
        self.assertEqual(result["sha"], self.git("rev-parse", "HEAD").strip())
        self.assertEqual("allowed.txt", self.git("show", "--pretty=", "--name-only", "HEAD").strip())

    def test_execute_plan_rejects_wrong_token_without_staging(self) -> None:
        plan = commit_planner.build_plan(self.repo, self.verification(), self.verification_path, "fix: verified")
        with self.assertRaisesRegex(commit_planner.CommitPlanError, "approval token"):
            commit_planner.execute_plan(self.repo, plan, "wrong")
        self.assertEqual("", self.git("diff", "--cached", "--name-only"))


if __name__ == "__main__":
    unittest.main()
