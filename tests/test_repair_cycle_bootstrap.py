from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills import repair_cycle_bootstrap as bootstrap


class RepairCycleBootstrapTest(unittest.TestCase):
    def init_repo(self, root: Path) -> tuple[Path, str]:
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
        (repo / "source.cpp").write_text("int value = 1;\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "source.cpp"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
        head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        return repo, head

    def inputs(self, root: Path, run_id: str) -> tuple[Path, Path]:
        workspace = root / "workspace"
        evidence = workspace / "inputs" / run_id / "issue.md"
        evidence.parent.mkdir(parents=True)
        evidence.write_text("reviewed issue evidence\n", encoding="utf-8")
        return workspace, evidence

    def test_clean_explicit_inputs_create_and_verify_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, _ = self.init_repo(root)
            run_id = "issue-1-hermes-v1"
            workspace, evidence = self.inputs(root, run_id)
            output = bootstrap.create_contract(
                workspace_value=str(workspace),
                run_id=run_id,
                repo_value=str(repo),
                base_ref="HEAD",
                query="issue summary",
                evidence_values=[str(evidence)],
                control_root_value=str(root / "bundle"),
            )
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual("ready", payload["status"])
            self.assertFalse(payload["source_policy"]["filesystem_discovery_allowed"])
            self.assertEqual(output, bootstrap.verify_contract(
                workspace_value=str(workspace), run_id=run_id, repo_value=str(repo), base_ref="HEAD"
            ))

    def test_evidence_outside_current_input_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, _ = self.init_repo(root)
            workspace = root / "workspace"
            old_run = workspace / "runs" / "old" / "issue.md"
            old_run.parent.mkdir(parents=True)
            old_run.write_text("old answer\n", encoding="utf-8")
            with self.assertRaisesRegex(bootstrap.BootstrapError, "must be inside"):
                bootstrap.create_contract(
                    workspace_value=str(workspace), run_id="issue-1-hermes-v1",
                    repo_value=str(repo), base_ref="HEAD", query="issue summary",
                    evidence_values=[str(old_run)], control_root_value=str(root / "bundle"),
                )

    def test_dirty_worktree_is_rejected_before_run_creation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, _ = self.init_repo(root)
            run_id = "issue-1-hermes-v1"
            workspace, evidence = self.inputs(root, run_id)
            (repo / "source.cpp").write_text("int value = 2;\n", encoding="utf-8")
            with self.assertRaisesRegex(bootstrap.BootstrapError, "must be clean"):
                bootstrap.create_contract(
                    workspace_value=str(workspace), run_id=run_id, repo_value=str(repo),
                    base_ref="HEAD", query="issue summary", evidence_values=[str(evidence)],
                    control_root_value=str(root / "bundle"),
                )
            self.assertFalse((workspace / "runs" / run_id).exists())

    def test_resume_check_detects_evidence_and_repository_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, _ = self.init_repo(root)
            run_id = "issue-1-hermes-v1"
            workspace, evidence = self.inputs(root, run_id)
            bootstrap.create_contract(
                workspace_value=str(workspace), run_id=run_id, repo_value=str(repo), base_ref="HEAD",
                query="issue summary", evidence_values=[str(evidence)], control_root_value=str(root / "bundle"),
            )
            evidence.write_text("changed evidence\n", encoding="utf-8")
            with self.assertRaisesRegex(bootstrap.BootstrapError, "hash or size drifted"):
                bootstrap.verify_contract(
                    workspace_value=str(workspace), run_id=run_id, repo_value=str(repo), base_ref="HEAD"
                )

    def test_existing_run_is_not_reused_implicitly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo, _ = self.init_repo(root)
            run_id = "issue-1-hermes-v1"
            workspace, evidence = self.inputs(root, run_id)
            run_dir = workspace / "runs" / run_id
            run_dir.mkdir(parents=True)
            (run_dir / "old-candidate.patch").write_text("old\n", encoding="utf-8")
            with self.assertRaisesRegex(bootstrap.BootstrapError, "already has artifacts"):
                bootstrap.create_contract(
                    workspace_value=str(workspace), run_id=run_id, repo_value=str(repo),
                    base_ref="HEAD", query="issue summary", evidence_values=[str(evidence)],
                    control_root_value=str(root / "bundle"),
                )


if __name__ == "__main__":
    unittest.main()
