from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import artifact_metadata, candidate_quality_gate


class CandidateQualityGateTest(unittest.TestCase):
    def fixture(self, root: Path, *, include_test_change: bool = True) -> tuple[dict, dict, Path, Path, Path, Path, Path]:
        repo = root / "repo"
        run_dir = root / "runs" / "run-1"
        source = repo / "be/src/fix.cpp"
        test = repo / "regression-test/suites/fix.groovy"
        source.parent.mkdir(parents=True)
        test.parent.mkdir(parents=True)
        run_dir.mkdir(parents=True)
        source.write_text("before\n", encoding="utf-8")
        test.write_text("suite before\n", encoding="utf-8")
        (run_dir / "evidence.yaml").write_text("evidence: reproduced\n", encoding="utf-8")
        (run_dir / "run-manifest.json").write_text(json.dumps({"run_id": "run-1"}), encoding="utf-8")
        manifest_path = run_dir / "patch-apply/patch-edit-manifest.json"
        manifest_path.parent.mkdir()
        manifest = {
            "schema_version": "cirrodata.patch-edit-manifest/v1",
            "artifact_metadata": {
                "schema_version": "cirrodata.artifact-metadata/v1",
                "run_id": "run-1",
                "artifact_type": "patch_edit_manifest",
                "generated_at": "2026-08-01T00:00:00Z",
                "producer": {"name": "test", "version": "1"},
                "run_manifest": str(run_dir / "run-manifest.json"),
                "repo_state_sha256": "state",
                "parent_artifacts": [],
                "lineage_status": "bound",
            },
            "mode": "patch_manifest",
            "patch_permission": {"status": "patch_allowed"},
            "blocked_reasons": [],
            "allowed_files": ["be/src/fix.cpp"],
            "allowed_test_files": ["regression-test/suites/fix.groovy"],
            "forbidden_files": [],
            "required_tests": ["regression-test/suites/fix.groovy"],
            "regression_test_policy": {
                "action": "modify_existing",
                "decision_source": "inferred_existing_required_test",
                "test_files": ["regression-test/suites/fix.groovy"],
                "expected_output_files": ["regression-test/data/fix.out"],
                "not_required_reason": "",
                "validation": "fail_before_pass_after",
            },
        }
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        patch_path = run_dir / "candidate/candidate.patch"
        patch_path.parent.mkdir()
        patch_text = (
            "diff --git a/be/src/fix.cpp b/be/src/fix.cpp\n--- a/be/src/fix.cpp\n+++ b/be/src/fix.cpp\n@@ -1 +1 @@\n-before\n+after\n"
        )
        modifications = [{"path": "be/src/fix.cpp", "intent": "Return the corrected result for the failing boundary."}]
        if include_test_change:
            patch_text += (
                "diff --git a/regression-test/suites/fix.groovy b/regression-test/suites/fix.groovy\n"
                "--- a/regression-test/suites/fix.groovy\n+++ b/regression-test/suites/fix.groovy\n"
                "@@ -1 +1 @@\n-suite before\n+suite after\n"
            )
            modifications.append({"path": "regression-test/suites/fix.groovy", "intent": "Assert the failing boundary and the unchanged normal case."})
        patch_path.write_text(patch_text, encoding="utf-8")
        proposal_path = run_dir / "patch-proposal/patch-proposal.json"
        proposal_path.parent.mkdir()
        proposal = {
            "status": "ready_for_review",
            "root_cause": "The boundary path performs the invalid operation before checking whether its result is representable.",
            "evidence_refs": [
                ".skill-runs/runs/run-1/evidence.yaml",
                "be/src/fix.cpp",
            ],
            "source_policy": {"historical_fix_used": False, "prior_run_candidate_used": False},
            "modifications": modifications,
            "semantic_change": {
                "before": "The failing boundary terminates execution.",
                "after": "The failing boundary returns a safe nullable result.",
                "invariants": ["Normal representable results remain unchanged."],
            },
            "expected_tests": ["regression-test/suites/fix.groovy"],
            "binding": {
                "run_id": "run-1",
                "base_ref": "HEAD",
                "head_sha": "abc",
                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                "candidate_patch_sha256": artifact_metadata.sha256_file(patch_path),
            },
            "artifact_metadata": {"run_id": "run-1", "lineage_status": "bound"},
        }
        proposal_path.write_text(json.dumps(proposal), encoding="utf-8")
        return proposal, manifest, patch_path, proposal_path, manifest_path, repo, run_dir

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_evidence_scoped_candidate_with_modified_test_passes(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("passed", report["status"], report)
        self.assertTrue(report["decision"]["executor_allowed"])
        self.assertTrue(report["semantic_test_coverage"])

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_candidate_without_test_change_or_declared_coverage_is_blocked(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp), include_test_change=False)
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("semantics" in blocker for blocker in report["blockers"]))

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_declared_coverage_cannot_replace_required_regression_change(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(
                Path(temp), include_test_change=False
            )
            proposal["test_coverage"] = [{
                "semantic": "The failing boundary returns a safe nullable result.",
                "tests": ["regression-test/suites/fix.groovy"],
                "rationale": "The existing assertion would cover the corrected behavior.",
            }]
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("authoring contract" in blocker for blocker in report["blockers"]))

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_v3_explicit_semantic_coverage_and_attempt_pass(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            proposal["schema_version"] = "cirrodata.patch-proposal/v3"
            proposal["semantic_items"] = [{"id": "boundary", "kind": "boundary", "description": "safe boundary result"}]
            for item in proposal["modifications"]:
                item["semantic_refs"] = ["boundary"]
            proposal["test_coverage"] = [{
                "semantic_ref": "boundary",
                "tests": ["regression-test/suites/fix.groovy"],
                "rationale": "assert the corrected boundary and unchanged normal behavior",
            }]
            proposal["attempt"] = {
                "attempt_id": "a" * 64,
                "attempt_number": 1,
                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                "input_artifact_hashes": {},
                "previous_attempt_sha256": "",
                "repairs_used": 0,
                "max_repairs": 1,
            }
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("passed", report["status"], report)
        self.assertEqual("none", report["decision"]["repairability"])

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_v3_missing_coverage_is_repairable_once(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            proposal["schema_version"] = "cirrodata.patch-proposal/v3"
            proposal["semantic_items"] = [{"id": "boundary", "kind": "boundary", "description": "safe boundary result"}]
            for item in proposal["modifications"]:
                item["semantic_refs"] = ["boundary"]
            proposal["test_coverage"] = []
            proposal["attempt"] = {
                "attempt_id": "a" * 64, "attempt_number": 1,
                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                "input_artifact_hashes": {}, "previous_attempt_sha256": "",
                "repairs_used": 0, "max_repairs": 1,
            }
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("blocked", report["status"])
        self.assertEqual("repair_once", report["decision"]["repairability"])
        self.assertTrue(all(item["classification"] == "repairable" for item in report["blocker_details"]))
        self.assertEqual("test_coverage_missing", report["failure_summary"]["dominant_category"])
        self.assertTrue(report["failure_summary"]["repair_eligible"])

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_v3_missing_repository_evidence_ref_is_repairable_once(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            proposal["schema_version"] = "cirrodata.patch-proposal/v3"
            proposal["evidence_refs"] = [".skill-runs/runs/run-1/evidence.yaml"]
            proposal["semantic_items"] = [{"id": "boundary", "kind": "boundary", "description": "safe boundary result"}]
            for item in proposal["modifications"]:
                item["semantic_refs"] = ["boundary"]
            proposal["test_coverage"] = [{
                "semantic_ref": "boundary",
                "tests": ["regression-test/suites/fix.groovy"],
                "rationale": "assert the corrected boundary and unchanged normal behavior",
            }]
            proposal["attempt"] = {
                "attempt_id": "a" * 64, "attempt_number": 1,
                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                "input_artifact_hashes": {}, "previous_attempt_sha256": "",
                "repairs_used": 0, "max_repairs": 1,
            }
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("blocked", report["status"])
        self.assertEqual("repair_once", report["decision"]["repairability"])
        self.assertEqual("root_cause_evidence_missing", report["blocker_details"][0]["code"])
        self.assertEqual("semantic_incomplete", report["failure_summary"]["dominant_category"])

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_v3_invalid_repository_evidence_ref_remains_terminal(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            proposal["schema_version"] = "cirrodata.patch-proposal/v3"
            proposal["evidence_refs"] = [
                ".skill-runs/runs/run-1/evidence.yaml",
                "be/src/not-manifest-bounded.cpp",
            ]
            proposal["semantic_items"] = [{"id": "boundary", "kind": "boundary", "description": "safe boundary result"}]
            for item in proposal["modifications"]:
                item["semantic_refs"] = ["boundary"]
            proposal["test_coverage"] = [{
                "semantic_ref": "boundary",
                "tests": ["regression-test/suites/fix.groovy"],
                "rationale": "assert the corrected boundary and unchanged normal behavior",
            }]
            proposal["attempt"] = {
                "attempt_id": "a" * 64, "attempt_number": 1,
                "manifest_sha256": artifact_metadata.sha256_file(manifest_path),
                "input_artifact_hashes": {}, "previous_attempt_sha256": "",
                "repairs_used": 0, "max_repairs": 1,
            }
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("terminal", report["decision"]["repairability"])
        self.assertEqual("root_cause_evidence", report["blocker_details"][0]["code"])
        self.assertEqual("localization_error", report["failure_summary"]["dominant_category"])

    @mock.patch.object(candidate_quality_gate, "validate_artifact_lineage", return_value=[])
    def test_v3_manifest_drift_is_terminal(self, _lineage: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proposal, manifest, patch, proposal_path, manifest_path, repo, run_dir = self.fixture(Path(temp))
            proposal["schema_version"] = "cirrodata.patch-proposal/v3"
            proposal["semantic_items"] = [{"id": "boundary", "kind": "boundary", "description": "safe boundary result"}]
            for item in proposal["modifications"]:
                item["semantic_refs"] = ["boundary"]
            proposal["test_coverage"] = [{"semantic_ref": "boundary", "tests": ["regression-test/suites/fix.groovy"], "rationale": "assert boundary"}]
            proposal["attempt"] = {
                "attempt_id": "a" * 64, "attempt_number": 1,
                "manifest_sha256": "b" * 64,
                "input_artifact_hashes": {}, "previous_attempt_sha256": "",
                "repairs_used": 0, "max_repairs": 1,
            }
            report = candidate_quality_gate.build_report(
                proposal, manifest, patch,
                proposal_path=proposal_path, manifest_path=manifest_path, repo=repo, run_dir=run_dir,
            )

        self.assertEqual("terminal", report["decision"]["repairability"])
        self.assertTrue(any(item["code"] == "candidate_attempt" for item in report["blocker_details"]))
        self.assertEqual("contract_or_policy_violation", report["failure_summary"]["dominant_category"])
        self.assertFalse(report["failure_summary"]["repair_eligible"])


if __name__ == "__main__":
    unittest.main()
