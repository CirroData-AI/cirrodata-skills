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

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_complete_proposal_is_ready(self) -> None:
        draft = {
            "decision": "propose_patch",
            "root_cause": "empty input bypasses element emission",
            "modifications": [{"path": "be/src/a.cpp", "intent": "emit the semantic empty element"}],
            "semantic_change": {"before": "returns []", "after": "returns [empty]", "invariants": ["null unchanged"]},
            "expected_tests": ["regression-test/suites/a.groovy"],
            "evidence_refs": ["evidence.yaml"],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "blockers": [],
        }
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch)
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
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch)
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

        report = patch_proposal.build_proposal(draft, self.manifest, None)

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

        report = patch_proposal.build_proposal(draft, self.manifest, self.patch)

        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("historical_fix_used" in item for item in report["blockers"]))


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
                        "required_tests": [],
                        "inputs": {},
                    },
                    schema_version="cirrodata.patch-edit-manifest/v1",
                    artifact_type="patch_edit_manifest",
                    producer_name="test",
                    producer_version="1",
                    output_path=manifest_path,
                )
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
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
                "modifications": [{"path": "be/src/a.cpp", "intent": "return the new value"}],
                "semantic_change": {"before": "one", "after": "two", "invariants": []},
                "expected_tests": [],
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
                    "--patch", str(patch_path),
                    "--output-dir", str(output_dir),
                    "--force",
                ])

            self.assertEqual(0, status)
            proposal_path = output_dir / "patch-proposal.json"
            proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
            self.assertEqual("cirrodata.patch-proposal/v2", proposal["schema_version"])
            self.assertEqual(str(repo.resolve()), proposal["binding"]["repo_path"])
            self.assertEqual("ready_for_review", proposal["status"])
            contract = validate_artifact_contract.validate_path(proposal_path, ROOT / "schemas")
            self.assertEqual("pass", contract["status"], contract)


if __name__ == "__main__":
    unittest.main()
