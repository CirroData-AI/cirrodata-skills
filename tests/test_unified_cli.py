import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills import doctor, run_status


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


class DoctorTest(unittest.TestCase):
    def make_product(self, base: Path) -> tuple[Path, dict[str, tuple[Path, str]]]:
        root = base / "bundle"
        (root / "skills" / "doris-repair-cycle").mkdir(parents=True)
        (root / "skills" / "doris-repair-cycle" / "SKILL.md").write_text("skill", encoding="utf-8")
        profiles: dict[str, tuple[Path, str]] = {}
        for runtime in ("codex", "hermes"):
            target = base / f"{runtime}-skills"
            installed = target / "doris-repair-cycle"
            installed.mkdir(parents=True)
            (installed / "SKILL.md").write_text("skill", encoding="utf-8")
            (installed / ".cirrodata-install.json").write_text(
                json.dumps({"product_version": "0.5.0", "runtime": runtime, "mode": "copy"}),
                encoding="utf-8",
            )
            profiles[runtime] = (target, "copy")
        return root, profiles

    def make_repo(self, base: Path) -> Path:
        repo = base / "doris"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
        (repo / "README").write_text("base\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "README"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
        return repo

    def test_distinguishes_product_input_and_environment_blockers(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root, profiles = self.make_product(base)
            common = dict(
                root=root, version="0.5.0", skill_names=["doris-repair-cycle"],
                install_profiles=profiles, agent_runtime="auto", base_ref="HEAD", regression_jar=None,
            )
            missing_install = {name: (base / f"missing-{name}", mode) for name, (_path, mode) in profiles.items()}
            product = doctor.build_report(**{**common, "install_profiles": missing_install}, repo=None, runtime_root=None)
            self.assertEqual("product_installation_blocked", product["status"])
            input_report = doctor.build_report(**common, repo=None, runtime_root=None)
            self.assertEqual("input_blocked", input_report["status"])
            repo = self.make_repo(base)
            environment = doctor.build_report(**common, repo=repo, runtime_root=base / "missing-runtime")
            self.assertEqual("environment_blocked", environment["status"])
            self.assertTrue(environment["read_only"])


class RunStatusTest(unittest.TestCase):
    def prepare(self, base: Path) -> tuple[Path, str, Path]:
        workspace = base / "workspace"
        run_id = "issue-123-v1"
        run_dir = workspace / "runs" / run_id
        write_json(run_dir / "repair-cycle-input.json", {
            "run_id": run_id,
            "workspace": str(workspace.resolve()),
            "repository": {"path": "/tmp/doris", "base_ref": "origin/branch-3.1", "head_sha": "abc"},
        })
        return workspace, run_id, run_dir

    def test_missing_run_is_input_blocked_without_creating_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "absent"
            report = run_status.build_status(workspace, "issue-123-v1")
            self.assertEqual("input_blocked", report["status"])
            self.assertFalse(workspace.exists())

    def test_manifest_resumes_with_candidate_prepare(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {"status": "ready"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("manifest_ready", report["authoritative_stage"])
            self.assertIn("CANDIDATE_CYCLE_ACTION=prepare", report["next_command"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_interrupted_planning_resumes_at_first_missing_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "run-manifest.json", {"workflow": "patch_ready"})
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {"status": "patch_allowed"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("context_pack", report["authoritative_stage"])
            self.assertIn("cirrodata-context-pack", report["next_command"])
            self.assertNotIn("apply-patch-plan", report["next_command"])

    def test_executor_ready_requires_token_before_worktree_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-execution/patch-execution-report.json", {"status": "ready", "errors": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("human_approval_required", report["status"])
            self.assertEqual("executor", report["human_token"]["kind"])
            self.assertFalse(report["worktree_mutation_allowed"])
            self.assertIn("PATCH_EXECUTOR_APPROVAL_TOKEN=<reviewed-token>", report["next_command"])

    def test_runtime_blocker_has_deterministic_preflight_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {
                "status": "environment_blocked", "errors": ["missing jar"], "blocker_codes": ["missing_build_artifact"],
            })
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("environment_blocked", report["status"])
            self.assertIn("test-runtime-preflight", report["next_command"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_verified_run_resumes_at_commit_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-verification/patch-verification-report.json", {"status": "issue_verified", "errors": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("verified", report["authoritative_stage"])
            self.assertIn("commit-plan-preflight", report["next_command"])

    def test_commit_review_requires_distinct_commit_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "commit-plan/commit-plan.json", {"status": "ready", "blockers": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("commit", report["human_token"]["kind"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_closed_delivery_has_no_next_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "delivery-status/delivery-status.json", {"status": "closed", "blockers": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("closed", report["status"])
            self.assertEqual("", report["next_command"])

    def test_cross_run_authoritative_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-verification/patch-verification-report.json", {
                "status": "issue_verified", "artifact_metadata": {"run_id": "another-run"},
            })
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("artifact_identity_drift", report["authoritative_stage"])
            self.assertEqual("input_blocked", report["status"])
            self.assertEqual("", report["next_command"])


if __name__ == "__main__":
    unittest.main()
