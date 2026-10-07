from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import patch_verifier, run_manifest


class PatchVerifierTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test User")
        (self.repo / "allowed.txt").write_text("before\n", encoding="utf-8")
        (self.repo / "compat.cpp").write_text("portable baseline\n", encoding="utf-8")
        self.git("add", "allowed.txt")
        self.git("add", "compat.cpp")
        self.git("commit", "-m", "initial")
        (self.repo / "allowed.txt").write_text("after\n", encoding="utf-8")

        self.run_dir = self.root / "runs" / "run-001"
        self.run_dir.mkdir(parents=True)
        state = run_manifest.collect_repo_state(str(self.repo), "HEAD")
        self.run_manifest_path = self.run_dir / "run-manifest.json"
        self.run_manifest_path.write_text(json.dumps({
            "schema_version": "cirrodata.run-manifest/v1",
            "run_id": "run-001",
            "workflow": "test",
            "query": "verify",
            "query_sha256": run_manifest.sha256_text("verify"),
            "created_at": "2026-07-17T00:00:00Z",
            "updated_at": "2026-07-17T00:00:00Z",
            "repo": state,
            "repo_checkpoints": [],
            "generator": {"name": "test", "version": "1"},
        }), encoding="utf-8")
        metadata = self.metadata
        required = "regression-test/suites/query_p0/test_case.groovy"
        self.manifest = {
            "schema_version": "cirrodata.patch-edit-manifest/v1",
            "artifact_metadata": metadata("patch_edit_manifest"),
            "allowed_files": ["allowed.txt"],
            "allowed_test_files": [],
            "required_tests": [required],
        }
        after_sha = hashlib.sha256((self.repo / "allowed.txt").read_bytes()).hexdigest()
        self.execution = {
            "schema_version": "cirrodata.patch-execution/v1",
            "artifact_metadata": metadata("patch_execution"),
            "status": "applied",
            "execute_requested": True,
            "approval": {"matched": True},
            "errors": [],
            "repository": {
                "path": str(self.repo), "base_ref": "HEAD", "post_state_sha256": state["state_sha256"],
                "post_worktree": [{"path": "allowed.txt", "exists": True, "sha256": after_sha}],
            },
            "patch": {"paths": ["allowed.txt"]},
            "after": [{"path": "allowed.txt", "sha256": after_sha}],
            "rollback": {"patch": "rollback.patch"},
        }
        self.test_report = {
            "schema_version": "cirrodata.test-execution/v1",
            "artifact_metadata": metadata("test_execution"),
            "repo_dir": str(self.repo),
            "dry_run": False,
            "preflight_only": False,
            "summary": {"status": "passed", "total_executed": 1, "failure_types": {"none": 1}},
            "results": [{"path": required, "status": "passed", "failure_summary": {"type": "none"}}],
        }
        self.runtime_report = {
            "schema_version": "cirrodata.test-runtime/v2",
            "artifact_metadata": metadata("test_runtime_preflight"),
            "status": "ready",
            "repository": str(self.repo),
            "patch_scope": {"source": "patch_execution", "paths": ["allowed.txt"], "modules": []},
            "artifacts": {},
            "decision": {"can_execute_required_tests": True},
            "errors": [],
            "blocker_codes": [],
        }

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def git(self, *args: str) -> str:
        proc = subprocess.run(["git", "-C", str(self.repo), *args], check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return proc.stdout

    def metadata(self, artifact_type: str) -> dict:
        return {
            "schema_version": "cirrodata.artifact-metadata/v1",
            "run_id": "run-001",
            "artifact_type": artifact_type,
            "generated_at": "2026-07-17T00:00:00Z",
            "producer": {"name": "test", "version": "1"},
            "run_manifest": str(self.run_manifest_path),
            "repo_state_sha256": "",
            "parent_artifacts": [],
            "lineage_status": "bound",
        }

    def verify(self, drift_declaration: dict | None = None) -> dict:
        return patch_verifier.build_report(
            repo=self.repo.resolve(),
            manifest=self.manifest,
            execution=self.execution,
            runtime_report=self.runtime_report,
            test_report=self.test_report,
            drift_declaration=drift_declaration,
        )

    def bind_reproduction_sources(self) -> tuple[str, str]:
        paths = []
        for name in ("before.json", "after.json"):
            path = self.run_dir / name
            path.write_text("{}\n", encoding="utf-8")
            self.test_report["artifact_metadata"]["parent_artifacts"].append({
                "path": str(path), "exists": True,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size": path.stat().st_size,
            })
            paths.append(str(path))
        return paths[0], paths[1]

    def bind_parent_file(self, name: str, content: str) -> str:
        path = self.run_dir / name
        path.write_text(content, encoding="utf-8")
        self.test_report["artifact_metadata"]["parent_artifacts"].append({
            "path": str(path), "exists": True,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size": path.stat().st_size,
        })
        return str(path)

    def test_exact_required_tests_without_reproduction_are_contractually_verified(self) -> None:
        report = self.verify()
        self.assertEqual("contractually_verified", report["status"], report)
        self.assertTrue(report["decision"]["contract_verified"])
        self.assertFalse(report["decision"]["patch_verified"])

    def test_regression_authoring_contract_requires_test_patch_and_lifecycle_evidence(self) -> None:
        required = self.manifest["required_tests"][0]
        self.manifest["allowed_test_files"] = [required]
        self.manifest["regression_test_policy"] = {
            "action": "modify_existing",
            "decision_source": "inferred_existing_required_test",
            "test_files": [required],
            "expected_output_files": ["regression-test/data/query_p0/test_case.out"],
            "not_required_reason": "",
            "validation": "fail_before_pass_after",
        }

        report = self.verify()

        self.assertEqual("blocked", report["status"], report)
        failures = {item["name"] for item in report["checks"] if item["status"] == "failure"}
        self.assertIn("regression_test_patch", failures)
        self.assertIn("regression_test_fail_before_pass_after", failures)

    def test_regression_lifecycle_accepts_bound_same_test_logs(self) -> None:
        required = self.manifest["required_tests"][0]
        command = "./run-regression-test.sh --run -s test_case"
        patch_sha = "a" * 64
        before_source = self.bind_parent_file("before.json", "{}\n")
        after_source = self.bind_parent_file("after.json", "{}\n")
        before_log = self.bind_parent_file("before.log", "failed\n")
        after_log = self.bind_parent_file("after.log", "passed\n")
        self.manifest.update({
            "schema_version": "cirrodata.patch-edit-manifest/v2",
            "allowed_test_files": [required],
            "regression_test_policy": {
                "action": "modify_existing", "decision_source": "declarative_rule",
                "rule_ids": ["rule-1"], "test_files": [required], "expected_output_files": [],
                "golden_output": "none", "waiver": {},
                "validation": "same_test_fail_before_pass_after",
            },
        })
        self.execution["patch"]["paths"].append(required)
        self.execution["patch"]["sha256"] = patch_sha
        self.test_report["schema_version"] = "cirrodata.test-execution/v2"
        self.test_report["results"][0].update({
            "role": "required_test",
            "command": "./run-regression-test.sh --run -d regression-test/suites/query_p0 -s test_case",
        })
        self.test_report["regression_lifecycle"] = {
            "status": "captured", "test_path": required, "command": command,
            "base_ref": "HEAD", "candidate_patch_sha256": patch_sha,
            "before": {
                "status": "failed", "source": before_source, "log_path": before_log,
                "log_sha256": hashlib.sha256(Path(before_log).read_bytes()).hexdigest(),
            },
            "after": {
                "status": "passed", "source": after_source, "log_path": after_log,
                "log_sha256": hashlib.sha256(Path(after_log).read_bytes()).hexdigest(),
            },
        }
        self.test_report["issue_reproduction"] = {
            "status": "captured", "case_id": "issue-regression",
            "before": {
                "phase": "before", "case_id": "issue-regression", "status": "reproduced",
                "command": command, "expected": "test fails before fix", "actual": "failed",
                "evidence_refs": [before_log], "source": before_source,
            },
            "after": {
                "phase": "after", "case_id": "issue-regression", "status": "resolved",
                "command": command, "expected": "test passes after fix", "actual": "passed",
                "evidence_refs": [after_log], "source": after_source,
            },
        }

        report = self.verify()

        checks = {item["name"]: item for item in report["checks"]}
        self.assertEqual("pass", checks["regression_test_fail_before_pass_after"]["status"], report)
        self.assertEqual("pass", checks["issue_reproduction"]["status"], report)

        resolved_base = "b" * 40
        self.execution["repository"]["head_sha"] = resolved_base
        self.test_report["regression_lifecycle"]["base_ref"] = resolved_base
        resolved = self.verify()
        resolved_checks = {item["name"]: item for item in resolved["checks"]}
        self.assertEqual("pass", resolved_checks["regression_test_fail_before_pass_after"]["status"], resolved)
        self.test_report["regression_lifecycle"]["base_ref"] = "HEAD"

        self.test_report["issue_reproduction"]["after"]["command"] = "./run-regression-test.sh --run -s other_case"
        mismatched = self.verify()
        mismatched_checks = {item["name"]: item for item in mismatched["checks"]}
        self.assertEqual("failure", mismatched_checks["regression_test_fail_before_pass_after"]["status"])
        self.test_report["issue_reproduction"]["after"]["command"] = command

        self.test_report["regression_lifecycle"]["before"]["log_sha256"] = "f" * 64
        tampered = self.verify()
        tampered_checks = {item["name"]: item for item in tampered["checks"]}
        self.assertEqual("failure", tampered_checks["regression_test_fail_before_pass_after"]["status"])

    def test_bound_before_after_reproduction_is_issue_verified(self) -> None:
        before_source, after_source = self.bind_reproduction_sources()
        self.test_report["schema_version"] = "cirrodata.test-execution/v2"
        self.test_report["results"][0]["role"] = "required_test"
        self.test_report["issue_reproduction"] = {
            "status": "captured", "case_id": "issue-1",
            "before": {"phase": "before", "case_id": "issue-1", "status": "reproduced", "command": "sql", "expected": "error", "actual": "error", "evidence_refs": ["before.log"], "source": before_source},
            "after": {"phase": "after", "case_id": "issue-1", "status": "resolved", "command": "sql", "expected": "success", "actual": "success", "evidence_refs": ["after.log"], "source": after_source},
        }
        report = self.verify()
        self.assertEqual("issue_verified", report["status"], report)
        self.assertTrue(report["decision"]["issue_reproduction_verified"])
        self.assertTrue(report["decision"]["commit_allowed"])

    def test_still_reproduced_after_patch_fails_validation(self) -> None:
        before_source, after_source = self.bind_reproduction_sources()
        self.test_report["schema_version"] = "cirrodata.test-execution/v2"
        self.test_report["results"][0]["role"] = "required_test"
        self.test_report["issue_reproduction"] = {
            "status": "captured", "case_id": "issue-1",
            "before": {"phase": "before", "case_id": "issue-1", "status": "reproduced", "command": "sql", "expected": "error", "actual": "error", "evidence_refs": ["before.log"], "source": before_source},
            "after": {"phase": "after", "case_id": "issue-1", "status": "still_reproduced", "command": "sql", "expected": "success", "actual": "error", "evidence_refs": ["after.log"], "source": after_source},
        }
        report = self.verify()
        self.assertEqual("validation_failed", report["status"])

    def test_unbound_reproduction_sources_are_blocked(self) -> None:
        self.test_report["schema_version"] = "cirrodata.test-execution/v2"
        self.test_report["results"][0]["role"] = "required_test"
        self.test_report["issue_reproduction"] = {
            "status": "captured", "case_id": "issue-1",
            "before": {"phase": "before", "case_id": "issue-1", "status": "reproduced", "command": "sql", "expected": "error", "actual": "error", "evidence_refs": ["before.log"], "source": "/tmp/unbound-before.json"},
            "after": {"phase": "after", "case_id": "issue-1", "status": "resolved", "command": "sql", "expected": "success", "actual": "success", "evidence_refs": ["after.log"], "source": "/tmp/unbound-after.json"},
        }
        report = self.verify()
        self.assertEqual("blocked", report["status"])
        self.assertFalse(report["decision"]["commit_allowed"])

    def test_extra_test_is_blocked(self) -> None:
        self.test_report["results"].append({"path": "regression-test/suites/other.groovy", "status": "passed"})
        self.test_report["summary"]["total_executed"] = 2
        report = self.verify()
        self.assertEqual("blocked", report["status"])
        self.assertIn("required_test_set", {item["name"] for item in report["checks"] if item["status"] == "failure"})

    def test_repository_drift_is_detected(self) -> None:
        (self.repo / "allowed.txt").write_text("drifted\n", encoding="utf-8")
        report = self.verify()
        self.assertEqual("repository_drifted", report["status"])

    def test_exact_human_declared_compatibility_drift_is_accepted(self) -> None:
        compat = self.repo / "compat.cpp"
        expected_sha = hashlib.sha256(compat.read_bytes()).hexdigest()
        compat.write_text("portable local adjustment\n", encoding="utf-8")
        current_sha = hashlib.sha256(compat.read_bytes()).hexdigest()
        report = self.verify({
            "schema_version": "cirrodata.repository-drift-declaration/v1",
            "reviewer": "operator-1",
            "entries": [{
                "path": "compat.cpp",
                "disposition": "declared_compatibility_change",
                "expected_sha256": expected_sha,
                "current_sha256": current_sha,
                "reason": "local toolchain compatibility only",
            }],
        })

        self.assertEqual("contractually_verified", report["status"], report)
        self.assertEqual("accepted", report["compatibility_drift"]["status"])

    def test_compatibility_declaration_does_not_hide_undeclared_drift(self) -> None:
        compat = self.repo / "compat.cpp"
        expected_sha = hashlib.sha256(compat.read_bytes()).hexdigest()
        compat.write_text("portable local adjustment\n", encoding="utf-8")
        current_sha = hashlib.sha256(compat.read_bytes()).hexdigest()
        (self.repo / "unknown.txt").write_text("unknown\n", encoding="utf-8")
        report = self.verify({
            "schema_version": "cirrodata.repository-drift-declaration/v1",
            "reviewer": "operator-1",
            "entries": [{
                "path": "compat.cpp",
                "disposition": "declared_compatibility_change",
                "expected_sha256": expected_sha,
                "current_sha256": current_sha,
                "reason": "local toolchain compatibility only",
            }],
        })

        self.assertEqual("repository_drifted", report["status"])
        self.assertEqual("rejected", report["compatibility_drift"]["status"])

    def test_candidate_path_cannot_be_declared_as_compatibility_drift(self) -> None:
        (self.repo / "allowed.txt").write_text("candidate drift\n", encoding="utf-8")
        current_sha = hashlib.sha256((self.repo / "allowed.txt").read_bytes()).hexdigest()
        report = self.verify({
            "schema_version": "cirrodata.repository-drift-declaration/v1",
            "reviewer": "operator-1",
            "entries": [{
                "path": "allowed.txt",
                "disposition": "declared_compatibility_change",
                "expected_sha256": current_sha,
                "current_sha256": current_sha,
                "reason": "must not bypass Candidate scope",
            }],
        })

        self.assertEqual("repository_drifted", report["status"])
        self.assertIn("overlaps Candidate patch", " ".join(report["compatibility_drift"]["errors"]))

    def test_environment_failure_is_distinct(self) -> None:
        self.test_report["summary"].update({"status": "failed", "failure_types": {"environment_or_external_dependency": 1}})
        self.test_report["results"][0].update({"status": "failed", "failure_summary": {"type": "environment_or_external_dependency"}})
        report = self.verify()
        self.assertEqual("environment_blocked", report["status"])

    def test_unapplied_execution_is_blocked_even_when_tests_fail(self) -> None:
        self.execution["status"] = "ready"
        self.test_report["summary"].update({"status": "failed", "failure_types": {"environment_or_external_dependency": 1}})
        self.test_report["results"][0].update({"status": "failed", "failure_summary": {"type": "environment_or_external_dependency"}})
        report = self.verify()
        self.assertEqual("blocked", report["status"])

    def test_runtime_blocker_prevents_verification(self) -> None:
        self.runtime_report.update({
            "status": "environment_blocked",
            "decision": {"can_execute_required_tests": False},
            "errors": ["fe_artifact_hash: mismatch"],
            "blocker_codes": ["deployed_artifact_mismatch"],
        })
        report = self.verify()
        self.assertEqual("environment_blocked", report["status"])

    def test_runtime_blocker_allows_manifest_test_subset(self) -> None:
        second_required = "regression-test/suites/query_p0/test_second.groovy"
        self.manifest["required_tests"].append(second_required)
        self.runtime_report.update({
            "status": "environment_blocked",
            "decision": {"can_execute_required_tests": False},
            "errors": ["regression framework unavailable"],
            "blocker_codes": ["missing_regression_runtime"],
        })

        report = self.verify()

        self.assertEqual("environment_blocked", report["status"])
        checks = {item["name"]: item for item in report["checks"]}
        self.assertEqual("pass", checks["required_test_set"]["status"])
        self.assertEqual("failure", checks["required_test_completion"]["status"])
        self.assertIn(second_required, checks["required_test_completion"]["detail"])

    def test_runtime_blocker_does_not_allow_unexpected_test(self) -> None:
        self.runtime_report.update({
            "status": "environment_blocked",
            "decision": {"can_execute_required_tests": False},
            "errors": ["regression framework unavailable"],
            "blocker_codes": ["missing_regression_runtime"],
        })
        self.test_report["results"].append({"path": "regression-test/suites/unexpected.groovy", "status": "passed"})
        self.test_report["summary"]["total_executed"] = 2

        report = self.verify()

        self.assertEqual("blocked", report["status"])
        checks = {item["name"]: item for item in report["checks"]}
        self.assertEqual("failure", checks["required_test_set"]["status"])

    def test_runtime_scope_must_match_executed_patch(self) -> None:
        self.runtime_report["patch_scope"]["paths"] = ["other.txt"]
        report = self.verify()
        self.assertEqual("blocked", report["status"])


if __name__ == "__main__":
    unittest.main()
