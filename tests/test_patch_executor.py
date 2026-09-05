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

from scripts import artifact_metadata, patch_executor, run_manifest, validate_artifact_contract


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
        self.proposal_path = self.run_dir / "patch-proposal" / "patch-proposal.json"
        self.proposal_path.parent.mkdir()
        self.quality_path = self.run_dir / "candidate-quality" / "candidate-quality-report.json"
        self.quality_path.parent.mkdir()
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
        if not self.proposal_path.is_file():
            self.write_bound_proposal(patch)
        if not self.quality_path.is_file():
            self.write_bound_quality(patch)
        args = [
            "--repo-dir", str(self.repo),
            "--manifest", str(self.manifest_path),
            "--proposal", str(self.proposal_path),
            "--quality-report", str(self.quality_path),
            "--patch", str(patch),
            "--output-dir", str(self.output_dir),
            "--force",
            *extra,
        ]
        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.run_manifest_path)}, clear=False):
            return patch_executor.main(args)

    def write_bound_proposal(
        self,
        patch: Path,
        *,
        status: str = "ready_for_review",
        attempt_aware: bool = False,
        attempt_number: int = 1,
    ) -> None:
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest_sha = artifact_metadata.sha256_file(self.manifest_path)
        patch_sha = artifact_metadata.sha256_file(patch)
        proposal = {
            "schema_version": "cirrodata.patch-proposal/v3" if attempt_aware else "cirrodata.patch-proposal/v2",
            "proposal_version": "test",
            "decision": "propose_patch",
            "status": status,
            "root_cause": "test cause",
            "evidence_refs": ["test evidence"],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "modifications": [],
            "semantic_change": {"before": "one", "after": "two", "invariants": []},
            "expected_tests": [],
            "correspondence": {},
            "binding": {
                "run_id": "run-001",
                "repo_path": str(self.repo),
                "base_ref": "HEAD",
                "head_sha": self.git("rev-parse", "HEAD").strip(),
                "repo_state_sha256": manifest["artifact_metadata"]["repo_state_sha256"],
                "manifest_sha256": manifest_sha,
                "candidate_patch_sha256": patch_sha,
            },
            "candidate_patch": {"path": str(patch), "sha256": patch_sha},
            "human_review_required": True,
            "blockers": [],
            "inputs": {},
            "artifact_metadata": {
                "schema_version": "cirrodata.artifact-metadata/v1",
                "run_id": "run-001",
                "artifact_type": "patch_proposal",
                "generated_at": "2026-07-15T00:00:00Z",
                "producer": {"name": "test", "version": "1"},
                "run_manifest": str(self.run_manifest_path),
                "repo_state_sha256": manifest["artifact_metadata"]["repo_state_sha256"],
                "parent_artifacts": [
                    {
                        "path": str(self.manifest_path),
                        "exists": True,
                        "sha256": manifest_sha,
                        "size": self.manifest_path.stat().st_size,
                        "run_id": "run-001",
                        "schema_version": "cirrodata.patch-edit-manifest/v1",
                    },
                    {
                        "path": str(patch),
                        "exists": True,
                        "sha256": patch_sha,
                        "size": patch.stat().st_size,
                    },
                ],
                "lineage_status": "bound",
            },
        }
        if attempt_aware:
            proposal.update({
                "attempt": {
                    "attempt_id": "a" * 64, "attempt_number": attempt_number,
                    "manifest_sha256": manifest_sha, "input_artifact_hashes": {},
                    "previous_attempt_sha256": "" if attempt_number == 1 else "b" * 64,
                    "repairs_used": attempt_number - 1, "max_repairs": 1,
                },
                "semantic_items": [], "test_coverage": [],
                "repairability": {"status": "none", "repairs_used": 0, "max_repairs": 1},
                "blocker_details": [],
            })
        self.proposal_path.write_text(json.dumps(proposal), encoding="utf-8")

    def write_bound_quality(self, patch: Path, *, status: str = "passed", attempt_aware: bool = False) -> None:
        proposal_sha = artifact_metadata.sha256_file(self.proposal_path)
        manifest_sha = artifact_metadata.sha256_file(self.manifest_path)
        patch_sha = artifact_metadata.sha256_file(patch)
        payload = {
            "gate_version": "test",
            "status": status,
            "run_id": "run-001",
            "repository": {"path": str(self.repo), "base_ref": "HEAD", "head_sha": self.git("rev-parse", "HEAD").strip()},
            "proposal": {"path": str(self.proposal_path), "sha256": proposal_sha, "status": "ready_for_review"},
            "manifest": {"path": str(self.manifest_path), "sha256": manifest_sha},
            "candidate_patch": {"path": str(patch), "sha256": patch_sha, "paths": patch_executor.parse_patch_paths(patch.read_text(encoding="utf-8"))},
            "checks": [],
            "evidence": [],
            "semantic_test_coverage": [],
            "decision": {
                "executor_allowed": status == "passed",
                "human_review_required": True,
                **({"repairability": "none" if status == "passed" else "terminal"} if attempt_aware else {}),
            },
            "blockers": [] if status == "passed" else ["quality blocked"],
            "inputs": {},
        }
        if attempt_aware:
            payload["attempt"] = json.loads(self.proposal_path.read_text(encoding="utf-8"))["attempt"]
            payload["blocker_details"] = []
        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.run_manifest_path)}, clear=False):
            payload = artifact_metadata.attach_artifact_metadata(
                payload,
                schema_version="cirrodata.candidate-quality/v2" if attempt_aware else "cirrodata.candidate-quality/v1",
                artifact_type="candidate_quality_report",
                producer_name="test",
                producer_version="1",
                output_path=self.quality_path,
                parent_paths=[str(self.proposal_path), str(self.manifest_path), str(patch)],
            )
        self.quality_path.write_text(json.dumps(payload), encoding="utf-8")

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

    def test_manifest_rejects_unmapped_required_test_trace(self) -> None:
        self.write_bound_manifest(["allowed.txt"])
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        required = "regression-test/suites/query_p0/test_issue.groovy"
        manifest["required_tests"] = [required]
        manifest["localization"] = {
            "decision": "resolved",
            "selected_group_id": "localization-aaaaaaaaaaaa",
        }
        manifest["localization_trace"] = {
            "required_test_mappings": [{"test_path": required}],
            "unmapped_required_tests": [required],
        }

        with self.assertRaisesRegex(
            patch_executor.PatchExecutorError, "unmapped required tests"
        ):
            patch_executor.validate_manifest(manifest)

    def test_manifest_accepts_required_compound_scope(self) -> None:
        self.write_bound_manifest(["allowed.txt"])
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest["localization"] = {
            "decision": "required_compound_scope",
            "selected_group_id": "localization-aaaaaaaaaaaa",
        }

        scope = patch_executor.validate_manifest(manifest)

        self.assertEqual(["allowed.txt"], scope["allowed_files"])

    def test_manifest_rejects_trace_test_set_drift(self) -> None:
        self.write_bound_manifest(["allowed.txt"])
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest["required_tests"] = [
            "regression-test/suites/query_p0/test_issue.groovy"
        ]
        manifest["localization"] = {
            "decision": "resolved",
            "selected_group_id": "localization-aaaaaaaaaaaa",
        }
        manifest["localization_trace"] = {
            "required_test_mappings": [],
            "unmapped_required_tests": [],
        }

        with self.assertRaisesRegex(
            patch_executor.PatchExecutorError,
            "localization trace test mapping must exactly match required_tests",
        ):
            patch_executor.validate_manifest(manifest)

    def test_preflight_accepts_attempt_bound_v3_contract(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(patch, attempt_aware=True)
        self.write_bound_quality(patch, attempt_aware=True)

        self.assertEqual(self.execute(patch), 0)
        report = self.read_report()
        self.assertEqual("ready", report["status"])
        self.assertEqual("a" * 64, report["proposal"]["attempt_id"])
        self.assertEqual("cirrodata.candidate-quality/v2", report["quality_gate"]["schema_version"])

    def test_preflight_accepts_single_repair_attempt_two(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(patch, attempt_aware=True, attempt_number=2)
        self.write_bound_quality(patch, attempt_aware=True)

        self.assertEqual(self.execute(patch), 0)
        self.assertEqual("ready", self.read_report()["status"])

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
        self.write_bound_proposal(patch)
        self.write_bound_quality(patch)

        proc = subprocess.run(
            [
                "make", "patch-executor-preflight",
                f"PYTHON={sys.executable}",
                "RUN_ID=run-001",
                f"RUN_DIR={self.run_dir}",
                f"RUN_MANIFEST={self.run_manifest_path}",
                f"CIRRODATA_REPO={self.repo}",
                f"PATCH_EDIT_MANIFEST={self.manifest_path}",
                f"PATCH_PROPOSAL_JSON={self.proposal_path}",
                f"CANDIDATE_QUALITY_REPORT={self.quality_path}",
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

    def test_missing_or_blocked_proposal_is_rejected(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(patch, status="blocked")

        self.assertEqual(self.execute(patch), 2)
        self.assertTrue(any("proposal status is not executable" in error for error in self.read_report()["errors"]))

    def test_missing_proposal_is_rejected(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        missing = self.run_dir / "missing-proposal.json"
        args = [
            "--repo-dir", str(self.repo),
            "--manifest", str(self.manifest_path),
            "--proposal", str(missing),
            "--patch", str(patch),
            "--output-dir", str(self.output_dir),
            "--force",
        ]

        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.run_manifest_path)}, clear=False):
            self.assertEqual(patch_executor.main(args), 2)

        self.assertTrue(any("patch proposal not found" in error for error in self.read_report()["errors"]))

    def test_proposal_patch_hash_mismatch_is_rejected(self) -> None:
        generated = self.make_patch("allowed.txt", "two\n")
        patch = self.root / "first.patch"
        patch.write_bytes(generated.read_bytes())
        other_patch = self.make_patch("allowed.txt", "three\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(other_patch)

        self.assertEqual(self.execute(patch), 2)
        self.assertTrue(any("patch SHA-256" in error for error in self.read_report()["errors"]))

    def test_approval_token_changes_when_proposal_changes(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(patch)
        self.assertEqual(self.execute(patch), 0)
        first_token = self.read_report()["approval"]["expected_token"]

        proposal = json.loads(self.proposal_path.read_text(encoding="utf-8"))
        proposal["root_cause"] = "reviewed wording"
        self.proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
        self.assertEqual(self.execute(patch), 2)
        self.assertTrue(any("quality" in error for error in self.read_report()["errors"]))

        self.write_bound_quality(patch)
        self.assertEqual(self.execute(patch), 0)
        second_token = self.read_report()["approval"]["expected_token"]

        self.assertNotEqual(first_token, second_token)

    def test_blocked_candidate_quality_is_rejected(self) -> None:
        patch = self.make_patch("allowed.txt", "two\n")
        self.write_bound_manifest(["allowed.txt"])
        self.write_bound_proposal(patch)
        self.write_bound_quality(patch, status="blocked")

        self.assertEqual(self.execute(patch), 2)
        self.assertTrue(any("quality status is not executable" in error for error in self.read_report()["errors"]))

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
