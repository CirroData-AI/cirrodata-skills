#!/usr/bin/env python3
"""Validate structured workflow artifacts against versioned contracts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import validate_artifact_lineage
except ImportError:
    from artifact_metadata import validate_artifact_lineage  # type: ignore


VERSION = "2026-11-16-v3.10-investigation-summary"
SCHEMA_FILES = {
    "cirrodata.investigation-summary/v1": "investigation-summary.schema.json",
    "cirrodata.investigation-action/v1": "investigation-action.schema.json",
    "cirrodata.localization-investigation/v2": "localization-investigation-v2.schema.json",
    "cirrodata.fragment-investigation/v1": "fragment-investigation.schema.json",
    "cirrodata.evaluation-admission-review/v1": "evaluation-admission-review.schema.json",
    "cirrodata.read-only-context-request/v1": "read-only-context-request.schema.json",
    "cirrodata.localization-review-approval/v1": "localization-review.schema.json",
    "cirrodata.investigation-semantics/v1": "investigation-semantics.schema.json",
    "cirrodata.localization-investigation/v1": "localization-investigation.schema.json",
    "cirrodata.evaluation-receipt/v1": "evaluation-receipt.schema.json",
    "cirrodata.evaluation-admission/v1": "evaluation-admission.schema.json",
    "cirrodata.evaluation-baseline/v1": "evaluation-baseline.schema.json",
    "cirrodata.replay-runtime-options/v1": "replay-runtime-options.schema.json",
    "cirrodata.planning-failure/v1": "planning-failure.schema.json",
    "cirrodata.branch-capabilities/v1": "branch-capabilities.schema.json",
    "cirrodata.branch-inspection/v1": "branch-inspection.schema.json",
    "cirrodata.branch-assessment/v1": "branch-assessment.schema.json",
    "cirrodata.evidence-archive/v1": "evidence-archive.schema.json",
    "cirrodata.branch-overlays/v1": "branch-overlays.schema.json",
    "cirrodata.replay-scenario/v1": "replay-scenario.schema.json",
    "cirrodata.project-config/v1": "project-config.schema.json",
    "cirrodata.issue-draft/v1": "issue-draft.schema.json",
    "cirrodata.issue-draft/v2": "issue-draft-v2.schema.json",
    "cirrodata.task-diagnostic/v1": "task-diagnostic.schema.json",
    "cirrodata.localization-rules/v2": "localization-rules-v2.schema.json",
    "cirrodata.repair-cycle-input/v1": "repair-cycle-input.schema.json",
    "cirrodata.repository-drift-declaration/v1": "repository-drift-declaration.schema.json",
    "cirrodata.run-manifest/v1": "run-manifest.schema.json",
    "cirrodata.artifact-inventory/v1": "artifact-inventory.schema.json",
    "cirrodata.artifact-metadata/v1": "artifact-metadata.schema.json",
    "cirrodata.patch-plan/v1": "patch-plan.schema.json",
    "cirrodata.context-pack/v1": "context-pack.schema.json",
    "cirrodata.patch-edit-manifest/v1": "patch-edit-manifest.schema.json",
    "cirrodata.patch-edit-manifest/v2": "patch-edit-manifest-v2.schema.json",
    "cirrodata.test-execution/v1": "test-execution.schema.json",
    "cirrodata.test-execution/v2": "test-execution-v2.schema.json",
    "cirrodata.loop-state/v1": "loop-state.schema.json",
    "cirrodata.loop-state/v2": "loop-state-v2.schema.json",
    "cirrodata.loop-state/v3": "loop-state-v3.schema.json",
    "cirrodata.spec-change/v1": "spec-change.schema.json",
    "cirrodata.evidence/v1": "evidence.schema.json",
    "cirrodata.regression-evidence-report/v1": "regression-evidence-report.schema.json",
    "cirrodata.pr-check/v1": "pr-check.schema.json",
    "cirrodata.failure-analysis/v1": "failure-analysis.schema.json",
    "cirrodata.case-card/v1": "case-card.schema.json",
    "cirrodata.patch-execution/v1": "patch-execution.schema.json",
    "cirrodata.patch-verification/v1": "patch-verification.schema.json",
    "cirrodata.patch-verification/v2": "patch-verification-v2.schema.json",
    "cirrodata.patch-verification/v3": "patch-verification-v3.schema.json",
    "cirrodata.patch-proposal/v1": "patch-proposal.schema.json",
    "cirrodata.patch-proposal/v2": "patch-proposal-v2.schema.json",
    "cirrodata.patch-proposal/v3": "patch-proposal-v3.schema.json",
    "cirrodata.test-runtime/v1": "test-runtime.schema.json",
    "cirrodata.test-runtime/v2": "test-runtime-v2.schema.json",
    "cirrodata.commit-plan/v1": "commit-plan.schema.json",
    "cirrodata.candidate-quality/v1": "candidate-quality.schema.json",
    "cirrodata.candidate-quality/v2": "candidate-quality-v2.schema.json",
    "cirrodata.delivery-status/v1": "delivery-status.schema.json",
}
FALLBACK_REQUIRED = {
    "cirrodata.investigation-summary/v1": ["state", "read_facts", "caller_interpretations", "gaps", "next_requests", "allowed_files", "required_tests", "automatic_mutation_authorized"],
    "cirrodata.investigation-action/v1": ["run_id", "input_sha256", "parent_sha256", "state", "allowed_files", "automatic_mutation_authorized"],
    "cirrodata.localization-investigation/v2": ["run_id", "baseline_commit", "input_sha256", "relation_binding", "allowed_files", "required_tests", "automatic_mutation_authorized"],
    "cirrodata.fragment-investigation/v1": ["run_id", "baseline_commit", "input_sha256", "parent_sha256", "fragments", "allowed_files", "required_tests", "automatic_mutation_authorized"],
    "cirrodata.evaluation-admission-review/v1": ["case_id", "input_receipt_sha256", "first_result_receipt_sha256", "previous_review_receipt_sha256", "exposure", "reproduction_ready", "version_applicability", "reviewer", "rationale", "evidence"],
    "cirrodata.read-only-context-request/v1": ["baseline_commit", "read_only", "files"],
    "cirrodata.localization-review-approval/v1": ["payload", "approval"],
    "cirrodata.investigation-semantics/v1": ["sql_types", "non_function_calls", "operations"],
    "cirrodata.localization-investigation/v1": ["run_id", "mode", "baseline_commit", "input_sha256", "status", "files", "allowed_files", "allowed_test_files", "required_tests", "automatic_mutation_authorized"],
    "cirrodata.evaluation-receipt/v1": ["recorded_at", "payload", "payload_sha256", "claim"],
    "cirrodata.evaluation-admission/v1": ["case_id", "family_id", "domain", "branch", "repository_commit", "source_kind", "exposure", "reviewer", "review_evidence", "reproduction_ready"],
    "cirrodata.evaluation-baseline/v1": ["product_version", "control_commit", "localization_rules_sha256", "branch_overlays_sha256", "budget", "claim"],
    "cirrodata.replay-runtime-options/v1": ["run_id", "baseline_commit", "make_options", "configured_at"],
    "cirrodata.planning-failure/v1": ["status", "code", "message", "action", "repository", "base_ref"],
    "cirrodata.branch-capabilities/v1": ["branches"],
    "cirrodata.branch-inspection/v1": ["generated_at", "status", "branch", "profile", "repository", "environment", "domains", "blockers", "qualification_promoted"],
    "cirrodata.branch-assessment/v1": ["generated_at", "branch", "domain", "baseline_commit", "run_fingerprint", "levels", "claim"],
    "cirrodata.evidence-archive/v1": ["generated_at", "authoritative", "redaction_review_required", "files"],
    "cirrodata.branch-overlays/v1": ["branches"],
    "cirrodata.replay-scenario/v1": ["scenario_id", "purpose", "branch", "domain", "baseline_commit", "files", "expected_result", "parameters", "execution_steps", "cleanup_steps", "export_paths"],
    "cirrodata.project-config/v1": ["repository", "base_ref", "configured_at"],
    "cirrodata.issue-draft/v1": ["run_id", "created_at", "updated_at", "issue_ref", "fields", "attachments"],
    "cirrodata.issue-draft/v2": ["run_id", "created_at", "updated_at", "issue_ref", "fields", "attachments", "problem_type", "validation_purpose", "evidence_kinds", "revision_count"],
    "cirrodata.task-diagnostic/v1": ["product_version", "task_fingerprint", "generated_at", "classification", "input", "progress", "timing", "redaction"],
    "cirrodata.localization-rules/v2": ["domains", "rules"],
    "cirrodata.repair-cycle-input/v1": ["status", "created_at", "run_id", "workspace", "run_dir", "input_root", "query", "repository", "evidence", "allowed_read_roots", "source_policy", "binding_sha256"],
    "cirrodata.repository-drift-declaration/v1": ["reviewer", "entries"],
    "cirrodata.run-manifest/v1": ["run_id", "workflow", "query_sha256", "created_at", "updated_at", "repo", "generator"],
    "cirrodata.artifact-inventory/v1": ["run_id", "generated_at", "repo_state", "artifact_count", "artifacts", "generator"],
    "cirrodata.artifact-metadata/v1": ["run_id", "artifact_type", "generated_at", "producer", "parent_artifacts", "lineage_status"],
    "cirrodata.patch-plan/v1": ["version", "task", "evidence", "patch_permission", "inputs"],
    "cirrodata.context-pack/v1": ["version", "task", "summary", "context_files", "selected_tests"],
    "cirrodata.patch-edit-manifest/v1": ["script_version", "mode", "allowed_files", "required_tests", "inputs"],
    "cirrodata.patch-edit-manifest/v2": ["script_version", "mode", "allowed_files", "required_tests", "regression_test_policy", "inputs"],
    "cirrodata.test-execution/v1": ["version", "repo_dir", "selected_tests_file", "summary", "results"],
    "cirrodata.test-execution/v2": ["version", "repo_dir", "selected_tests_file", "summary", "results", "issue_reproduction"],
    "cirrodata.loop-state/v1": ["artifact_type", "generator", "status", "scope", "validation", "source_artifacts"],
    "cirrodata.loop-state/v2": ["artifact_type", "generator", "status", "scope", "validation", "source_artifacts", "candidate_generation"],
    "cirrodata.loop-state/v3": ["artifact_type", "generator", "status", "scope", "validation", "source_artifacts", "candidate_generation", "cycle"],
    "cirrodata.spec-change/v1": ["script_version", "change_id", "title", "patch_permission", "evidence_state", "inputs"],
    "cirrodata.evidence/v1": ["evidence"],
    "cirrodata.regression-evidence-report/v1": ["version", "repo_dir", "candidates_requested", "results", "decision"],
    "cirrodata.pr-check/v1": ["version", "readiness", "confidence", "changed_files_count", "file_summary", "route", "findings"],
    "cirrodata.failure-analysis/v1": ["artifact_type", "analyzer", "summary", "overall_status", "findings", "sources"],
    "cirrodata.case-card/v1": ["metadata", "classification", "flow_summary", "source_artifacts"],
    "cirrodata.patch-execution/v1": ["executor_version", "status", "execute_requested", "repository", "manifest", "patch", "approval", "policy", "before", "after", "rollback", "errors"],
    "cirrodata.patch-verification/v1": ["verifier_version", "status", "repository", "inputs", "checks", "required_tests", "observed_tests", "file_snapshots", "decision", "rollback", "errors"],
    "cirrodata.patch-verification/v2": ["verifier_version", "status", "repository", "inputs", "checks", "required_tests", "observed_tests", "file_snapshots", "decision", "rollback", "errors"],
    "cirrodata.patch-verification/v3": ["verifier_version", "status", "repository", "inputs", "checks", "required_tests", "observed_tests", "issue_reproduction", "file_snapshots", "compatibility_drift", "decision", "rollback", "errors"],
    "cirrodata.patch-proposal/v1": ["proposal_version", "status", "root_cause", "modifications", "semantic_change", "expected_tests", "correspondence", "candidate_patch", "human_review_required", "blockers", "inputs"],
    "cirrodata.patch-proposal/v2": ["proposal_version", "decision", "status", "root_cause", "evidence_refs", "source_policy", "modifications", "semantic_change", "expected_tests", "correspondence", "binding", "candidate_patch", "human_review_required", "blockers", "inputs"],
    "cirrodata.patch-proposal/v3": ["proposal_version", "decision", "status", "root_cause", "evidence_refs", "source_policy", "attempt", "modifications", "semantic_change", "semantic_items", "expected_tests", "test_coverage", "correspondence", "binding", "candidate_patch", "human_review_required", "repairability", "blocker_details", "blockers", "inputs"],
    "cirrodata.test-runtime/v1": ["preflight_version", "status", "repository", "required_tests", "checks", "environment", "decision", "errors", "inputs"],
    "cirrodata.test-runtime/v2": ["preflight_version", "status", "repository", "required_tests", "patch_scope", "artifacts", "checks", "environment", "decision", "errors", "blocker_codes", "inputs"],
    "cirrodata.commit-plan/v1": ["planner_version", "status", "repository", "verification", "allowed_paths", "working_tree_paths", "unrelated_paths", "missing_changes", "hash_mismatches", "commit", "approval", "blockers", "inputs"],
    "cirrodata.candidate-quality/v1": ["gate_version", "status", "run_id", "repository", "proposal", "manifest", "candidate_patch", "checks", "evidence", "semantic_test_coverage", "decision", "blockers", "inputs"],
    "cirrodata.candidate-quality/v2": ["gate_version", "status", "run_id", "repository", "proposal", "manifest", "candidate_patch", "checks", "evidence", "semantic_test_coverage", "attempt", "decision", "blocker_details", "blockers", "inputs"],
    "cirrodata.delivery-status/v1": ["delivery_version", "status", "run_id", "repository", "verification", "commit", "delivery", "policy", "checks", "blockers", "inputs"],
}
RUN_ARTIFACTS = [
    "repair-cycle-input.json",
    "run-manifest.json",
    "artifact-inventory.json",
    "repository-drift-declaration.json",
    "evidence.yaml",
    "post-patch-evidence.yaml",
    "evidence-candidates/regression-batch-execution-report.json",
    "post-patch-evidence-candidates/regression-batch-execution-report.json",
    "patch-plan.json",
    "context-pack/context-pack.json",
    "spec-change/spec-change.json",
    "patch-apply/patch-edit-manifest.json",
    "patch-execution/patch-execution-report.json",
    "patch-verification/patch-verification-report.json",
    "patch-proposal/patch-proposal.json",
    "candidate-quality/candidate-quality-report.json",
    "test-runtime/test-runtime-preflight.json",
    "commit-plan/commit-plan.json",
    "delivery-status/delivery-status.json",
    "test-runs/test-execution-report.json",
    "pr-check-report.json",
    "failure-analysis.json",
    "agent-patch-loop/loop-state.json",
    "case-card.yaml",
    "case-card.json",
]
PROFILE_ARTIFACTS = {
    "bootstrap": ["repair-cycle-input.json"],
    "run-lineage": ["run-manifest.json", "artifact-inventory.json"],
    "repository-drift": ["repository-drift-declaration.json"],
    "core": ["repair-cycle-input.json", "patch-plan.json", "context-pack/context-pack.json", "patch-apply/patch-edit-manifest.json"],
    "patch-ready": ["evidence.yaml", "patch-plan.json", "context-pack/context-pack.json", "spec-change/spec-change.json", "patch-apply/patch-edit-manifest.json"],
    "post-patch": ["patch-plan.json", "context-pack/context-pack.json", "test-runs/test-execution-report.json", "post-patch-evidence-candidates/regression-batch-execution-report.json", "pr-check-report.json", "failure-analysis.json", "agent-patch-loop/loop-state.json"],
    "full-chain": ["evidence.yaml", "patch-plan.json", "context-pack/context-pack.json", "spec-change/spec-change.json", "patch-apply/patch-edit-manifest.json", "test-runs/test-execution-report.json", "pr-check-report.json", "failure-analysis.json", "agent-patch-loop/loop-state.json", "case-card.yaml"],
    "patch-executed": ["patch-apply/patch-edit-manifest.json", "patch-proposal/patch-proposal.json", "candidate-quality/candidate-quality-report.json", "patch-execution/patch-execution-report.json"],
    "patch-verified": ["patch-apply/patch-edit-manifest.json", "patch-proposal/patch-proposal.json", "candidate-quality/candidate-quality-report.json", "patch-execution/patch-execution-report.json", "test-runtime/test-runtime-preflight.json", "test-runs/test-execution-report.json", "patch-verification/patch-verification-report.json"],
    "patch-proposed": ["patch-apply/patch-edit-manifest.json", "patch-proposal/patch-proposal.json", "candidate-quality/candidate-quality-report.json"],
    "test-runtime-ready": ["patch-apply/patch-edit-manifest.json", "test-runtime/test-runtime-preflight.json"],
    "commit-ready": ["patch-verification/patch-verification-report.json", "commit-plan/commit-plan.json"],
    "run-closed": ["patch-verification/patch-verification-report.json", "commit-plan/commit-plan.json", "delivery-status/delivery-status.json"],
}
PROFILE_ARTIFACTS["replay-runtime"] = ["repair-cycle-input.json", "replay-runtime-options.json"]
BOUND_LINEAGE_PROFILES = set(PROFILE_ARTIFACTS) - {"bootstrap", "run-lineage", "repository-drift", "replay-runtime"}
STANDALONE_CONTRACTS = {
    "cirrodata.investigation-summary/v1",
    "cirrodata.investigation-action/v1",
    "cirrodata.localization-investigation/v2",
    "cirrodata.fragment-investigation/v1",
    "cirrodata.evaluation-admission-review/v1",
    "cirrodata.evaluation-receipt/v1",
    "cirrodata.read-only-context-request/v1",
    "cirrodata.localization-review-approval/v1",
    "cirrodata.investigation-semantics/v1",
    "cirrodata.localization-investigation/v1",
    "cirrodata.replay-runtime-options/v1",
    "cirrodata.branch-inspection/v1",
    "cirrodata.branch-assessment/v1",
    "cirrodata.evidence-archive/v1",
    "cirrodata.branch-capabilities/v1",
    "cirrodata.branch-overlays/v1",
    "cirrodata.replay-scenario/v1",
    "cirrodata.project-config/v1",
    "cirrodata.issue-draft/v1",
    "cirrodata.issue-draft/v2",
    "cirrodata.task-diagnostic/v1",
    "cirrodata.localization-rules/v2",
    "cirrodata.repair-cycle-input/v1",
    "cirrodata.repository-drift-declaration/v1",
    "cirrodata.run-manifest/v1",
    "cirrodata.artifact-inventory/v1",
}


def discover_run_artifacts(run_dir: Path, profile: Optional[str] = None) -> List[str]:
    """Discover either the full run or only artifacts owned by one strict profile."""
    relative_paths = PROFILE_ARTIFACTS[profile] if profile else RUN_ARTIFACTS
    return [str(run_dir / rel) for rel in relative_paths if (run_dir / rel).is_file()]


def profile_semantic_results(profile: str, run_dir: Path) -> List[Dict[str, Any]]:
    """Enforce workflow-state gates that JSON Schema cannot express."""
    requirements = {
        "patch-verified": ("patch-verification/patch-verification-report.json", {"issue_verified"}),
        "patch-proposed": ("patch-proposal/patch-proposal.json", {"ready_for_review"}),
        "test-runtime-ready": ("test-runtime/test-runtime-preflight.json", {"ready"}),
        "commit-ready": ("commit-plan/commit-plan.json", {"ready", "committed"}),
        "run-closed": ("delivery-status/delivery-status.json", {"closed"}),
    }
    results: List[Dict[str, Any]] = []
    if profile in BOUND_LINEAGE_PROFILES:
        for rel_path in PROFILE_ARTIFACTS[profile]:
            path = run_dir / rel_path
            if not path.is_file():
                continue
            try:
                metadata = read_object(path).get("artifact_metadata")
            except Exception as exc:
                results.append({"path": str(path), "status": "failure", "engine": "profile-lineage", "errors": [str(exc)]})
                continue
            if isinstance(metadata, dict) and (metadata.get("lineage_status") != "bound" or metadata.get("run_id") == "legacy-unscoped"):
                results.append({
                    "path": str(path),
                    "status": "failure",
                    "engine": "profile-lineage",
                    "errors": [f"profile {profile} requires bound run lineage"],
                })
    if profile in requirements:
        rel_path, accepted = requirements[profile]
        path = run_dir / rel_path
        if path.is_file():
            try:
                status = str(read_object(path).get("status") or "")
            except Exception as exc:
                results.append({"path": str(path), "status": "failure", "engine": "profile-semantic", "errors": [str(exc)]})
            else:
                if status not in accepted:
                    results.append({
                        "path": str(path),
                        "status": "failure",
                        "engine": "profile-semantic",
                        "errors": [f"profile {profile} requires status in {sorted(accepted)}, actual={status or '(missing)'}"],
                    })

    if profile == "patch-proposed":
        proposal_path = run_dir / "patch-proposal/patch-proposal.json"
        if proposal_path.is_file():
            try:
                proposal = read_object(proposal_path)
                if proposal.get("schema_version") in {"cirrodata.patch-proposal/v2", "cirrodata.patch-proposal/v3"}:
                    errors: List[str] = []
                    if proposal.get("decision") != "propose_patch":
                        errors.append("ready patch proposal decision must be propose_patch")
                    if not isinstance(proposal.get("candidate_patch"), dict):
                        errors.append("ready patch proposal must contain candidate_patch")
                    if proposal.get("blockers"):
                        errors.append("ready patch proposal must not contain blockers")
                    source_policy = proposal.get("source_policy") if isinstance(proposal.get("source_policy"), dict) else {}
                    if source_policy.get("historical_fix_used") is not False or source_policy.get("prior_run_candidate_used") is not False:
                        errors.append("ready patch proposal source policy is contaminated")
                    if proposal.get("schema_version") == "cirrodata.patch-proposal/v3":
                        if not isinstance(proposal.get("attempt"), dict):
                            errors.append("ready v3 patch proposal must contain attempt binding")
                        if not proposal.get("semantic_items") or not proposal.get("test_coverage"):
                            errors.append("ready v3 patch proposal must contain explicit semantic coverage")
                    if errors:
                        results.append({"path": str(proposal_path), "status": "failure", "engine": "profile-semantic", "errors": errors})
            except Exception as exc:
                results.append({"path": str(proposal_path), "status": "failure", "engine": "profile-semantic", "errors": [str(exc)]})

    if profile in {"patch-proposed", "patch-executed", "patch-verified"}:
        quality_path = run_dir / "candidate-quality/candidate-quality-report.json"
        if quality_path.is_file():
            try:
                quality = read_object(quality_path)
                errors = []
                if quality.get("status") != "passed":
                    errors.append(f"candidate quality status must be passed, actual={quality.get('status') or '(missing)'}")
                if not (quality.get("decision") or {}).get("executor_allowed"):
                    errors.append("candidate quality gate does not allow executor")
                if quality.get("blockers"):
                    errors.append("candidate quality gate contains blockers")
                if errors:
                    results.append({"path": str(quality_path), "status": "failure", "engine": "profile-semantic", "errors": errors})
            except Exception as exc:
                results.append({"path": str(quality_path), "status": "failure", "engine": "profile-semantic", "errors": [str(exc)]})

    if profile == "run-closed":
        delivery_path = run_dir / "delivery-status/delivery-status.json"
        if delivery_path.is_file():
            try:
                report = read_object(delivery_path)
                delivery = report.get("delivery") if isinstance(report.get("delivery"), dict) else {}
                state = delivery.get("state")
                errors = []
                if delivery.get("default_stop") != "committed_local":
                    errors.append("delivery default_stop must be committed_local")
                if state == "committed_local":
                    if delivery.get("external_delivery_confirmed") or delivery.get("remote_url") or delivery.get("remote_ref"):
                        errors.append("committed_local must not claim external delivery")
                elif state == "pushed_fork":
                    if not delivery.get("external_delivery_confirmed") or not delivery.get("remote_url") or not delivery.get("remote_ref"):
                        errors.append("pushed_fork requires confirmed remote delivery")
                    if delivery.get("submitted_to_upstream") or delivery.get("upstream_submission_authorized") or delivery.get("pull_request_url"):
                        errors.append("pushed_fork must not claim upstream submission")
                elif state == "submitted_upstream":
                    if not delivery.get("external_delivery_confirmed") or not delivery.get("upstream_submission_authorized"):
                        errors.append("submitted_upstream requires confirmed delivery and separate authorization")
                    if not delivery.get("submitted_to_upstream") or not delivery.get("pull_request_url"):
                        errors.append("submitted_upstream requires submission flag and pull request URL")
                if errors:
                    results.append({"path": str(delivery_path), "status": "failure", "engine": "profile-semantic", "errors": errors})
            except Exception as exc:
                results.append({"path": str(delivery_path), "status": "failure", "engine": "profile-semantic", "errors": [str(exc)]})

    if profile in {"test-runtime-ready", "patch-verified"}:
        runtime_path = run_dir / "test-runtime/test-runtime-preflight.json"
        if runtime_path.is_file():
            try:
                runtime = read_object(runtime_path)
                if runtime.get("schema_version") != "cirrodata.test-runtime/v2":
                    return results
                scope = runtime.get("patch_scope") if isinstance(runtime.get("patch_scope"), dict) else {}
                modules = scope.get("modules") if isinstance(scope.get("modules"), list) else None
                artifacts = runtime.get("artifacts") if isinstance(runtime.get("artifacts"), dict) else {}
                errors: List[str] = []
                if modules is None:
                    errors.append("runtime patch_scope.modules is missing")
                if runtime.get("blocker_codes"):
                    errors.append(f"runtime blocker_codes must be empty: {runtime.get('blocker_codes')}")
                for module in modules or []:
                    artifact = artifacts.get(module) if isinstance(artifacts.get(module), dict) else {}
                    if artifact.get("hash_match") is not True or artifact.get("fresh") is not True:
                        errors.append(f"runtime artifact provenance failed for module: {module}")
                if errors:
                    results.append({"path": str(runtime_path), "status": "failure", "engine": "profile-semantic", "errors": errors})
            except Exception as exc:
                results.append({"path": str(runtime_path), "status": "failure", "engine": "profile-semantic", "errors": [str(exc)]})
    return results


def read_object(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise ValueError("PyYAML is required to validate YAML artifacts") from exc
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("artifact root must be an object")
    return data


def fallback_validate(payload: Dict[str, Any]) -> List[str]:
    version = str(payload.get("schema_version") or "")
    if version not in FALLBACK_REQUIRED:
        return [f"unsupported schema_version: {version or '(missing)'}"]
    errors = [f"missing required field: {key}" for key in FALLBACK_REQUIRED[version] if key not in payload]
    if version == "cirrodata.evaluation-admission-review/v1":
        errors.append("admission review requires jsonschema; fail closed without full schema validation")
    if version == "cirrodata.evaluation-receipt/v1" and isinstance(payload.get("payload"), dict) and payload["payload"].get("kind") == "admission_review":
        errors.append("admission review receipt requires jsonschema; fail closed without full schema validation")
    if version == "cirrodata.read-only-context-request/v1":
        if payload.get("read_only") is not True or not isinstance(payload.get("files"), list) or not 1 <= len(payload["files"]) <= 3:
            errors.append("read-only context needs read_only=true and 1..3 files")
    if version == "cirrodata.localization-review-approval/v1":
        review = payload.get("payload") or {}
        if review.get('authority') == 'approve_declared_candidates_only':
            errors.append('mapped semantic review requires jsonschema; fail closed without full schema validation')
        if review.get("authority") != "narrow_existing_manifest_only" or review.get("execution_authorized") is not False:
            errors.append("localization review cannot grant execution or wider scope")
    if version in ("cirrodata.fragment-investigation/v1", "cirrodata.localization-investigation/v2", "cirrodata.investigation-action/v1", "cirrodata.investigation-summary/v1"):
        errors.append('versioned investigation requires full schema validation; fail closed')
    if version == "cirrodata.localization-investigation/v1":
        if payload.get("mode") != "investigation_only" or payload.get("automatic_mutation_authorized") is not False:
            errors.append("investigation must remain read-only")
        for key in ("allowed_files", "allowed_test_files", "required_tests"):
            if payload.get(key) != []:
                errors.append(f"investigation {key} must be empty")
    if version == "cirrodata.artifact-metadata/v1":
        errors.extend(validate_artifact_lineage(payload))
    elif version not in STANDALONE_CONTRACTS:
        errors.extend(validate_artifact_lineage(payload.get("artifact_metadata")))
    return errors


def validate_path(path: Path, schema_dir: Path) -> Dict[str, Any]:
    try:
        payload = read_object(path)
    except Exception as exc:
        return {"path": str(path), "status": "failure", "engine": "none", "errors": [str(exc)]}
    version = str(payload.get("schema_version") or "")
    schema_name = SCHEMA_FILES.get(version)
    if not schema_name:
        return {"path": str(path), "status": "failure", "engine": "none", "errors": [f"unsupported schema_version: {version or '(missing)'}"]}
    try:
        import jsonschema  # type: ignore

        schema_path = (schema_dir / schema_name).resolve()
        schema = read_object(schema_path)
        resolver = jsonschema.RefResolver(base_uri=schema_path.as_uri(), referrer=schema)
        validator = jsonschema.Draft202012Validator(schema, resolver=resolver, format_checker=jsonschema.FormatChecker())
        errors = [error.message for error in sorted(validator.iter_errors(payload), key=lambda item: list(item.path))]
        if version == "cirrodata.artifact-metadata/v1":
            errors.extend(validate_artifact_lineage(payload))
        elif version not in STANDALONE_CONTRACTS:
            errors.extend(validate_artifact_lineage(payload.get("artifact_metadata")))
        engine = "jsonschema"
    except ImportError:
        errors = fallback_validate(payload)
        engine = "builtin-fallback"
    return {"path": str(path), "schema_version": version, "status": "failure" if errors else "pass", "engine": engine, "errors": errors}


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate CirroData workflow JSON/YAML artifact contracts.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--schema-dir", default="schemas")
    parser.add_argument("--run-dir", default="")
    parser.add_argument("--strict", action="store_true", help="Fail when profile-required artifacts are missing.")
    parser.add_argument("--profile", choices=sorted(PROFILE_ARTIFACTS), default="core")
    parser.add_argument("artifacts", nargs="*")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    artifacts = list(args.artifacts)
    if args.run_dir:
        run_dir = Path(args.run_dir).expanduser().resolve()
        artifacts.extend(discover_run_artifacts(run_dir, args.profile if args.strict else None))
    artifacts = list(dict.fromkeys(artifacts))
    if not artifacts and not args.strict:
        print(json.dumps({"version": VERSION, "results": [], "status": "no_artifacts"}, ensure_ascii=False, indent=2))
        return 0
    schema_dir = Path(args.schema_dir).expanduser().resolve()
    results = [validate_path(Path(raw).expanduser().resolve(), schema_dir) for raw in artifacts]
    if args.strict:
        run_dir = Path(args.run_dir).expanduser().resolve()
        for rel in PROFILE_ARTIFACTS[args.profile]:
            path = run_dir / rel
            if not path.is_file():
                results.append({"path": str(path), "status": "failure", "engine": "profile", "errors": [f"missing required artifact for profile {args.profile}"]})
        results.extend(profile_semantic_results(args.profile, run_dir))
    print(json.dumps({"version": VERSION, "results": results}, ensure_ascii=False, indent=2))
    return 1 if any(item["status"] == "failure" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
