from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from scripts import agent_patch_loop


class AgentPatchLoopCandidateHandoffTest(unittest.TestCase):
    def test_repository_binding_check_detects_drift(self) -> None:
        repository = {
            "path": "/tmp/doris",
            "base_ref": "origin/branch-3.1",
            "state_sha256": "a" * 64,
        }
        with mock.patch.object(agent_patch_loop, "collect_repo_state", return_value={
            "head_sha": "b" * 40,
            "state_sha256": "c" * 64,
        }):
            checked = agent_patch_loop.check_repository_binding(repository)

        self.assertEqual("drifted", checked["check_status"])
        self.assertEqual("c" * 64, checked["current_state_sha256"])

    def test_candidate_handoff_contains_repository_and_separate_scopes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run_manifest = root / "run-manifest.json"
            run_manifest.write_text(json.dumps({
                "run_id": "run-001",
                "repo": {
                    "path": "/tmp/doris",
                    "base_ref": "origin/branch-3.1",
                    "head_sha": "a" * 40,
                    "state_sha256": "b" * 64,
                },
            }), encoding="utf-8")
            patch_plan = root / "patch-plan.json"
            patch_plan.write_text(json.dumps({
                "patch_permission": {"status": "patch_allowed", "patch_phase": "pre_patch"},
            }), encoding="utf-8")
            context_pack = root / "context-pack.json"
            context_pack.write_text(json.dumps({"selected_files": []}), encoding="utf-8")
            evidence = root / "evidence.yaml"
            evidence.write_text("evidence:\n  reproduction:\n    status: reproduced\n", encoding="utf-8")
            spec_change = root / "spec-change.json"
            spec_change.write_text(json.dumps({"summary": "fix semantics"}), encoding="utf-8")
            spec_proposal = root / "proposal.md"
            spec_proposal.write_text("# Fix semantics\n", encoding="utf-8")
            manifest = root / "patch-edit-manifest.json"
            manifest.write_text(json.dumps({
                "allowed_files": ["fe/src/A.java"],
                "allowed_test_files": ["regression-test/data/a.out"],
                "review_context_files": ["fe/src/B.java"],
                "forbidden_files": [],
                "required_tests": ["regression-test/suites/a.groovy"],
                "artifact_metadata": {
                    "run_id": "run-001",
                    "run_manifest": str(run_manifest),
                    "repo_state_sha256": "b" * 64,
                },
            }), encoding="utf-8")
            failure = root / "failure.json"
            failure.write_text(json.dumps({"overall_status": "pass"}), encoding="utf-8")
            candidate_dir = root / "candidate"
            args = SimpleNamespace(
                patch_plan=str(patch_plan),
                context_pack=str(context_pack),
                evidence=str(evidence),
                spec_change=str(spec_change),
                spec_proposal=str(spec_proposal),
                patch_edit_manifest=str(manifest),
                failure_analysis=str(failure),
                post_patch_command="make post",
                case_card_command="make card",
                max_iterations=3,
                candidate_dir=str(candidate_dir),
                candidate_finalize_command="make candidate-patch-finalize RUN_ID=run-001",
            )

            state, loaded = agent_patch_loop.build_loop_state(args)

            self.assertEqual("ready_for_human_or_agent_patch", state["status"])
            self.assertTrue(all(loaded.values()))
            self.assertEqual(
                ["fe/src/A.java", "regression-test/data/a.out"],
                state["candidate_generation"]["editable_files"],
            )
            self.assertEqual(["fe/src/B.java"], state["candidate_generation"]["read_only_files"])
            self.assertEqual("origin/branch-3.1", state["candidate_generation"]["repository"]["base_ref"])
            self.assertFalse(state["candidate_generation"]["policy"]["target_worktree_mutation_allowed"])
            attempt = state["candidate_generation"]["attempt"]
            self.assertEqual(1, attempt["attempt_number"])
            self.assertEqual("prepared", attempt["status"])
            self.assertEqual(0, attempt["repairs_used"])
            self.assertEqual(1, attempt["max_repairs"])
            self.assertTrue(attempt["manifest_immutable"])
            self.assertEqual(agent_patch_loop.sha256_file(manifest), attempt["manifest_sha256"])
            self.assertEqual(64, len(attempt["attempt_id"]))
            self.assertEqual(
                str(candidate_dir / "candidate.patch"),
                state["candidate_generation"]["outputs"]["candidate_patch"],
            )


if __name__ == "__main__":
    unittest.main()
