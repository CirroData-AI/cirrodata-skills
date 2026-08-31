from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import artifact_metadata, candidate_cycle, patch_proposal, validate_artifact_contract


ROOT = Path(__file__).resolve().parents[1]


class CandidateCycleTest(unittest.TestCase):
    def fixture(self, root: Path) -> dict[str, Path]:
        run_dir = root / "runs/run-1"
        run_dir.mkdir(parents=True)
        run_manifest = run_dir / "run-manifest.json"
        run_manifest.write_text(json.dumps({"run_id": "run-1"}), encoding="utf-8")
        manifest = run_dir / "patch-apply/patch-edit-manifest.json"
        manifest.parent.mkdir()
        manifest.write_text(json.dumps({"mode": "patch_manifest"}), encoding="utf-8")
        loop_state = run_dir / "agent-patch-loop/loop-state.json"
        loop_state.parent.mkdir()
        attempt = {
            "attempt_id": "a" * 64,
            "attempt_number": 1,
            "status": "prepared",
            "manifest_sha256": artifact_metadata.sha256_file(manifest),
            "input_artifact_hashes": {"context": "b" * 64},
            "previous_attempt_sha256": "",
            "repairs_used": 0,
            "max_repairs": 1,
            "manifest_immutable": True,
            "allowed_transitions": ["generated", "terminal_blocked"],
        }
        state = {
            "artifact_type": "cirrodata_agent_patch_loop_state",
            "generator": {"name": "test", "version": "1"},
            "status": "ready_for_human_or_agent_patch",
            "reasons": [],
            "next_action": "generate",
            "scope": {},
            "validation": {},
            "source_artifacts": {},
            "loop_policy": {},
            "candidate_generation": {
                "attempt": attempt,
                "repository": {},
                "editable_files": ["be/src/a.cpp"],
                "read_only_files": [],
                "outputs": {},
                "policy": {"max_repairs": 1},
                "finalize_command": "make candidate-cycle CANDIDATE_CYCLE_ACTION=finalize",
            },
        }
        with mock.patch.dict(os.environ, {"RUN_ID": "run-1", "RUN_MANIFEST": str(run_manifest)}, clear=False):
            state = artifact_metadata.attach_artifact_metadata(
                state,
                schema_version="cirrodata.loop-state/v2",
                artifact_type="agent_patch_loop_state",
                producer_name="test",
                producer_version="1",
                output_path=loop_state,
            )
        loop_state.write_text(json.dumps(state), encoding="utf-8")
        candidate_dir = run_dir / "candidate"
        candidate_dir.mkdir()
        patch = candidate_dir / "candidate.patch"
        patch.write_text("diff --git a/be/src/a.cpp b/be/src/a.cpp\n", encoding="utf-8")
        draft = candidate_dir / "patch-proposal-input.json"
        draft.write_text("{}", encoding="utf-8")
        proposal = run_dir / "patch-proposal/patch-proposal.json"
        proposal.parent.mkdir()
        quality = run_dir / "candidate-quality/candidate-quality-report.json"
        quality.parent.mkdir()
        return {
            "run_dir": run_dir, "run_manifest": run_manifest, "manifest": manifest,
            "loop_state": loop_state, "candidate_dir": candidate_dir,
            "patch": patch, "draft": draft, "proposal": proposal, "quality": quality,
        }

    def test_decision_maps_pass_repair_and_terminal(self) -> None:
        self.assertEqual(
            ("ready", "review_executor", []),
            candidate_cycle.decision_from_reports(
                {"status": "ready_for_review"}, {"status": "passed"},
            ),
        )
        repair = candidate_cycle.decision_from_reports({
            "status": "blocked",
            "repairability": {"status": "repair_once"},
            "blocker_details": [{"code": "test_coverage_missing", "classification": "repairable", "message": "missing"}],
        }, None)
        self.assertEqual(("quality_blocked_repairable", "repair_once"), repair[:2])
        self.assertEqual("test_coverage_missing", repair[2][0]["failure_category"])
        terminal = candidate_cycle.decision_from_reports({
            "status": "blocked",
            "repairability": {"status": "terminal"},
            "blocker_details": [],
        }, None)
        self.assertEqual(("quality_blocked_terminal", "terminal_blocked"), terminal[:2])

    def test_cycle_rejects_paths_outside_current_run_layout(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))
            with self.assertRaisesRegex(candidate_cycle.CandidateCycleError, "current run layout"):
                candidate_cycle.validate_run_layout(
                    paths["loop_state"], paths["manifest"], Path(temp) / "outside.patch",
                    paths["draft"], paths["proposal"].parent, paths["quality"].parent,
                    paths["candidate_dir"],
                )

    def test_single_repair_archives_attempt_and_builds_bound_attempt_two(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))
            prepared = json.loads(paths["loop_state"].read_text(encoding="utf-8"))
            paths["proposal"].write_text(json.dumps({
                "status": "blocked",
                "repairability": {"status": "repair_once"},
                "blocker_details": [{
                    "code": "test_coverage_missing",
                    "classification": "repairable",
                    "message": "explicit coverage is missing",
                }],
            }), encoding="utf-8")
            decision_path = candidate_cycle.decision_path(paths["loop_state"], 1)
            with mock.patch.dict(os.environ, {"RUN_ID": "run-1", "RUN_MANIFEST": str(paths["run_manifest"])}, clear=False):
                decision = candidate_cycle.write_decision_state(
                    prepared, paths["loop_state"], paths["proposal"], paths["quality"],
                    paths["patch"], paths["draft"], decision_path,
                )
                archived = candidate_cycle.archive_attempt(1, paths["candidate_dir"] / "attempts", {
                    "patch": paths["patch"], "draft": paths["draft"],
                    "proposal": paths["proposal"], "quality": paths["quality"],
                })
                repair_path = candidate_cycle.prepared_path(paths["loop_state"], 2)
                repair = candidate_cycle.build_repair_state(
                    decision, decision_path, paths["manifest"], repair_path, archived,
                )

            attempt = candidate_cycle.attempt_from(repair)
            self.assertEqual(2, attempt["attempt_number"])
            self.assertEqual(1, attempt["repairs_used"])
            self.assertEqual("prepared", attempt["status"])
            self.assertEqual(artifact_metadata.sha256_file(paths["manifest"]), attempt["manifest_sha256"])
            self.assertEqual(64, len(attempt["previous_attempt_sha256"]))
            self.assertEqual(["test_coverage_missing"], repair["cycle"]["repair_constraints"]["allowed_failure_categories"])
            self.assertTrue(repair["cycle"]["repair_constraints"]["forbidden_after_execution_failures"])
            self.assertTrue((paths["candidate_dir"] / "attempts/attempt-01/candidate.patch").is_file())
            bound, errors = patch_proposal.validate_attempt_binding(
                repair, artifact_metadata.sha256_file(paths["manifest"]), "run-1",
            )
            self.assertFalse(errors, errors)
            self.assertEqual(2, bound["attempt_number"])
            contract = validate_artifact_contract.validate_path(repair_path, ROOT / "schemas")
            self.assertEqual("pass", contract["status"], contract)
            with self.assertRaises(candidate_cycle.CandidateCycleError):
                candidate_cycle.archive_attempt(1, paths["candidate_dir"] / "attempts", {"patch": paths["patch"]})

    def test_manifest_drift_blocks_repair(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))
            state = json.loads(paths["loop_state"].read_text(encoding="utf-8"))
            attempt = candidate_cycle.attempt_from(state)
            paths["manifest"].write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(candidate_cycle.CandidateCycleError, "manifest drift"):
                candidate_cycle.verify_manifest(attempt, paths["manifest"])

    def test_repair_state_rejects_post_execution_compile_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))
            state = json.loads(paths["loop_state"].read_text(encoding="utf-8"))
            attempt = candidate_cycle.attempt_from(state)
            attempt["status"] = "quality_blocked_repairable"
            attempt["quality_blockers"] = [{
                "code": "compile_error",
                "classification": "repairable",
                "message": "compiler rejected applied source",
            }]
            with self.assertRaisesRegex(candidate_cycle.CandidateCycleError, "not eligible pre-execution"):
                candidate_cycle.build_repair_state(
                    state,
                    paths["loop_state"],
                    paths["manifest"],
                    candidate_cycle.prepared_path(paths["loop_state"], 2),
                    {},
                )

    def test_cycle_rejects_false_repair_claim_for_localization_failure(self) -> None:
        decision = candidate_cycle.decision_from_reports({
            "status": "blocked",
            "repairability": {"status": "repair_once"},
            "blocker_details": [{
                "code": "manifest_scope_violation",
                "classification": "repairable",
                "message": "wrong production file",
            }],
        }, None)
        self.assertEqual(("quality_blocked_terminal", "terminal_blocked"), decision[:2])
        self.assertEqual("localization_error", decision[2][0]["failure_category"])

    def test_finalize_operator_emits_review_executor_decision(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))

            def write_proposal(argv: list[str]) -> int:
                output = Path(argv[argv.index("--output-dir") + 1])
                output.mkdir(parents=True, exist_ok=True)
                (output / "patch-proposal.json").write_text(json.dumps({
                    "status": "ready_for_review",
                    "repairability": {"status": "none"},
                    "blocker_details": [],
                }), encoding="utf-8")
                return 0

            def write_quality(argv: list[str]) -> int:
                output = Path(argv[argv.index("--output-dir") + 1])
                output.mkdir(parents=True, exist_ok=True)
                (output / "candidate-quality-report.json").write_text(json.dumps({
                    "status": "passed",
                    "decision": {"repairability": "none"},
                    "blocker_details": [],
                }), encoding="utf-8")
                return 0

            args = [
                "--action", "finalize", "--repo-dir", str(Path(temp) / "repo"),
                "--loop-state", str(paths["loop_state"]), "--manifest", str(paths["manifest"]),
                "--candidate-patch", str(paths["patch"]), "--proposal-input", str(paths["draft"]),
                "--proposal-dir", str(paths["proposal"].parent), "--quality-dir", str(paths["quality"].parent),
                "--candidate-dir", str(paths["candidate_dir"]),
            ]
            with (
                mock.patch.object(candidate_cycle.patch_proposal, "main", side_effect=write_proposal),
                mock.patch.object(candidate_cycle.candidate_quality_gate, "main", side_effect=write_quality),
                mock.patch.dict(os.environ, {"RUN_ID": "run-1", "RUN_MANIFEST": str(paths["run_manifest"])}, clear=False),
            ):
                status = candidate_cycle.main(args)

            self.assertEqual(0, status)
            decision = json.loads(candidate_cycle.decision_path(paths["loop_state"], 1).read_text(encoding="utf-8"))
            self.assertEqual("candidate_ready", decision["status"])
            self.assertEqual("review_executor", decision["next_action"])
            self.assertTrue(decision["cycle"]["executor_allowed"])

    def test_attempt_two_repairable_rejection_becomes_exhausted(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            paths = self.fixture(Path(temp))
            prepared = json.loads(paths["loop_state"].read_text(encoding="utf-8"))
            attempt = candidate_cycle.attempt_from(prepared)
            attempt.update({
                "attempt_number": 2,
                "repairs_used": 1,
                "previous_attempt_sha256": "c" * 64,
            })
            paths["proposal"].write_text(json.dumps({
                "status": "blocked",
                "repairability": {"status": "terminal"},
                "blocker_details": [{
                    "code": "test_coverage_missing",
                    "classification": "repairable",
                    "message": "coverage remains incomplete",
                }],
            }), encoding="utf-8")
            output = candidate_cycle.decision_path(paths["loop_state"], 2)
            with mock.patch.dict(os.environ, {"RUN_ID": "run-1", "RUN_MANIFEST": str(paths["run_manifest"])}, clear=False):
                state = candidate_cycle.write_decision_state(
                    prepared, paths["loop_state"], paths["proposal"], paths["quality"],
                    paths["patch"], paths["draft"], output,
                )

            self.assertEqual("exhausted", state["status"])
            self.assertEqual("exhausted", candidate_cycle.attempt_from(state)["status"])
            self.assertEqual("terminal_blocked", state["next_action"])


if __name__ == "__main__":
    unittest.main()
