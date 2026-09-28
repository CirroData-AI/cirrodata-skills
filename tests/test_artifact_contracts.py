from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from scripts import artifact_metadata, validate_artifact_contract


ROOT = Path(__file__).resolve().parents[1]


class ArtifactContractTest(unittest.TestCase):
    def test_all_registered_schemas_are_valid_json(self) -> None:
        for schema_name in validate_artifact_contract.SCHEMA_FILES.values():
            with self.subTest(schema=schema_name):
                schema = json.loads((ROOT / "schemas" / schema_name).read_text(encoding="utf-8"))
                self.assertEqual(schema["type"], "object")

    def test_control_contract_schemas_are_registered_and_profiled(self) -> None:
        expected = {
            "cirrodata.repair-cycle-input/v1": ("bootstrap", "repair-cycle-input.json"),
            "cirrodata.repository-drift-declaration/v1": ("repository-drift", "repository-drift-declaration.json"),
            "cirrodata.run-manifest/v1": ("run-lineage", "run-manifest.json"),
            "cirrodata.artifact-inventory/v1": ("run-lineage", "artifact-inventory.json"),
            "cirrodata.artifact-metadata/v1": (None, None),
        }
        for version, (profile, artifact) in expected.items():
            self.assertIn(version, validate_artifact_contract.SCHEMA_FILES)
            if profile:
                self.assertIn(artifact, validate_artifact_contract.PROFILE_ARTIFACTS[profile])
        self.assertIn("repair-cycle-input.json", validate_artifact_contract.PROFILE_ARTIFACTS["core"])
        self.assertIn("cirrodata.patch-edit-manifest/v2", validate_artifact_contract.SCHEMA_FILES)
        self.assertIn("cirrodata.project-config/v1", validate_artifact_contract.SCHEMA_FILES)
        self.assertIn("cirrodata.issue-draft/v1", validate_artifact_contract.SCHEMA_FILES)
        self.assertIn("cirrodata.issue-draft/v2", validate_artifact_contract.SCHEMA_FILES)
        self.assertIn("cirrodata.task-diagnostic/v1", validate_artifact_contract.SCHEMA_FILES)

    def test_issue_intake_contracts_are_standalone_and_strict(self) -> None:
        samples = ({
            "schema_version": "cirrodata.project-config/v1", "repository": "/tmp/doris",
            "base_ref": "origin/branch-3.1", "configured_at": "2026-09-23T00:00:00Z",
        }, {
            "schema_version": "cirrodata.issue-draft/v1", "run_id": "issue-123-v1",
            "created_at": "2026-09-23T00:00:00Z", "updated_at": "2026-09-23T00:00:00Z",
            "issue_ref": "internal#123", "fields": {
                "description": "wrong result", "reproduction": "select 1", "actual": "1",
                "expected": "0", "version": "3.1",
            }, "attachments": [],
        }, {
            "schema_version": "cirrodata.issue-draft/v2", "run_id": "issue-123-v2",
            "created_at": "2026-09-27T00:00:00Z", "updated_at": "2026-09-27T00:00:00Z",
            "issue_ref": "internal#123", "problem_type": "load", "validation_purpose": "historical_replay",
            "evidence_kinds": ["reproduction_sql", "baseline_commit"], "revision_count": 0, "fields": {
                "description": "load result changed", "reproduction": "LOAD DATA ...", "actual": "short",
                "expected": "full", "version": "3.1",
            }, "attachments": [],
        })
        for payload in samples:
            with self.subTest(schema=payload["schema_version"]), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "contract.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                result = validate_artifact_contract.validate_path(path, ROOT / "schemas")
                self.assertEqual("pass", result["status"], result)
                payload["unexpected"] = True
                path.write_text(json.dumps(payload), encoding="utf-8")
                result = validate_artifact_contract.validate_path(path, ROOT / "schemas")
                self.assertEqual("failure", result["status"], result)
                payload.pop("unexpected")

    def test_manifest_v1_remains_readable_and_v2_requires_regression_policy(self) -> None:
        base = {
            "script_version": "test", "mode": "patch_manifest",
            "patch_permission": {"status": "patch_allowed"},
            "allowed_files": ["be/src/example.cpp"], "allowed_test_files": [],
            "forbidden_files": [], "required_tests": [], "inputs": {},
        }
        for schema_version, expected in (
            ("cirrodata.patch-edit-manifest/v1", "pass"),
            ("cirrodata.patch-edit-manifest/v2", "failure"),
        ):
            with self.subTest(schema_version=schema_version), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "manifest.json"
                payload = artifact_metadata.attach_artifact_metadata(
                    dict(base), schema_version=schema_version, artifact_type="patch_edit_manifest",
                    producer_name="test", producer_version="1", output_path=path,
                )
                path.write_text(json.dumps(payload), encoding="utf-8")
                result = validate_artifact_contract.validate_path(path, ROOT / "schemas")
                self.assertEqual(expected, result["status"], result)

    def test_test_execution_v2_accepts_absent_or_bound_regression_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lifecycles = {
                "absent": {"status": "not_provided", "test_path": "", "before": {}, "after": {}},
                "captured": {
                    "status": "captured", "test_path": "regression-test/suites/a.groovy",
                    "command": "run a", "base_ref": "abc", "candidate_patch_sha256": "a" * 64,
                    "before": {"status": "failed", "log_sha256": "b" * 64, "log_path": "/tmp/before.log", "source": "/tmp/before.json"},
                    "after": {"status": "passed", "log_sha256": "c" * 64, "log_path": "/tmp/after.log", "source": "/tmp/after.json"},
                },
            }
            for name, lifecycle in lifecycles.items():
                with self.subTest(lifecycle=name):
                    path = root / f"{name}.json"
                    payload = artifact_metadata.attach_artifact_metadata(
                        {
                            "version": "test", "repo_dir": "/tmp/repo", "selected_tests_file": "selected.json",
                            "tiers_requested": ["fast"], "dry_run": False,
                            "summary": {"status": "passed", "total_executed": 1},
                            "results": [{"path": "regression-test/suites/a.groovy", "status": "passed", "role": "required_test"}],
                            "issue_reproduction": {"status": "not_provided", "case_id": "", "before": {}, "after": {}},
                            "regression_lifecycle": lifecycle,
                        },
                        schema_version="cirrodata.test-execution/v2", artifact_type="test_execution",
                        producer_name="test", producer_version="1", output_path=path,
                    )
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    result = validate_artifact_contract.validate_path(path, ROOT / "schemas")
                    self.assertEqual("pass", result["status"], result)

    def test_repository_drift_declaration_rejects_uncontracted_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "repository-drift-declaration.json"
            path.write_text(json.dumps({
                "schema_version": "cirrodata.repository-drift-declaration/v1",
                "reviewer": "operator",
                "entries": [{
                    "path": "be/src/example.cpp",
                    "disposition": "declared_compatibility_change",
                    "expected_sha256": "a" * 64,
                    "current_sha256": "b" * 64,
                    "reason": "compiler compatibility",
                    "unreviewed_escape": True,
                }],
            }), encoding="utf-8")
            result = validate_artifact_contract.validate_path(path, ROOT / "schemas")
        self.assertEqual("failure", result["status"])
        self.assertTrue(any("Additional properties" in error for error in result["errors"]), result)

    def test_fallback_validator_accepts_patch_plan_contract(self) -> None:
        payload = artifact_metadata.attach_artifact_metadata(
            {
                "version": "test",
                "task": {},
                "evidence": {},
                "patch_permission": {"status": "investigation_only"},
                "inputs": {},
            },
            schema_version="cirrodata.patch-plan/v1",
            artifact_type="patch_plan",
            producer_name="test",
            producer_version="1",
            output_path=None,
        )

        self.assertEqual(validate_artifact_contract.fallback_validate(payload), [])

    def test_validator_rejects_missing_metadata(self) -> None:
        errors = validate_artifact_contract.fallback_validate({
            "schema_version": "cirrodata.patch-plan/v1",
            "version": "test",
            "task": {},
            "evidence": {},
            "patch_permission": {},
            "inputs": {},
        })

        self.assertTrue(any("artifact_metadata" in error for error in errors))

    def test_validate_path_reports_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "patch-plan.json"
            payload = artifact_metadata.attach_artifact_metadata(
                {
                    "version": "test",
                    "task": {},
                    "evidence": {},
                    "context_to_read": {},
                    "validation_plan": {},
                    "patch_permission": {"status": "blocked"},
                    "inputs": {},
                },
                schema_version="cirrodata.patch-plan/v1",
                artifact_type="patch_plan",
                producer_name="test",
                producer_version="1",
                output_path=path,
            )
            path.write_text(json.dumps(payload), encoding="utf-8")

            result = validate_artifact_contract.validate_path(path, ROOT / "schemas")

        self.assertEqual(result["status"], "pass", result)

    def test_validate_path_detects_parent_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            parent = root / "parent.json"
            parent.write_text('{"value": 1}', encoding="utf-8")
            path = root / "patch-plan.json"
            payload = artifact_metadata.attach_artifact_metadata(
                {"version": "test", "task": {}, "evidence": {}, "patch_permission": {"status": "blocked"}, "inputs": {}},
                schema_version="cirrodata.patch-plan/v1",
                artifact_type="patch_plan",
                producer_name="test",
                producer_version="1",
                output_path=path,
                parent_paths=[str(parent)],
            )
            path.write_text(json.dumps(payload), encoding="utf-8")
            parent.write_text('{"value": 2}', encoding="utf-8")

            result = validate_artifact_contract.validate_path(path, ROOT / "schemas")

        self.assertEqual(result["status"], "failure", result)
        self.assertTrue(any("sha256 mismatch" in error for error in result["errors"]), result)

    def test_validator_accepts_yaml_evidence_contract(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evidence.yaml"
            payload = artifact_metadata.attach_artifact_metadata(
                {"evidence": {"reproduction": {"status": "unknown", "source": "test"}}},
                schema_version="cirrodata.evidence/v1",
                artifact_type="evidence",
                producer_name="test",
                producer_version="1",
                output_path=path,
            )
            import yaml

            path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")

            result = validate_artifact_contract.validate_path(path, ROOT / "schemas")

        self.assertEqual(result["status"], "pass", result)

    def test_ambiguous_manifest_schema_forbids_editable_production_files(self) -> None:
        for schema_version in ("cirrodata.patch-edit-manifest/v1", "cirrodata.patch-edit-manifest/v2"):
            with self.subTest(schema_version=schema_version), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "patch-edit-manifest.json"
                body = {
                    "script_version": "test",
                    "mode": "investigation_only",
                    "patch_permission": {"status": "patch_allowed"},
                    "localization": {
                        "decision": "ambiguous",
                        "candidate_groups": [],
                        "selected_group_id": "",
                        "human_selection_required": True,
                        "ambiguity_score_gap": 10,
                        "ambiguous_group_ids": ["localization-a", "localization-b"],
                    },
                    "allowed_files": ["be/src/should-not-be-editable.cpp"],
                    "allowed_test_files": [],
                    "forbidden_files": [],
                    "required_tests": [],
                    "inputs": {},
                }
                if schema_version.endswith("/v2"):
                    body["regression_test_policy"] = {
                        "action": "required", "decision_source": "missing_declarative_policy",
                        "rule_ids": [], "test_files": [], "expected_output_files": [],
                        "golden_output": "auto", "waiver": {"reason": "", "reviewer": "", "reviewed_at": ""},
                        "validation": "not_applicable",
                    }
                payload = artifact_metadata.attach_artifact_metadata(
                    body, schema_version=schema_version, artifact_type="patch_edit_manifest",
                    producer_name="test", producer_version="1", output_path=path,
                )
                path.write_text(json.dumps(payload), encoding="utf-8")

                result = validate_artifact_contract.validate_path(path, ROOT / "schemas")

            self.assertEqual("failure", result["status"], result)
            self.assertTrue(any("expected to be empty" in error for error in result["errors"]), result)

    def test_strict_profile_reports_missing_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            status = validate_artifact_contract.main([
                "--run-dir", temp,
                "--schema-dir", str(ROOT / "schemas"),
                "--strict",
                "--profile", "patch-ready",
            ])

        self.assertEqual(status, 1)

    def test_strict_profile_rejects_unbound_legacy_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            path = run_dir / "patch-plan.json"
            path.write_text(json.dumps({
                "artifact_metadata": {
                    "run_id": "legacy-unscoped",
                    "lineage_status": "unbound",
                }
            }), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("core", run_dir)

        self.assertTrue(any("requires bound run lineage" in error for result in results for error in result["errors"]))

    def test_profile_scoped_discovery_excludes_later_stage_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            proposal = run_dir / "patch-proposal" / "patch-proposal.json"
            execution = run_dir / "patch-execution" / "patch-execution-report.json"
            proposal.parent.mkdir(parents=True)
            execution.parent.mkdir(parents=True)
            proposal.write_text("{}", encoding="utf-8")
            execution.write_text("{}", encoding="utf-8")

            profile_paths = validate_artifact_contract.discover_run_artifacts(run_dir, "patch-proposed")
            full_run_paths = validate_artifact_contract.discover_run_artifacts(run_dir)

        self.assertIn(str(proposal), profile_paths)
        self.assertNotIn(str(execution), profile_paths)
        self.assertIn(str(execution), full_run_paths)

    def test_patch_verified_profile_rejects_non_verified_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            report = run_dir / "patch-verification" / "patch-verification-report.json"
            report.parent.mkdir(parents=True)
            report.write_text(json.dumps({"status": "environment_blocked"}), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("patch-verified", run_dir)

        self.assertEqual(1, len(results))
        self.assertIn("actual=environment_blocked", results[0]["errors"][0])

    def test_new_profiles_enforce_semantic_status(self) -> None:
        cases = [
            ("patch-proposed", "patch-proposal/patch-proposal.json", "blocked", "ready_for_review"),
            ("test-runtime-ready", "test-runtime/test-runtime-preflight.json", "environment_blocked", "ready"),
            ("commit-ready", "commit-plan/commit-plan.json", "blocked", "ready"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for profile, relative, rejected, accepted in cases:
                with self.subTest(profile=profile):
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(json.dumps({"status": rejected}), encoding="utf-8")
                    self.assertGreaterEqual(len(validate_artifact_contract.profile_semantic_results(profile, root)), 1)
                    accepted_payload = {"status": accepted}
                    if profile == "test-runtime-ready":
                        accepted_payload.update({
                            "schema_version": "cirrodata.test-runtime/v2",
                            "patch_scope": {"modules": []},
                            "artifacts": {},
                            "blocker_codes": [],
                        })
                    path.write_text(json.dumps(accepted_payload), encoding="utf-8")
                    self.assertEqual([], validate_artifact_contract.profile_semantic_results(profile, root))

    def test_patch_proposed_v2_rejects_contaminated_source_policy(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "patch-proposal" / "patch-proposal.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({
                "schema_version": "cirrodata.patch-proposal/v2",
                "status": "ready_for_review",
                "decision": "propose_patch",
                "candidate_patch": {"path": "candidate.patch", "sha256": "a" * 64},
                "blockers": [],
                "source_policy": {"historical_fix_used": True, "prior_run_candidate_used": False},
            }), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("patch-proposed", root)

        self.assertTrue(any("contaminated" in error for result in results for error in result["errors"]))

    def test_runtime_profile_requires_hash_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "test-runtime/test-runtime-preflight.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({
                "schema_version": "cirrodata.test-runtime/v2",
                "status": "ready",
                "patch_scope": {"modules": ["fe"]},
                "artifacts": {"fe": {"hash_match": False, "fresh": True}},
                "blocker_codes": [],
            }), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("test-runtime-ready", root)

        self.assertEqual(1, len(results))
        self.assertIn("module: fe", results[0]["errors"][0])

    def test_runtime_v1_profile_remains_backward_compatible(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "test-runtime/test-runtime-preflight.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({
                "schema_version": "cirrodata.test-runtime/v1",
                "status": "ready",
            }), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("test-runtime-ready", root)

        self.assertEqual([], results)

    def test_run_closed_rejects_upstream_state_without_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "delivery-status/delivery-status.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({
                "status": "closed",
                "delivery": {
                    "state": "submitted_upstream",
                    "default_stop": "committed_local",
                    "remote_url": "https://github.com/apache/doris.git",
                    "remote_ref": "topic",
                    "pull_request_url": "",
                    "external_delivery_confirmed": True,
                    "upstream_submission_authorized": False,
                    "submitted_to_upstream": True,
                },
            }), encoding="utf-8")

            results = validate_artifact_contract.profile_semantic_results("run-closed", root)

        self.assertTrue(any("authorization" in error for result in results for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
