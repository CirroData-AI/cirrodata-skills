from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import artifact_metadata, patch_proposal, run_manifest, validate_artifact_contract


ROOT = Path(__file__).resolve().parents[1]


class PatchProposalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.patch = Path(self.temp.name) / "candidate.patch"
        self.patch.write_text("diff --git a/be/src/a.cpp b/be/src/a.cpp\n", encoding="utf-8")
        self.manifest = {
            "allowed_files": ["be/src/a.cpp"],
            "allowed_test_files": [],
            "required_tests": ["regression-test/suites/a.groovy"],
        }
        self.attempt = {
            "attempt_id": "a" * 64,
            "attempt_number": 1,
            "manifest_sha256": "b" * 64,
            "input_artifact_hashes": {"context": "c" * 64},
            "previous_attempt_sha256": "",
            "repairs_used": 0,
            "max_repairs": 1,
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_complete_proposal_is_ready(self) -> None:
        draft = {
            "decision": "propose_patch",
            "root_cause": "empty input bypasses element emission",
            "modifications": [{"path": "be/src/a.cpp", "intent": "emit the semantic empty element", "semantic_refs": ["empty-input"]}],
            "semantic_change": {"before": "returns []", "after": "returns [empty]", "invariants": ["null unchanged"]},
            "semantic_items": [{"id": "empty-input", "kind": "boundary", "description": "empty input emits one empty element"}],
            "expected_tests": ["regression-test/suites/a.groovy"],
            "test_coverage": [{"semantic_ref": "empty-input", "tests": ["regression-test/suites/a.groovy"], "rationale": "assert the empty-input result"}],
            "evidence_refs": ["evidence.yaml"],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "blockers": [],
        }
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch, attempt_binding=self.attempt)
        self.assertEqual("ready_for_review", report["status"], report)

    def test_missing_intent_and_test_mismatch_are_blocked(self) -> None:
        draft = {
            "decision": "propose_patch",
            "root_cause": "cause",
            "modifications": [],
            "semantic_change": {"before": "a", "after": "b"},
            "expected_tests": [],
            "evidence_refs": ["evidence.yaml"],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "blockers": [],
        }
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch, attempt_binding=self.attempt)
        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("missing per-file intent" in item for item in report["blockers"]))
        self.assertTrue(any("expected_tests" in item for item in report["blockers"]))

    def test_explicit_blocked_decision_does_not_require_patch(self) -> None:
        draft = {
            "decision": "blocked",
            "root_cause": "the available evidence does not distinguish FE and BE behavior",
            "modifications": [],
            "semantic_change": {"before": "", "after": "", "invariants": []},
            "expected_tests": [],
            "evidence_refs": ["context-pack/context-pack.json"],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "blockers": ["no safe production path is established"],
        }

        report = patch_proposal.build_proposal(draft, self.manifest, None, attempt_binding=self.attempt)

        self.assertEqual("blocked", report["status"])
        self.assertIsNone(report["candidate_patch"])
        self.assertIn("no safe production path is established", report["blockers"])

    def test_contaminated_source_policy_is_blocked(self) -> None:
        draft = {
            "decision": "propose_patch",
            "root_cause": "cause",
            "modifications": [{"path": "be/src/a.cpp", "intent": "fix"}],
            "semantic_change": {"before": "a", "after": "b", "invariants": []},
            "expected_tests": ["regression-test/suites/a.groovy"],
            "evidence_refs": ["evidence.yaml"],
            "source_policy": {"historical_fix_used": True, "prior_run_candidate_used": False},
            "blockers": [],
        }

        report = patch_proposal.build_proposal(draft, self.manifest, self.patch, attempt_binding=self.attempt)

        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("historical_fix_used" in item for item in report["blockers"]))

    def test_second_repair_budget_is_terminal(self) -> None:
        attempt = dict(self.attempt, attempt_number=2, repairs_used=1)
        errors = [patch_proposal.blocker("attempt_budget_invalid", "repair budget already consumed")]
        report = patch_proposal.build_proposal(
            {
                "decision": "propose_patch",
                "root_cause": "candidate needs another edit after the single repair",
                "modifications": [],
                "semantic_change": {"before": "old behavior", "after": "new behavior", "invariants": []},
                "expected_tests": [],
                "evidence_refs": ["evidence.yaml"],
                "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
                "blockers": [],
            },
            self.manifest,
            self.patch,
            attempt_binding=attempt,
            attempt_errors=errors,
        )

        self.assertEqual("terminal", report["repairability"]["status"])

    def test_patch_apply_check_failure_allows_single_candidate_repair(self) -> None:
        report = {
            "status": "ready_for_review",
            "attempt": dict(self.attempt),
            "repairability": {"status": "none", "repairs_used": 0, "max_repairs": 1},
            "blocker_details": [patch_proposal.blocker(
                "patch_apply_check_failed",
                "git apply check failed: candidate.patch adds whitespace errors",
            )],
            "blockers": [],
        }

        patch_proposal.refresh_blocker_decision(report)

        self.assertEqual("blocked", report["status"])
        self.assertEqual("repair_once", report["repairability"]["status"])
        self.assertEqual("repairable", report["blocker_details"][0]["classification"])

    def test_terminal_repository_blocker_dominates_apply_repair(self) -> None:
        report = {
            "status": "ready_for_review",
            "attempt": dict(self.attempt),
            "repairability": {"status": "none", "repairs_used": 0, "max_repairs": 1},
            "blocker_details": [
                patch_proposal.blocker("patch_apply_check_failed", "whitespace error"),
                patch_proposal.blocker("repository_target_dirty", "target is dirty"),
            ],
            "blockers": [],
        }

        patch_proposal.refresh_blocker_decision(report)

        self.assertEqual("terminal", report["repairability"]["status"])

    @mock.patch.object(patch_proposal, "validate_artifact_lineage", return_value=[])
    def test_cross_run_attempt_is_terminal(self, _lineage: mock.Mock) -> None:
        loop_state = {
            "schema_version": "cirrodata.loop-state/v2",
            "artifact_metadata": {"lineage_status": "bound", "run_id": "other-run"},
            "candidate_generation": {"attempt": {
                **self.attempt,
                "status": "prepared",
                "manifest_immutable": True,
            }},
        }

        _attempt, errors = patch_proposal.validate_attempt_binding(loop_state, "b" * 64, "run-1")

        self.assertTrue(any(item["code"] == "attempt_cross_run_input" for item in errors))
        self.assertTrue(all(item["classification"] == "terminal" for item in errors))


