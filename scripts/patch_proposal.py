#!/usr/bin/env python3
"""Bind a coding-agent candidate decision to one reviewed manifest and repository state."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.candidate_failure_contract import (
        blocker_detail as classified_blocker,
        failure_summary,
        repair_eligible,
    )
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from scripts.patch_executor import (
        PatchExecutorError,
        dirty_paths,
        git_apply_check,
        parse_patch_paths,
        validate_manifest,
        validate_repo,
        validate_repo_binding,
    )
except ImportError:
    from candidate_failure_contract import (  # type: ignore
        blocker_detail as classified_blocker,
        failure_summary,
        repair_eligible,
    )
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file, validate_artifact_lineage  # type: ignore
    from patch_executor import (  # type: ignore
        PatchExecutorError,
        dirty_paths,
        git_apply_check,
        parse_patch_paths,
        validate_manifest,
        validate_repo,
        validate_repo_binding,
    )


VERSION = "2026-09-16-v3.5-manifest-v2-regression-unit"
SCHEMA_VERSION = "cirrodata.patch-proposal/v3"
DECISIONS = {"propose_patch", "blocked"}
class ProposalError(RuntimeError):
    pass


def read_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProposalError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ProposalError(f"JSON root must be an object: {path}")
    return value


def strings(values: Any) -> List[str]:
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(str(value).strip() for value in values if str(value).strip()))


def blocker(code: str, message: str) -> Dict[str, str]:
    return classified_blocker(code, message)


def refresh_blocker_decision(report: Dict[str, Any]) -> None:
    """Recompute proposal status after repository/apply checks add blockers."""
    details = report.get("blocker_details") if isinstance(report.get("blocker_details"), list) else []
    if not details:
        return
    report["status"] = "blocked"
    report["blockers"] = list(dict.fromkeys(
        str(item.get("message") or "") for item in details if isinstance(item, dict) and item.get("message")
    ))
    only_repairable = repair_eligible(details)
    attempt = report.get("attempt") if isinstance(report.get("attempt"), dict) else {}
    repairs_used = int(attempt.get("repairs_used") or 0)
    max_repairs = int(attempt.get("max_repairs") or 1)
    repairability = report.get("repairability") if isinstance(report.get("repairability"), dict) else {}
    repairability["status"] = (
        "repair_once" if only_repairable and repairs_used < max_repairs else "terminal"
    )
    repairability["repairs_used"] = repairs_used
    repairability["max_repairs"] = max_repairs
    report["repairability"] = repairability
    report["failure_summary"] = failure_summary(details)


def validate_attempt_binding(
    loop_state: Dict[str, Any],
    manifest_sha256: str,
    expected_run_id: str = "",
) -> tuple[Dict[str, Any], List[Dict[str, str]]]:
    details: List[Dict[str, str]] = []
    if loop_state.get("schema_version") not in {"cirrodata.loop-state/v2", "cirrodata.loop-state/v3"}:
        details.append(blocker("attempt_loop_schema_invalid", "candidate attempt requires cirrodata.loop-state/v2 or v3"))
    metadata = loop_state.get("artifact_metadata") if isinstance(loop_state.get("artifact_metadata"), dict) else {}
    lineage_errors = validate_artifact_lineage(metadata)
    if lineage_errors or metadata.get("lineage_status") != "bound":
        details.append(blocker("attempt_lineage_invalid", "; ".join(lineage_errors) or "loop-state lineage is not bound"))
    if expected_run_id and metadata.get("run_id") != expected_run_id:
        details.append(blocker("attempt_cross_run_input", "loop-state run_id does not match patch manifest run_id"))
    generation = loop_state.get("candidate_generation") if isinstance(loop_state.get("candidate_generation"), dict) else {}
    attempt = generation.get("attempt") if isinstance(generation.get("attempt"), dict) else {}
    if not attempt:
        details.append(blocker("attempt_missing", "candidate_generation.attempt is required"))
        return {}, details
    if attempt.get("status") != "prepared":
        details.append(blocker("attempt_state_invalid", f"attempt status must be prepared, actual={attempt.get('status') or 'missing'}"))
    if attempt.get("manifest_sha256") != manifest_sha256:
        details.append(blocker("attempt_manifest_drift", "attempt manifest SHA-256 does not match current manifest"))
    attempt_number = int(attempt.get("attempt_number") or 0)
    repairs_used = int(attempt.get("repairs_used") or 0)
    previous_sha = str(attempt.get("previous_attempt_sha256") or "")
    budget_valid = (
        attempt.get("max_repairs") == 1
        and (
            (attempt_number == 1 and repairs_used == 0 and not previous_sha)
            or (
                attempt_number == 2
                and repairs_used == 1
                and len(previous_sha) == 64
                and all(char in "0123456789abcdef" for char in previous_sha)
            )
        )
    )
    if not budget_valid:
        details.append(blocker("attempt_budget_invalid", "candidate attempt must be initial #1 or the single bound repair #2"))
    if attempt.get("manifest_immutable") is not True:
        details.append(blocker("attempt_manifest_mutable", "candidate attempt must declare manifest_immutable=true"))
    attempt_id = str(attempt.get("attempt_id") or "")
    if len(attempt_id) != 64 or any(char not in "0123456789abcdef" for char in attempt_id):
        details.append(blocker("attempt_identity_invalid", "attempt_id must be a lowercase SHA-256 digest"))
    return {
        "attempt_id": attempt_id,
        "attempt_number": attempt_number,
        "manifest_sha256": str(attempt.get("manifest_sha256") or ""),
        "input_artifact_hashes": dict(attempt.get("input_artifact_hashes") or {}),
        "previous_attempt_sha256": previous_sha,
        "repairs_used": repairs_used,
        "max_repairs": int(attempt.get("max_repairs") or 0),
    }, details


def build_proposal(
    draft: Dict[str, Any],
    manifest: Dict[str, Any],
    patch_path: Optional[Path],
    *,
    repository_binding: Optional[Dict[str, Any]] = None,
    manifest_sha256: str = "",
    attempt_binding: Optional[Dict[str, Any]] = None,
    attempt_errors: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    decision = str(draft.get("decision") or "propose_patch").strip()
    allowed = strings(manifest.get("allowed_files")) + strings(manifest.get("allowed_test_files"))
    required_tests = strings(manifest.get("required_tests"))
    regression_policy = manifest.get("regression_test_policy") if isinstance(manifest.get("regression_test_policy"), dict) else {}
    modifications = draft.get("modifications") if isinstance(draft.get("modifications"), list) else []
    intents: Dict[str, str] = {}
    modification_semantics: Dict[str, List[str]] = {}
    for item in modifications:
        if isinstance(item, dict) and str(item.get("path") or "").strip():
            intents[str(item["path"]).strip()] = str(item.get("intent") or "").strip()
            modification_semantics[str(item["path"]).strip()] = strings(item.get("semantic_refs"))
    semantic = draft.get("semantic_change") if isinstance(draft.get("semantic_change"), dict) else {}
    root_cause = str(draft.get("root_cause") or "").strip()
    expected_tests = strings(draft.get("expected_tests"))
    evidence_refs = strings(draft.get("evidence_refs"))
    source_policy = draft.get("source_policy") if isinstance(draft.get("source_policy"), dict) else {}
    declared_blockers = strings(draft.get("blockers"))
    semantic_items = []
    for item in draft.get("semantic_items") or []:
        if isinstance(item, dict):
            semantic_items.append({
                "id": str(item.get("id") or "").strip(),
                "kind": str(item.get("kind") or "").strip(),
                "description": str(item.get("description") or "").strip(),
            })
    test_coverage = []
    for item in draft.get("test_coverage") or []:
        if isinstance(item, dict):
            test_coverage.append({
                "semantic_ref": str(item.get("semantic_ref") or "").strip(),
                "tests": strings(item.get("tests")),
                "rationale": str(item.get("rationale") or "").strip(),
            })
    blocker_details: List[Dict[str, str]] = list(attempt_errors or [])

    def add(code: str, message: str) -> None:
        blocker_details.append(blocker(code, message))

    if decision not in DECISIONS:
        add("decision_invalid", f"decision must be one of {sorted(DECISIONS)}")
    if not root_cause:
        add("root_cause_missing", "root_cause is required")
    if not evidence_refs:
        add("root_cause_evidence_missing", "evidence_refs is required")
    if source_policy.get("historical_fix_used") is not False:
        add("historical_fix_contamination", "source_policy.historical_fix_used must be false")
    if source_policy.get("prior_run_candidate_used") is not False:
        add("prior_run_contamination", "source_policy.prior_run_candidate_used must be false")
    if not attempt_binding:
        add("attempt_missing", "candidate attempt binding is required")

    patch_paths: List[str] = []
    candidate_patch: Optional[Dict[str, Any]] = None
    if patch_path is not None and patch_path.is_file():
        patch_paths = parse_patch_paths(patch_path.read_text(encoding="utf-8"))
        candidate_patch = {"path": str(patch_path.resolve()), "sha256": sha256_file(patch_path)}

    unauthorized = [path for path in patch_paths if path not in allowed]
    missing_intents = [path for path in patch_paths if not intents.get(path)]
    extra_intents = [path for path in intents if path not in patch_paths]
    missing_tests = [path for path in required_tests if path not in expected_tests]
    extra_tests = [path for path in expected_tests if path not in required_tests]

    if decision == "propose_patch":
        if candidate_patch is None:
            add("candidate_patch_missing", "candidate.patch is required for propose_patch")
        if unauthorized:
            add("manifest_scope_violation", "patch paths outside manifest: " + ", ".join(unauthorized))
        if missing_intents:
            add("missing_file_intent", "missing per-file intent: " + ", ".join(missing_intents))
        if extra_intents:
            add("extra_file_intent", "proposal intents not present in patch: " + ", ".join(extra_intents))
        if missing_tests or extra_tests:
            add("test_set_mismatch", f"expected_tests must exactly match manifest required_tests; missing={missing_tests}, extra={extra_tests}")
        regression_action = str(regression_policy.get("action") or "")
        regression_targets = strings(regression_policy.get("test_files"))
        if regression_policy.get("golden_output") == "required":
            regression_targets += strings(regression_policy.get("expected_output_files"))
        if regression_action in {"modify_existing", "create_new"}:
            missing_regression_changes = [path for path in regression_targets if path not in patch_paths]
            if missing_regression_changes:
                add(
                    "regression_test_change_missing",
                    "candidate must change the declared regression test files: "
                    + ", ".join(missing_regression_changes),
                )
        elif regression_action == "required":
            add("regression_test_contract_unresolved", "manifest requires a regression-test authoring decision")
        elif regression_action == "not_required":
            waiver = regression_policy.get("waiver") if isinstance(regression_policy.get("waiver"), dict) else {}
            if len(str(waiver.get("reason") or "").strip()) < 20 or not waiver.get("reviewer") or not waiver.get("reviewed_at"):
                add("regression_test_waiver_invalid", "not_required requires a reviewed waiver")
        missing_semantics = [key for key in ("before", "after") if not str(semantic.get(key) or "").strip()]
        if missing_semantics:
            add("semantic_contract_incomplete", "semantic_change missing: " + ", ".join(missing_semantics))
        semantic_ids = [item["id"] for item in semantic_items if item["id"]]
        duplicate_semantic_ids = sorted({item for item in semantic_ids if semantic_ids.count(item) > 1})
        if not semantic_items or any(not item["id"] or not item["kind"] or not item["description"] for item in semantic_items):
            add("semantic_items_missing", "semantic_items requires non-empty id, kind, and description entries")
        if duplicate_semantic_ids:
            add("semantic_item_duplicate", "duplicate semantic item ids: " + ", ".join(duplicate_semantic_ids))
        semantic_id_set = set(semantic_ids)
        missing_modification_refs = [path for path in patch_paths if not modification_semantics.get(path)]
        invalid_modification_refs = sorted({ref for refs in modification_semantics.values() for ref in refs if ref not in semantic_id_set})
        referenced_semantics = {ref for refs in modification_semantics.values() for ref in refs}
        unreferenced_semantics = sorted(semantic_id_set - referenced_semantics)
        if missing_modification_refs:
            add("modification_semantic_refs_missing", "modifications missing semantic_refs: " + ", ".join(missing_modification_refs))
        if invalid_modification_refs:
            add("modification_semantic_ref_invalid", "unknown modification semantic_refs: " + ", ".join(invalid_modification_refs))
        if unreferenced_semantics:
            add("semantic_item_unreferenced", "semantic items not referenced by a modification: " + ", ".join(unreferenced_semantics))
        if not test_coverage:
            add("test_coverage_missing", "explicit test_coverage is required")
        invalid_coverage = [
            item for item in test_coverage
            if not item["semantic_ref"]
            or item["semantic_ref"] not in semantic_id_set
            or not item["tests"]
            or not set(item["tests"]).issubset(set(expected_tests))
            or not item["rationale"]
        ]
        if invalid_coverage:
            add("test_coverage_invalid", "test_coverage must reference known semantics and exact expected tests with rationale")
        covered_semantics = {item["semantic_ref"] for item in test_coverage if item["semantic_ref"] in semantic_id_set}
        uncovered_semantics = sorted(semantic_id_set - covered_semantics)
        covered_tests = {test for item in test_coverage for test in item["tests"]}
        uncovered_tests = sorted(set(expected_tests) - covered_tests)
        if uncovered_semantics:
            add("semantic_item_uncovered", "semantic items without test coverage: " + ", ".join(uncovered_semantics))
        if uncovered_tests:
            add("required_test_uncovered", "required tests absent from semantic coverage: " + ", ".join(uncovered_tests))
        if declared_blockers:
            for message in declared_blockers:
                add("candidate_declared_blocker", message)
    elif decision == "blocked":
        if candidate_patch is not None:
            add("blocked_candidate_has_patch", "blocked decision must not include candidate.patch")
        if not declared_blockers:
            add("blocked_reason_missing", "blocked decision requires at least one blocker")
        for message in declared_blockers:
            add("candidate_declared_blocker", message)

    unique_details: List[Dict[str, str]] = []
    seen_details = set()
    for item in blocker_details:
        key = (item["code"], item["message"])
        if key not in seen_details:
            seen_details.add(key)
            unique_details.append(item)
    blockers = [item["message"] for item in unique_details]
    only_repairable = repair_eligible(unique_details)
    repairs_used = int((attempt_binding or {}).get("repairs_used") or 0)
    max_repairs = int((attempt_binding or {}).get("max_repairs") or 1)
    repairability = "repair_once" if only_repairable and repairs_used < max_repairs else ("terminal" if unique_details else "none")

    binding = repository_binding or {}
    return {
        "proposal_version": VERSION,
        "decision": decision,
        "status": "ready_for_review" if decision == "propose_patch" and not blockers else "blocked",
        "root_cause": root_cause,
        "evidence_refs": evidence_refs,
        "source_policy": {
            "historical_fix_used": source_policy.get("historical_fix_used"),
            "prior_run_candidate_used": source_policy.get("prior_run_candidate_used"),
        },
        "attempt": dict(attempt_binding or {}),
        "modifications": [
            {"path": path, "intent": intents.get(path, ""), "semantic_refs": modification_semantics.get(path, [])}
            for path in patch_paths
        ],
        "semantic_change": {
            "before": str(semantic.get("before") or "").strip(),
            "after": str(semantic.get("after") or "").strip(),
            "invariants": strings(semantic.get("invariants")),
        },
        "semantic_items": semantic_items,
        "expected_tests": expected_tests,
        "test_coverage": test_coverage,
        "correspondence": {
            "patch_paths": patch_paths,
            "manifest_allowed_paths": allowed,
            "required_tests": required_tests,
            "unauthorized_paths": unauthorized,
            "missing_intents": missing_intents,
            "extra_intents": extra_intents,
            "missing_tests": missing_tests,
            "extra_tests": extra_tests,
        },
        "binding": {
            "run_id": str(binding.get("run_id") or ""),
            "repo_path": str(binding.get("path") or ""),
            "base_ref": str(binding.get("base_ref") or ""),
            "head_sha": str(binding.get("head_sha") or ""),
            "repo_state_sha256": str(binding.get("state_sha256") or ""),
            "manifest_sha256": manifest_sha256,
            "candidate_patch_sha256": str((candidate_patch or {}).get("sha256") or ""),
        },
        "candidate_patch": candidate_patch,
        "human_review_required": True,
        "repairability": {
            "status": repairability,
            "repairs_used": repairs_used,
            "max_repairs": max_repairs,
        },
        "failure_summary": failure_summary(unique_details),
        "blocker_details": unique_details,
        "blockers": blockers,
        "inputs": {},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Candidate Patch Proposal",
        "",
        f"- Status: `{report['status']}`",
        f"- Decision: `{report['decision']}`",
        f"- Root cause: {report['root_cause']}",
        "",
        "## Modifications",
        "",
    ]
    lines.extend(f"- `{item['path']}`: {item['intent']}" for item in report["modifications"])
    if not report["modifications"]:
        lines.append("- None")
    lines += [
        "",
        "## Semantic Change",
        "",
        f"- Before: {report['semantic_change']['before']}",
        f"- After: {report['semantic_change']['after']}",
        "",
        "## Expected Tests",
        "",
    ]
    lines.extend(f"- `{path}`" for path in report["expected_tests"])
    if report["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in report["blockers"]]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a coding-agent candidate decision against a manifest and repository state.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--proposal-input", required=False, default="")
    parser.add_argument("--manifest", required=False, default=".skill-runs/patch-apply/patch-edit-manifest.json")
    parser.add_argument("--loop-state", required=False, default="")
    parser.add_argument("--patch", required=False, default="")
    parser.add_argument("--output-dir", default=".skill-runs/patch-proposal")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "patch-proposal.json"
    output_md = output_dir / "patch-proposal.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    try:
        if not args.proposal_input:
            raise ProposalError("--proposal-input is required")
        draft_path = Path(args.proposal_input).expanduser().resolve()
        manifest_path = Path(args.manifest).expanduser().resolve()
        loop_state_path = Path(args.loop_state).expanduser().resolve() if args.loop_state else None
        patch_path = Path(args.patch).expanduser().resolve() if args.patch else None
        draft = read_object(draft_path)
        manifest = read_object(manifest_path)
        scope = validate_manifest(manifest)
        repo = validate_repo(args.repo_dir)
        repository_binding = {"path": str(repo), **validate_repo_binding(repo, scope)}
        if loop_state_path is None or not loop_state_path.is_file():
            raise ProposalError("--loop-state is required and must reference the current loop-state/v2 artifact")
        loop_state = read_object(loop_state_path)
        manifest_metadata = manifest.get("artifact_metadata") if isinstance(manifest.get("artifact_metadata"), dict) else {}
        attempt_binding, attempt_errors = validate_attempt_binding(
            loop_state,
            sha256_file(manifest_path),
            str(manifest_metadata.get("run_id") or ""),
        )
        decision = str(draft.get("decision") or "propose_patch").strip()
        if decision == "propose_patch" and (patch_path is None or not patch_path.is_file()):
            raise ProposalError("--patch is required for propose_patch")
        if decision == "blocked" and patch_path is not None and patch_path.is_file():
            raise ProposalError("--patch must be omitted for a blocked decision")
        report = build_proposal(
            draft,
            manifest,
            patch_path,
            repository_binding=repository_binding,
            manifest_sha256=sha256_file(manifest_path),
            attempt_binding=attempt_binding,
            attempt_errors=attempt_errors,
        )
        if report["status"] == "ready_for_review" and patch_path is not None:
            dirty = dirty_paths(repo, report["correspondence"]["patch_paths"])
            if dirty:
                report["blocker_details"].append(blocker("repository_target_dirty", "patch target files are already dirty: " + ", ".join(dirty)))
            try:
                git_apply_check(repo, patch_path)
            except PatchExecutorError as exc:
                report["blocker_details"].append(blocker("patch_apply_check_failed", f"git apply check failed: {exc}"))
            if report["blocker_details"]:
                refresh_blocker_decision(report)
        report["inputs"] = {
            "proposal_input": str(draft_path),
            "manifest": str(manifest_path),
            "candidate_patch": str(patch_path) if patch_path is not None else "",
            "loop_state": str(loop_state_path),
        }
        parent_paths = [str(draft_path), str(manifest_path), str(loop_state_path)]
        if patch_path is not None:
            parent_paths.append(str(patch_path))
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_proposal",
            producer_name="patch_proposal.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=parent_paths,
        )
        atomic_write_json(output_json, report)
        atomic_write_text(output_md, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Patch proposal status: {report['status']}")
    print(f"Patch proposal written to: {output_json}")
    return 0 if report["status"] == "ready_for_review" else 2


if __name__ == "__main__":
    raise SystemExit(main())
