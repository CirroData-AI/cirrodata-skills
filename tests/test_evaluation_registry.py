import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cirrodata_skills import evaluation_registry as registry
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.cli import build_parser
from cirrodata_skills import replay_workflow


ROOT = Path(__file__).resolve().parents[1]


class EvaluationRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name).resolve()

    def freeze(self, case="case-a", family="family-a", exposure="screened_no_public_solution", branch="branch-3.1"):
        admission = self.workspace / f"{case}-admission.json"
        admission.write_text(json.dumps({
            "schema_version": "cirrodata.evaluation-admission/v1", "case_id": case,
            "family_id": family, "domain": "load", "branch": branch,
            "repository_commit": "a" * 40, "source_kind": "community",
            "exposure": exposure, "reviewer": "reviewer", "review_evidence": "review snapshot",
            "reproduction_ready": True,
        }))
        source = self.workspace / f"{case}-input.json"
        source.write_text(json.dumps({
            "schema_version": "cirrodata.localization-input/v1", "case_id": case,
            "description": "reproducible load failure", "reproduction": {"sql": "select 1"},
            "source_policy": {"historical_patch_available": False, "labels_available": False},
        }))
        return registry.freeze_input(ROOT, self.workspace, admission, source,
                                     ROOT / "evaluation/baselines/0.15.0/control.json")

    def test_first_input_cannot_be_overwritten(self):
        self.freeze()
        with self.assertRaisesRegex(QualificationError, "already exists"):
            self.freeze()

    def test_branch_replays_count_one_family(self):
        self.freeze()
        self.freeze("case-b", branch="branch-4.1")
        result = registry.summarize(ROOT, self.workspace)
        self.assertEqual(result["registered_cases"], 2)
        self.assertEqual(result["distinct_families"], 1)
        self.assertEqual(result["held_out_acceptance"], "not_evaluated")
        self.assertEqual(result["decisions"], {"not_predicted": 2})

    def test_development_contaminates_entire_family(self):
        self.freeze()
        self.freeze("case-b", branch="branch-4.1")
        registry.mark_development(ROOT, self.workspace, "case-a", "routing tuned")
        result = registry.summarize(ROOT, self.workspace)
        self.assertEqual(result["by_role"], {"development": {"cases": 2, "families": 1}})
        with self.assertRaises(QualificationError):
            registry.mark_development(ROOT, self.workspace, "case-a", "reverse")

    def test_public_solution_cannot_be_hidden_by_branch_replay(self):
        self.freeze(exposure="public_solution")
        self.freeze("case-b", branch="branch-4.1")
        self.assertEqual(registry.summarize(ROOT, self.workspace)["by_role"],
                         {"historical_qualification": {"cases": 2, "families": 1}})

    def test_unknown_exposure_remains_pending(self):
        self.freeze(exposure="unknown")
        self.assertIn("admission_pending", registry.summarize(ROOT, self.workspace)["by_role"])

    def test_tampered_receipt_is_rejected(self):
        self.freeze()
        path = self.workspace / "evaluation/cases/case-a/input.json"
        data = json.loads(path.read_text())
        data["payload"]["admission"]["exposure"] = "unknown"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(QualificationError, "integrity"):
            registry.summarize(ROOT, self.workspace)

    def test_unsafe_store_and_identifier_rejected(self):
        for workspace, case in ((ROOT, "case-a"), (self.workspace, "../escape")):
            with self.assertRaises(QualificationError):
                registry.case_directory(ROOT, workspace, case)

    def test_dirty_producer_rejected(self):
        record = self.freeze()
        with patch.object(registry, "run_git", side_effect=[record["payload"]["baseline"]["control_commit"], " M file"]):
            with self.assertRaisesRegex(QualificationError, "clean"):
                registry.freeze_prediction(ROOT, self.workspace, "case-a", self.workspace / "missing",
                                           self.workspace, self.workspace)

    def test_cli_requires_explicit_producer(self):
        args = build_parser().parse_args(["evaluation", "summary", "--workspace", str(self.workspace)])
        self.assertEqual(args.evaluation_command, "summary")

    def prediction_fixture(self):
        frozen = self.freeze()
        baseline = frozen["payload"]["baseline"]
        source_input = self.workspace / "inputs/case-a/input.yaml"
        source_input.parent.mkdir(parents=True)
        source_input.write_text(frozen["payload"]["input_text"])
        artifacts = []
        for name, body in (
            ("plan", {"schema_version": "cirrodata.patch-plan/v1", "task": {"target_branch": "branch-3.1"}}),
            ("context", {"schema_version": "cirrodata.context-pack/v1", "context_files": [], "context_budget": {"used_total_bytes": 0}}),
            ("manifest", {"schema_version": "cirrodata.patch-edit-manifest/v2", "allowed_files": [], "required_tests": [], "localization": {"decision": "insufficient"}}),
        ):
            body["artifact_metadata"] = {"run_id": "case-a", "lineage_status": "bound", "generated_at": registry.now_iso()}
            path = self.workspace / f"{name}.json"
            path.write_text(json.dumps(body))
            artifacts.append({"path": path.name, "sha256": registry.digest(path.read_bytes())})
        prediction = {
            "schema_version": "cirrodata.localization-prediction/v1", "case_id": "case-a",
            "generation": {"control_plane_commit": baseline["control_commit"], "control_plane_worktree_clean": True,
                           "localization_rules_sha256": baseline["localization_rules_sha256"], "repository": {"base_ref": "a" * 40}},
            "source_policy": {"labels_read_before_prediction": False, "historical_patch_used": False},
            "manifest": {"decision": "insufficient", "allowed_files": [], "required_tests": [], "worktree_unchanged_before_executor": True},
            "source_artifacts": artifacts, "outcome": {"blocker_category": "environment_blocked"},
        }
        path = self.workspace / "prediction.json"
        path.write_text(json.dumps(prediction))
        return path, baseline

    def test_first_prediction_preserves_blocker_and_rejects_overwrite(self):
        path, baseline = self.prediction_fixture()
        with patch.object(registry, "run_git", side_effect=lambda repo, *args: baseline["control_commit"] if args[0] == "rev-parse" else ""):
            registry.freeze_prediction(ROOT, self.workspace, "case-a", path, self.workspace, ROOT)
            with self.assertRaisesRegex(QualificationError, "already exists"):
                registry.freeze_prediction(ROOT, self.workspace, "case-a", path, self.workspace, ROOT)
        self.assertEqual(registry.summarize(ROOT, self.workspace)["blockers"], {"environment_blocked": 1})

    def test_changed_prediction_source_is_rejected(self):
        path, baseline = self.prediction_fixture()
        (self.workspace / "context.json").write_text("{}")
        with patch.object(registry, "run_git", side_effect=[baseline["control_commit"], ""]):
            with self.assertRaisesRegex(QualificationError, "hash mismatch"):
                registry.freeze_prediction(ROOT, self.workspace, "case-a", path, self.workspace, ROOT)

    def blocker_fixture(self):
        _, baseline = self.prediction_fixture()
        directory = self.workspace / "runs/case-a"
        directory.mkdir(parents=True)
        path = directory / "patch-planning-failure.json"
        path.write_text(json.dumps({
            "schema_version": "cirrodata.planning-failure/v1", "status": "blocked", "code": "PLANNING_FAILED",
            "base_ref": "a" * 40, "repository": str(self.workspace),
            "artifact_metadata": {"run_id": "case-a", "lineage_status": "bound", "generated_at": registry.now_iso()},
        }))
        return path, baseline

    def test_first_blocker_retained_and_cannot_be_replaced(self):
        _, baseline = self.blocker_fixture()
        with patch.object(registry, "run_git", side_effect=lambda repo, *args: baseline["control_commit"] if args[0] == "rev-parse" else ""), patch.object(registry, "verify_contract") as verify:
            registry.freeze_blocker(ROOT, self.workspace, "case-a", self.workspace, ROOT)
            verify.assert_called_once()
            with self.assertRaisesRegex(QualificationError, "already exists"):
                registry.freeze_blocker(ROOT, self.workspace, "case-a", self.workspace, ROOT)
        report = registry.summarize(ROOT, self.workspace)
        self.assertEqual(report["registered_cases"], 1)
        self.assertEqual(report["decisions"], {"planning_blocked": 1})
        self.assertTrue(report["cases"][0]["first_attempt_recorded"])
        self.assertFalse(report["cases"][0]["prediction_recorded"])

    def test_blocker_cannot_import_an_unbound_failure(self):
        path, baseline = self.blocker_fixture()
        failure = json.loads(path.read_text())
        failure["artifact_metadata"]["lineage_status"] = "unbound"
        path.write_text(json.dumps(failure))
        with patch.object(registry, "run_git", side_effect=[baseline["control_commit"], ""]):
            with self.assertRaisesRegex(QualificationError, "not bound"):
                registry.freeze_blocker(ROOT, self.workspace, "case-a", self.workspace, ROOT)

    def test_diagnostic_does_not_infer_semantic_failure_or_write(self):
        before = list(self.workspace.iterdir())
        explanation = {"report_hashes": {}, "localization": {"decision": "ambiguous"}}
        status = {"runtime": {"blocker_codes": ["node_unavailable"]}, "authoritative_stage": "preflight"}
        with patch.object(replay_workflow, "explain_run", return_value=explanation), patch.object(replay_workflow, "replay_status", return_value=status):
            report = replay_workflow.diagnose_run(ROOT, self.workspace, "case-a")
        self.assertFalse(report["automatic_mutation_authorized"])
        self.assertEqual(report["semantic_correctness"], "not_evaluated")
        self.assertEqual({item["category"] for item in report["observations"]},
                         {"environment_blocked", "evidence_incomplete", "scope_ambiguous"})
        self.assertEqual(list(self.workspace.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