class PatchProposalMainTest(unittest.TestCase):
    def test_main_binds_ready_proposal_to_repo_manifest_and_patch(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "repo"
            target = repo / "be" / "src" / "a.cpp"
            target.parent.mkdir(parents=True)
            target.write_text("one\n", encoding="utf-8")
            for args in (("init",), ("config", "user.email", "test@example.com"), ("config", "user.name", "Test"), ("add", "."), ("commit", "-m", "initial")):
                subprocess.run(["git", "-C", str(repo), *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            run_dir = root / "runs" / "run-001"
            run_dir.mkdir(parents=True)
            run_manifest_path = run_dir / "run-manifest.json"
            run_manifest.create_or_refresh_manifest(
                run_manifest_path,
                "run-001",
                "candidate_test",
                "fix a",
                str(repo),
                "HEAD",
            )
            manifest_path = run_dir / "patch-apply" / "patch-edit-manifest.json"
            manifest_path.parent.mkdir()
            with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(run_manifest_path)}, clear=False):
                manifest = artifact_metadata.attach_artifact_metadata(
                    {
                        "script_version": "test",
                        "mode": "patch_manifest",
                        "patch_permission": {"status": "patch_allowed"},
                        "blocked_reasons": [],
                        "allowed_files": ["be/src/a.cpp"],
                        "allowed_test_files": [],
                        "forbidden_files": [],
                        "required_tests": ["regression-test/suites/a.groovy"],
                        "inputs": {},
                    },
                    schema_version="cirrodata.patch-edit-manifest/v1",
                    artifact_type="patch_edit_manifest",
                    producer_name="test",
                    producer_version="1",
                    output_path=manifest_path,
                )
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            loop_state_path = run_dir / "agent-patch-loop" / "loop-state.json"
            loop_state_path.parent.mkdir()
            with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(run_manifest_path)}, clear=False):
                loop_state = artifact_metadata.attach_artifact_metadata(
                    {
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
                            "attempt": {
                                "attempt_id": "a" * 64,
                                "attempt_number": 1,
                                "status": "prepared",
                                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                                "input_artifact_hashes": {},
                                "previous_attempt_sha256": "",
                                "repairs_used": 0,
                                "max_repairs": 1,
                                "manifest_immutable": True,
                                "allowed_transitions": ["generated", "terminal_blocked"],
                            },
                            "repository": {}, "editable_files": [], "read_only_files": [],
                            "outputs": {}, "policy": {}, "finalize_command": "finalize",
                        },
                    },
                    schema_version="cirrodata.loop-state/v2",
                    artifact_type="agent_patch_loop_state",
                    producer_name="test",
                    producer_version="1",
                    output_path=loop_state_path,
                )
            loop_state_path.write_text(json.dumps(loop_state), encoding="utf-8")
            target.write_text("two\n", encoding="utf-8")
            patch_text = subprocess.run(
                ["git", "-C", str(repo), "diff", "--", "be/src/a.cpp"],
                check=True,
                stdout=subprocess.PIPE,
                text=True,
            ).stdout
            target.write_text("one\n", encoding="utf-8")
            patch_path = run_dir / "candidate" / "candidate.patch"
            patch_path.parent.mkdir()
            patch_path.write_text(patch_text, encoding="utf-8")
            draft_path = patch_path.parent / "patch-proposal-input.json"
            draft_path.write_text(json.dumps({
                "decision": "propose_patch",
                "root_cause": "a returns the old value",
                "modifications": [{"path": "be/src/a.cpp", "intent": "return the new value", "semantic_refs": ["new-value"]}],
                "semantic_change": {"before": "one", "after": "two", "invariants": []},
                "semantic_items": [{"id": "new-value", "kind": "behavior", "description": "return the corrected value"}],
                "expected_tests": ["regression-test/suites/a.groovy"],
                "test_coverage": [{"semantic_ref": "new-value", "tests": ["regression-test/suites/a.groovy"], "rationale": "assert the corrected value"}],
                "evidence_refs": ["evidence.yaml"],
                "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
                "blockers": [],
            }), encoding="utf-8")
            output_dir = run_dir / "patch-proposal"

            with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(run_manifest_path)}, clear=False):
                status = patch_proposal.main([
                    "--repo-dir", str(repo),
                    "--proposal-input", str(draft_path),
                    "--manifest", str(manifest_path),
                    "--loop-state", str(loop_state_path),
                    "--patch", str(patch_path),
                    "--output-dir", str(output_dir),
                    "--force",
                ])

            self.assertEqual(0, status)
            proposal_path = output_dir / "patch-proposal.json"
            proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
            self.assertEqual("cirrodata.patch-proposal/v3", proposal["schema_version"])
            self.assertEqual(str(repo.resolve()), proposal["binding"]["repo_path"])
            self.assertEqual("ready_for_review", proposal["status"])
            contract = validate_artifact_contract.validate_path(proposal_path, ROOT / "schemas")
            self.assertEqual("pass", contract["status"], contract)


if __name__ == "__main__":
    unittest.main()
