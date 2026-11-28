import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(doctor, "inspect_agent_cli", return_value=({"status": "ready", "expected_version": "0.5.0"}, "")):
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

    def test_requires_java_home_to_select_jdk_17(self):
        def fake_command(*args: str) -> tuple[int, str]:
            if args[-1] == "-version":
                if args[0] == "/jdk-23/bin/java":
                    return 0, 'openjdk version "23.0.2"'
                return 0, 'openjdk version "17.0.18"'
            return 0, ""

        with patch.object(doctor.shutil, "which", return_value="/path/java"), \
                patch.object(doctor, "command", side_effect=fake_command), \
                patch.dict("os.environ", {"JAVA_HOME": "/jdk-23"}, clear=False):
            runtime, blockers = doctor.inspect_runtime(None, None, None)

        self.assertEqual("incompatible", runtime["jdk"]["status"])
        self.assertEqual(17, runtime["jdk"]["major"])
        self.assertEqual(23, runtime["jdk"]["java_home_major"])
        self.assertIn("JAVA_HOME must select JDK 17", blockers[0])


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
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {"mode": "patch_manifest"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("manifest_ready", report["authoritative_stage"])
            self.assertIn("CANDIDATE_CYCLE_ACTION=prepare", report["next_command"])
            self.assertEqual(["inputs_bound", "manifest_ready"], report["completed_gates"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_investigation_only_manifest_cannot_enter_candidate_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {
                "mode": "investigation_only",
                "blocked_reasons": ["no high-confidence allowed production files were found"],
            })

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("blocked", report["status"])
            self.assertEqual("manifest_blocked", report["authoritative_stage"])
            self.assertEqual(["no high-confidence allowed production files were found"], report["blockers"])
            self.assertEqual("", report["next_command"])
            self.assertNotIn("candidate", report["next_action"].lower())

    def test_ambiguous_manifest_status_requests_one_reviewed_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {
                "mode": "investigation_only",
                "blocked_reasons": [
                    "localization_ambiguous: human selection required between candidate groups"
                ],
                "localization": {
                    "decision": "ambiguous",
                    "candidate_groups": [
                        {"group_id": "localization-aaaaaaaaaaaa", "files": ["be/src/a.cpp"]},
                        {"group_id": "localization-bbbbbbbbbbbb", "files": ["be/src/b.cpp"]},
                    ],
                    "selected_group_id": "",
                    "human_selection_required": True,
                },
                "allowed_files": [],
            })

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("blocked", report["status"])
            self.assertEqual("localization_review", report["authoritative_stage"])
            self.assertIn("LOCALIZATION_GROUP=<reviewed-group-id>", report["next_command"])
            self.assertNotIn("candidate-cycle", report["next_command"])
            self.assertFalse(report["human_token"]["required"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_manifest_status_preserves_all_completed_planning_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {"status": "patch_allowed"})
            write_json(run_dir / "context-pack/context-pack.json", {"files": []})
            write_json(run_dir / "spec-change/spec-change.json", {"status": "ready"})
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {"mode": "patch_manifest"})

            report = run_status.build_status(workspace, run_id)

            self.assertEqual(
                ["inputs_bound", "evidence_imported", "patch_plan_ready", "context_pack_ready", "spec_change_ready", "manifest_ready"],
                report["completed_gates"],
            )

    def test_interrupted_planning_resumes_at_first_missing_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "run-manifest.json", {"workflow": "patch_ready"})
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {"status": "patch_allowed"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("repo_index", report["authoritative_stage"])
            self.assertIn("repo-index", report["next_command"])
            self.assertEqual(["inputs_bound", "evidence_imported", "patch_plan_ready"], report["completed_gates"])

            index_dir = workspace / "repo-index"
            for name in ("files.jsonl", "symbols.jsonl", "tests.jsonl"):
                (index_dir / name).parent.mkdir(parents=True, exist_ok=True)
                (index_dir / name).write_text("", encoding="utf-8")
            write_json(index_dir / "summary.json", {"repo_dir": "/tmp/doris"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual('repo_index', report['authoritative_stage'])  # Legacy same-path data is insufficient.
            from scripts import build_repo_index
            repo = Path(tmp) / 'real-repo'
            repo.mkdir()
            (repo / 'fixture.cpp').write_text('int fixture() { return 1; }')
            for command in (['init', '-q'], ['add', '.'], ['-c', 'user.name=Fixture', '-c',
                    'user.email=fixture@example.invalid', 'commit', '-qm', 'baseline']):
                subprocess.run(['git', '-C', str(repo), *command], check=True, capture_output=True)
            head = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
            contract = json.loads((run_dir / 'repair-cycle-input.json').read_text())
            contract['repository'].update(path=str(repo.resolve()), base_ref=head, base_sha=head)
            write_json(run_dir / 'repair-cycle-input.json', contract)
            build_repo_index.build_index(repo, index_dir, 512, False, ['cpp'], True)
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("context_pack", report["authoritative_stage"])
            self.assertIn("cirrodata-context-pack", report["next_command"])
            self.assertNotIn("apply-patch-plan", report["next_command"])

    def test_repo_index_for_another_repository_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "run-manifest.json", {"workflow": "patch_ready"})
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {"status": "patch_allowed"})
            index_dir = workspace / "repo-index"
            for name in ("files.jsonl", "symbols.jsonl", "tests.jsonl"):
                (index_dir / name).parent.mkdir(parents=True, exist_ok=True)
                (index_dir / name).write_text("", encoding="utf-8")
            write_json(index_dir / "summary.json", {"repo_dir": "/tmp/another-doris"})

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("repo_index", report["authoritative_stage"])
            self.assertIn("repo-index", report["next_command"])

    def test_investigation_only_cannot_advance_to_spec_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "run-manifest.json", {"workflow": "investigation"})
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {
                "patch_permission": {
                    "status": "investigation_only",
                    "required_before_patch": ["expected_result", "actual_result"],
                },
            })
            write_json(run_dir / "context-pack/context-pack.json", {"files": []})

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("investigation_planning", report["authoritative_stage"])
            self.assertIn("investigation-note", report["next_command"])
            self.assertNotIn("spec-change", report["next_command"])
            self.assertFalse(report["worktree_mutation_allowed"])

    def test_completed_investigation_plan_stops_for_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "run-manifest.json", {"workflow": "investigation"})
            (run_dir / "evidence.yaml").write_text("status: imported_from_issue\n", encoding="utf-8")
            write_json(run_dir / "patch-plan.json", {
                "patch_permission": {
                    "status": "investigation_only",
                    "required_before_patch": ["expected_result", "actual_result"],
                },
            })
            write_json(run_dir / "context-pack/context-pack.json", {"files": []})
            write_json(run_dir / "investigation-plan.json", {"status": "evidence_required"})

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("blocked", report["status"])
            self.assertEqual("investigation_required", report["authoritative_stage"])
            self.assertEqual(["expected_result", "actual_result"], report["blockers"])
            self.assertEqual("", report["next_command"])
            self.assertIn("investigation_planned", report["completed_gates"])

    def test_executor_ready_requires_token_before_worktree_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-execution/patch-execution-report.json", {"status": "ready", "errors": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("human_approval_required", report["status"])
            self.assertEqual("executor", report["human_token"]["kind"])
            self.assertFalse(report["worktree_mutation_allowed"])
            self.assertIn("PATCH_EXECUTOR_APPROVAL_TOKEN=<reviewed-token>", report["next_command"])

    def test_candidate_repair_status_exposes_classified_blocker(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "agent-patch-loop/attempts/attempt-01-decision.json", {
                "status": "quality_blocked_repairable",
                "next_action": "repair_once",
                "candidate_generation": {"attempt": {
                    "status": "quality_blocked_repairable",
                    "quality_blockers": [{
                        "code": "required_test_uncovered",
                        "failure_category": "test_coverage_missing",
                        "classification": "repairable",
                        "message": "required regression is not covered",
                    }],
                }},
            })

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("candidate_repair", report["authoritative_stage"])
            self.assertEqual(
                ["test_coverage_missing/required_test_uncovered: required regression is not covered"],
                report["blockers"],
            )
            self.assertIn("CANDIDATE_CYCLE_ACTION=repair", report["next_command"])

    def test_runtime_blocker_has_deterministic_preflight_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {
                "status": "environment_blocked", "errors": ["regression_framework_jar: missing jar"],
                "blocker_codes": ["missing_build_artifact"],
            })
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("environment_blocked", report["status"])
            self.assertIn("test-runtime-preflight", report["next_command"])
            self.assertIn("REGRESSION_FRAMEWORK_JAR=<regression-framework-jar>", report["next_command"])
            self.assertIn("build the affected Doris module", report["next_action"])
            self.assertFalse(report["worktree_mutation_allowed"])
            self.assertNotIn("patch_executed", report["completed_gates"])

    def test_runtime_deploy_blocker_requests_explicit_runtime_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {
                "status": "environment_blocked",
                "errors": ["fe_deployed_artifact: path=, resolved="],
                "blocker_codes": ["missing_deployed_artifact", "deployed_artifact_mismatch"],
            })

            report = run_status.build_status(workspace, run_id)

            self.assertIn("RUNTIME_ROOT=<deployed-runtime-root>", report["next_command"])
            self.assertIn("deploy the matching artifact", report["next_action"])

    def test_runtime_ready_preserves_inputs_for_verification_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-execution/patch-execution-report.json", {"status": "applied"})
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {
                "status": "ready",
                "environment": {
                    "java_home": "/jdk-17",
                    "regression_framework_jar": "/runtime/regression-test/lib/regression.jar",
                },
                "artifacts": {
                    "fe": {"deployed": {"resolved_path": "/runtime/fe/lib/doris-fe.jar"}},
                },
            })

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("runtime_ready", report["authoritative_stage"])
            self.assertIn("JAVA_HOME=/jdk-17", report["next_command"])
            self.assertIn("REGRESSION_FRAMEWORK_JAR=/runtime/regression-test/lib/regression.jar", report["next_command"])
            self.assertIn("RUNTIME_ROOT=/runtime", report["next_command"])

    def test_early_runtime_check_does_not_imply_patch_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-apply/patch-edit-manifest.json", {"mode": "patch_manifest"})
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {"status": "ready"})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("manifest_ready", report["authoritative_stage"])
            self.assertIn("runtime_prechecked", report["completed_gates"])
            self.assertNotIn("patch_executed", report["completed_gates"])
            self.assertNotIn("candidate_reviewed", report["completed_gates"])
            self.assertNotIn("patch-executor-verify-flow", report["next_command"])

    def test_early_runtime_check_cannot_skip_executor_approval_or_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "test-runtime/test-runtime-preflight.json", {"status": "ready"})
            for execution_status in ("ready", "rolled_back"):
                write_json(run_dir / "patch-execution/patch-execution-report.json", {"status": execution_status})
                report = run_status.build_status(workspace, run_id)
                self.assertNotIn("patch_executed", report["completed_gates"])
                self.assertNotIn("patch-executor-verify-flow", report["next_command"])
                if execution_status == "ready":
                    self.assertTrue(report["human_token"]["required"])
                    self.assertEqual("executor_review", report["authoritative_stage"])
                else:
                    self.assertEqual("blocked", report["status"])

    def test_verified_run_resumes_at_commit_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            write_json(run_dir / "patch-verification/patch-verification-report.json", {"status": "issue_verified", "errors": []})
            report = run_status.build_status(workspace, run_id)
            self.assertEqual("verified", report["authoritative_stage"])
            self.assertIn("commit-plan-preflight", report["next_command"])

    def test_failed_verification_only_offers_read_only_rollback_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace, run_id, run_dir = self.prepare(Path(tmp))
            rollback = run_dir / "patch-execution/rollback.patch"
            rollback.parent.mkdir(parents=True, exist_ok=True)
            rollback.write_text("patch", encoding="utf-8")
            write_json(run_dir / "patch-verification/patch-verification-report.json", {
                "status": "validation_failed",
                "errors": ["required tests failed"],
                "rollback": {"patch": str(rollback)},
            })

            report = run_status.build_status(workspace, run_id)

            self.assertEqual("verification_failed", report["authoritative_stage"])
            self.assertIn("apply --check -R", report["next_command"])
            self.assertFalse(report["worktree_mutation_allowed"])
            self.assertFalse(report["human_token"]["required"])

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
