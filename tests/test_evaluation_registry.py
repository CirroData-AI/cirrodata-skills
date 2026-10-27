import json
import tempfile
import unittest
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from cirrodata_skills import evaluation_registry as registry
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.cli import build_parser, main
from cirrodata_skills import replay_workflow
from scripts import validate_artifact_contract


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
        # Unit receipts bind the current fixture producer, not a historical
        # cohort's immutable rule hashes. Historical baseline files stay intact.
        baseline = json.loads((ROOT / 'evaluation/baselines/0.15.0/control.json').read_text())
        baseline['localization_rules_sha256'] = registry.digest((ROOT / 'knowledge-map/localization-rules.yaml').read_bytes())
        baseline['branch_overlays_sha256'] = registry.digest((ROOT / 'knowledge-map/branch-overlays.yaml').read_bytes())
        baseline_path = self.workspace / f'{case}-fixture-control.json'
        baseline_path.write_text(json.dumps(baseline))
        return registry.freeze_input(ROOT, self.workspace, admission, source, baseline_path)

    def test_changed_rules_still_reject_a_frozen_producer(self):
        record = self.freeze()
        baseline = {**record['payload']['baseline'], 'localization_rules_sha256': '0' * 64}
        with patch.object(registry, 'run_git', side_effect=[baseline['control_commit'], '']):
            with self.assertRaisesRegex(QualificationError, 'differ from frozen baseline'):
                registry.require_producer(ROOT, baseline)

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

    def first_result(self, case="case-a", family="family-a", exposure="unknown", branch="branch-3.1"):
        self.freeze(case, family, exposure, branch)
        destination = self.workspace / "evaluation/cases" / case
        registry.receipt(destination / "prediction.json", {
            "kind": "first_prediction_blocked",
            "input_receipt_sha256": registry.digest((destination / "input.json").read_bytes()),
            "failure": {"code": "BRANCH_MAPPING_PENDING"}, "source_artifact": {},
            "control_plane_commit": "b" * 40, "candidate_execution_evaluated": False,
        })
        return destination

    def review_fixture(self, case="case-a", exposure="screened_no_public_solution", version="confirmed"):
        destination = self.workspace / "evaluation/cases" / case
        directory = self.workspace / "reviews"
        directory.mkdir(exist_ok=True)
        evidence = directory / "public-snapshot.md"
        evidence.write_text("Controlled review fixture: inspect exposure and exact branch applicability.\n")
        previous = sorted((destination / "admission-reviews").glob("*.json"))
        value = {
            "schema_version": "cirrodata.evaluation-admission-review/v1", "case_id": case,
            "input_receipt_sha256": registry.digest((destination / "input.json").read_bytes()),
            "first_result_receipt_sha256": registry.digest((destination / "prediction.json").read_bytes()),
            "previous_review_receipt_sha256": registry.digest(previous[-1].read_bytes()) if previous else None,
            "exposure": exposure, "reproduction_ready": True, "version_applicability": version,
            "reviewer": "controlled-test-reviewer", "rationale": "Controlled fixture, not a real eligibility approval.",
            "evidence": [{"path": evidence.name, "sha256": registry.digest(evidence.read_bytes())}],
        }
        path = directory / "review.json"
        path.write_text(json.dumps(value))
        return path

    def test_review_advances_unknown_without_overwriting_first_records(self):
        destination = self.first_result()
        original = {name: (destination / name).read_bytes() for name in ("input.json", "prediction.json")}
        path = self.review_fixture()
        registry.review_admission(ROOT, self.workspace, "case-a", path)
        row = registry.summarize(ROOT, self.workspace)["cases"][0]
        self.assertEqual(row["initial_admission"]["exposure"], "unknown")
        self.assertEqual(row["effective_admission"]["exposure"], "screened_no_public_solution")
        self.assertEqual(row["role"], "independent_candidate")
        self.assertEqual(row["decision"], "planning_blocked")
        self.assertEqual(row["admission_review"]["count"], 1)
        self.assertEqual(row["initial_admission"]["review_evidence"], "review snapshot")
        self.assertEqual(row["effective_admission"]["review_evidence"], json.loads(path.read_text())["rationale"])
        self.assertEqual(row["admission_review"]["latest_evidence"], json.loads(path.read_text())["evidence"])
        self.assertFalse(row["prediction_recorded"])
        self.assertTrue(row["first_attempt_recorded"])
        for name, raw in original.items():
            self.assertEqual(raw, (destination / name).read_bytes())
        # Review evidence is embedded; deleting its original copy does not lose the audit.
        (path.parent / "public-snapshot.md").unlink()
        self.assertEqual(registry.summarize(ROOT, self.workspace)["held_out_acceptance"], "not_evaluated")

    def test_review_chain_is_append_only_and_rejects_stale_parent(self):
        destination = self.first_result()
        path = self.review_fixture()
        registry.review_admission(ROOT, self.workspace, "case-a", path)
        first = (destination / "admission-reviews/000001.json").read_bytes()
        with self.assertRaisesRegex(QualificationError, "parent mismatch"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture(version="not_applicable"))
        row = registry.summarize(ROOT, self.workspace)["cases"][0]
        self.assertEqual(row["role"], "version_inapplicable")
        self.assertEqual(row["admission_review"]["count"], 2)
        self.assertEqual(first, (destination / "admission-reviews/000001.json").read_bytes())
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture(version="confirmed"))
        self.assertEqual(registry.summarize(ROOT, self.workspace)["cases"][0]["role"], "independent_candidate")

    def test_review_public_exposure_downgrades_other_branch_and_cannot_be_reversed(self):
        self.first_result()
        self.first_result("case-b", branch="branch-4.1", exposure="screened_no_public_solution")
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture(exposure="public_solution"))
        result = registry.summarize(ROOT, self.workspace)
        self.assertEqual(result["by_role"], {"historical_qualification": {"cases": 2, "families": 1}})
        with self.assertRaisesRegex(QualificationError, "cannot be reversed"):
            registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture())
        registry.review_admission(ROOT, self.workspace, "case-b", self.review_fixture("case-b"))
        self.assertNotIn("independent_candidate", registry.summarize(ROOT, self.workspace)["by_role"])

    def test_public_exclusion_is_final_even_when_version_is_unknown(self):
        self.first_result()
        registry.review_admission(ROOT, self.workspace, "case-a",
                                  self.review_fixture(exposure="public_solution", version="unknown"))
        row = registry.summarize(ROOT, self.workspace)["cases"][0]
        self.assertEqual(row["admission_decision"], "excluded_public_or_historical")
        self.assertEqual(row["effective_admission"]["version_applicability"], "unknown")
        self.assertEqual(row["initial_admission"]["exposure"], "unknown")

    def test_unreviewed_legacy_unknown_case_keeps_its_original_role(self):
        self.freeze(exposure="public_solution")
        self.freeze("case-b", branch="branch-4.1", exposure="unknown")
        rows = {row["case_id"]: row for row in registry.summarize(ROOT, self.workspace)["cases"]}
        self.assertEqual(rows["case-a"]["role"], "historical_qualification")
        self.assertEqual(rows["case-b"]["role"], "admission_pending")
        self.assertEqual(rows["case-b"]["admission_review"]["status"], "not_reviewed")

    def test_review_development_and_legacy_development_mark_are_irreversible(self):
        self.first_result()
        self.first_result("case-b", branch="branch-4.0")
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture(exposure="used_for_development"))
        self.assertEqual(registry.summarize(ROOT, self.workspace)["by_role"],
                         {"development": {"cases": 2, "families": 1}})
        with self.assertRaisesRegex(QualificationError, "cannot be reversed"):
            registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture())
        registry.mark_development(ROOT, self.workspace, "case-b", "explicit controlled development")
        with self.assertRaisesRegex(QualificationError, "cannot be reversed"):
            registry.review_admission(ROOT, self.workspace, "case-b", self.review_fixture("case-b"))

    def test_review_missing_version_or_reproduction_keeps_pending(self):
        self.first_result()
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture(version="unknown"))
        self.assertEqual(registry.summarize(ROOT, self.workspace)["cases"][0]["role"], "admission_pending")
        path = self.review_fixture()
        value = json.loads(path.read_text())
        value["reproduction_ready"] = False
        path.write_text(json.dumps(value))
        registry.review_admission(ROOT, self.workspace, "case-a", path)
        self.assertEqual(registry.summarize(ROOT, self.workspace)["cases"][0]["role"], "admission_pending")

    def test_review_requires_first_result_and_exact_parents(self):
        destination = self.first_result()
        path = self.review_fixture()
        original = json.loads(path.read_text())
        for key in ("case_id", "input_receipt_sha256", "first_result_receipt_sha256", "previous_review_receipt_sha256"):
            value = dict(original)
            value[key] = "case-b" if key == "case_id" else "c" * 64
            path.write_text(json.dumps(value))
            with self.subTest(key=key), self.assertRaisesRegex(QualificationError, "parent mismatch"):
                registry.review_admission(ROOT, self.workspace, "case-a", path)
        path.write_text(json.dumps(original))
        (destination / "prediction.json").unlink()
        with self.assertRaises(QualificationError):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        self.assertFalse((destination / "admission-reviews").exists())

    def test_review_evidence_hash_symlink_path_and_size_rejections(self):
        self.first_result()
        path = self.review_fixture()
        original = json.loads(path.read_text())
        for relative in ("../escape", "/absolute", "a/../public-snapshot.md", "a\\b"):
            value = json.loads(json.dumps(original))
            value["evidence"][0]["path"] = relative
            path.write_text(json.dumps(value))
            with self.subTest(path=relative), self.assertRaises(QualificationError):
                registry.review_admission(ROOT, self.workspace, "case-a", path)
        path.write_text(json.dumps(original))
        evidence = path.parent / "public-snapshot.md"
        evidence.write_text("changed")
        with self.assertRaisesRegex(QualificationError, "hash"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        evidence.write_bytes(b"x" * (registry.REVIEW_LIMIT + 1))
        with self.assertRaisesRegex(QualificationError, "oversized"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        evidence.unlink()
        evidence.symlink_to(path)
        with self.assertRaisesRegex(QualificationError, "symlink"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)

    def test_review_tampering_gap_and_authority_injection_are_rejected(self):
        destination = self.first_result()
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture())
        path = destination / "admission-reviews/000001.json"
        original = path.read_bytes()
        for change in ("parent", "snapshot", "authority"):
            record = json.loads(original)
            if change == "parent":
                record["payload"]["review"]["first_result_receipt_sha256"] = "e" * 64
            elif change == "snapshot":
                record["payload"]["evidence_snapshots"][0]["content"] = "tampered"
            else:
                record["payload"]["automatic_mutation_authorized"] = True
            record["payload_sha256"] = registry.digest(registry.canonical(record["payload"]))
            path.write_text(json.dumps(record))
            with self.subTest(change=change), self.assertRaises(QualificationError):
                registry.summarize(ROOT, self.workspace)
        path.write_bytes(original)
        path.rename(path.with_name("000002.json"))
        with self.assertRaisesRegex(QualificationError, "sequence"):
            registry.summarize(ROOT, self.workspace)

    def test_review_strict_schema_and_cli_preserve_authority_boundary(self):
        destination = self.first_result()
        path = self.review_fixture()
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["evaluation", "review-admission", "--workspace", str(self.workspace),
                                   "--case-id", "case-a", "--review", str(path)]), 0)
        record = json.loads(output.getvalue())
        self.assertFalse(record["payload"]["automatic_mutation_authorized"])
        self.assertEqual(record["payload"]["held_out_acceptance"], "not_evaluated")
        self.assertNotIn("allowed_files", record["payload"])
        for evidence in (path, destination / "admission-reviews/000001.json"):
            result = validate_artifact_contract.validate_path(evidence, ROOT / "schemas")
            self.assertEqual(result["status"], "pass", result)
        value = json.loads(path.read_text())
        value["allowed_files"] = ["be/src/fake.cpp"]
        path.write_text(json.dumps(value))
        with self.assertRaises(QualificationError):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        self.assertTrue(validate_artifact_contract.fallback_validate(value))

    def test_concurrent_reviews_cannot_silently_append_to_a_new_parent(self):
        destination = self.first_result()
        path = self.review_fixture()
        def append():
            try:
                registry.review_admission(ROOT, self.workspace, "case-a", path)
                return "recorded"
            except QualificationError:
                return "rejected"
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: append(), range(2)))
        self.assertCountEqual(results, ["recorded", "rejected"])
        self.assertEqual(len(list((destination / "admission-reviews").iterdir())), 1)
        self.assertEqual(registry.summarize(ROOT, self.workspace)["admission_reviews"]["total_records"], 1)

    def test_review_chain_checks_timestamp_symlinks_and_replacement_of_first_result(self):
        destination = self.first_result()
        registry.review_admission(ROOT, self.workspace, "case-a", self.review_fixture())
        path = destination / "admission-reviews/000001.json"
        original = path.read_bytes()
        record = json.loads(original)
        record["recorded_at"] = "2000-01-01T00:00:00Z"
        path.write_text(json.dumps(record))
        with self.assertRaisesRegex(QualificationError, "predates"):
            registry.summarize(ROOT, self.workspace)
        path.write_bytes(original)
        path.rename(path.with_name("saved.json"))
        path.symlink_to(path.with_name("saved.json"))
        with self.assertRaises(QualificationError):
            registry.summarize(ROOT, self.workspace)
        path.unlink()
        path.with_name("saved.json").rename(path)
        first_path = destination / "prediction.json"
        first = registry.read_receipt(first_path)
        first["payload"]["failure"]["code"] = "REWRITTEN_RESULT"
        first["payload_sha256"] = registry.digest(registry.canonical(first["payload"]))
        first_path.write_bytes(registry.canonical(first))
        with self.assertRaisesRegex(QualificationError, "binding"):
            registry.summarize(ROOT, self.workspace)

    def test_review_duplicate_and_aggregate_evidence_budget_are_rejected(self):
        self.first_result()
        path = self.review_fixture()
        value = json.loads(path.read_text())
        value["evidence"] *= 2
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(QualificationError, "duplicate"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)
        value["evidence"] = []
        for index in range(5):
            evidence = path.parent / f"evidence-{index}.txt"
            evidence.write_bytes(b"x" * registry.REVIEW_LIMIT)
            value["evidence"].append({"path": evidence.name, "sha256": registry.digest(evidence.read_bytes())})
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(QualificationError, "size"):
            registry.review_admission(ROOT, self.workspace, "case-a", path)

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
