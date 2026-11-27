#!/usr/bin/env python3
"""
Generate a constrained patch-loop plan for CirroData/Doris agent workflows.

v1 intentionally does NOT modify source code, call an LLM, create commits, or
submit PRs. It reads the flow artifacts produced by patch planning, evidence
import/collection, spec generation, patch apply planning, and failure analysis,
then emits reviewable instructions for a human or external coding agent.

Typical use:
  python3 scripts/agent_patch_loop.py \
    --patch-plan .skill-runs/patch-plan.json \
    --context-pack .skill-runs/context-pack/context-pack.json \
    --evidence .skill-runs/evidence.yaml \
    --spec-change .skill-runs/spec-change/spec-change.json \
    --patch-edit-manifest .skill-runs/patch-apply/patch-edit-manifest.json \
    --failure-analysis .skill-runs/failure-analysis.json \
    --output-dir .skill-runs/agent-patch-loop \
    --force
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, sha256_file
    from scripts.run_manifest import collect_repo_state
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, sha256_file  # type: ignore
    from run_manifest import collect_repo_state  # type: ignore

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc

VERSION = "2026-10-27-v2.1-reviewed-assertion-handoff"
SCHEMA_VERSION = "cirrodata.loop-state/v2"

PATCH_ALLOWED_STATUSES = {"patch_allowed", "allowed", "ready"}
BLOCKING_REPRO_STATUSES = {"not_reproduced", "skipped", "dry_run", "unknown", "environment_missing"}
PATCH_READY_REPRO_STATUSES = {"reproduced", "imported_from_issue", "imported_from_ci"}


class NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):  # type: ignore[no-untyped-def]
        return True


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def read_text(path: Optional[str]) -> str:
    if not path:
        return ""
    p = Path(path).expanduser()
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")


def read_json(path: Optional[str]) -> Dict[str, Any]:
    text = read_text(path)
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {"_value": data}
    except json.JSONDecodeError:
        return {}


def read_yaml(path: Optional[str]) -> Dict[str, Any]:
    text = read_text(path)
    if not text.strip():
        return {}
    try:
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {"_value": data}
    except yaml.YAMLError:
        return {}


def write_text(path: Path, content: str, force: bool) -> None:
    if path.exists() and not force:
        raise FileExistsError(f"Output already exists: {path}. Use --force to overwrite.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def unique_preserve(items: Iterable[Any]) -> List[Any]:
    seen = set()
    result: List[Any] = []
    for item in items:
        if item is None:
            continue
        key = json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, (dict, list)) else str(item)
        key = key.strip()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def norm(value: Any) -> str:
    return str(value or "").strip()


def lower_token(value: Any) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", norm(value).lower()).strip("_")


def dig(data: Dict[str, Any], *keys: str, default: Any = None) -> Any:
    cur: Any = data
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def coalesce(*values: Any, default: Any = None) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return default


def extract_patch_permission(patch_plan: Dict[str, Any], manifest: Dict[str, Any]) -> Dict[str, Any]:
    pp = patch_plan.get("patch_permission") if isinstance(patch_plan.get("patch_permission"), dict) else {}
    mp = manifest.get("patch_permission") if isinstance(manifest.get("patch_permission"), dict) else {}
    status = coalesce(pp.get("status"), mp.get("status"), manifest.get("permission"), default="unknown")
    reason = coalesce(pp.get("reason"), mp.get("reason"), manifest.get("reason"), default="")
    required_before = unique_preserve(as_list(pp.get("required_before_patch")) + as_list(mp.get("required_before_patch")))
    required_after = unique_preserve(as_list(pp.get("required_after_patch")) + as_list(mp.get("required_after_patch")))
    patch_phase = coalesce(
        pp.get("patch_phase"),
        patch_plan.get("patch_phase"),
        mp.get("patch_phase"),
        manifest.get("patch_phase"),
        default="unknown",
    )
    return {
        "status": norm(status),
        "reason": norm(reason),
        "required_before_patch": required_before,
        "required_after_patch": required_after,
        "patch_phase": norm(patch_phase),
    }


def extract_reproduction(evidence: Dict[str, Any], patch_plan: Dict[str, Any]) -> Dict[str, Any]:
    root = evidence.get("evidence") if isinstance(evidence.get("evidence"), dict) else evidence
    repro = root.get("reproduction") if isinstance(root.get("reproduction"), dict) else {}
    pp_repro = dig(patch_plan, "evidence", "provided", "reproduction", default={})
    if not isinstance(pp_repro, dict):
        pp_repro = {}
    status = coalesce(repro.get("status"), pp_repro.get("status"), default="unknown")
    source = coalesce(repro.get("source"), root.get("source"), pp_repro.get("source"), default="")
    confidence = coalesce(repro.get("confidence"), root.get("confidence"), default="")
    human_review_required = bool(coalesce(repro.get("human_review_required"), root.get("human_review_required"), default=False))
    return {
        "status": norm(status),
        "source": norm(source),
        "confidence": norm(confidence),
        "human_review_required": human_review_required,
    }


def extract_files_from_manifest(manifest: Dict[str, Any], patch_plan: Dict[str, Any], context_pack: Dict[str, Any]) -> Dict[str, List[str]]:
    allowed_prod = []
    allowed_tests = []
    forbidden = []
    review_context = []
    required_tests = []

    for key in ("allowed_files", "editable_files", "files"):
        for item in as_list(manifest.get(key)):
            if isinstance(item, str):
                allowed_prod.append(item)
            elif isinstance(item, dict):
                allowed_prod.append(coalesce(item.get("path"), item.get("file"), default=""))

    for item in as_list(manifest.get("allowed_test_files")):
        if isinstance(item, str):
            allowed_tests.append(item)
        elif isinstance(item, dict):
            allowed_tests.append(coalesce(item.get("path"), item.get("file"), default=""))

    for item in as_list(manifest.get("review_context_files")):
        if isinstance(item, str):
            review_context.append(item)
        elif isinstance(item, dict):
            review_context.append(coalesce(item.get("path"), item.get("file"), default=""))

    for item in as_list(manifest.get("forbidden_files")):
        if isinstance(item, str):
            forbidden.append(item)
        elif isinstance(item, dict):
            forbidden.append(coalesce(item.get("path"), item.get("file"), default=""))

    for key in ("required_tests", "minimum_required_tests", "tests"):
        for item in as_list(manifest.get(key)):
            if isinstance(item, str):
                required_tests.append(item)
            elif isinstance(item, dict):
                required_tests.append(coalesce(item.get("path"), item.get("test"), item.get("name"), default=""))

    # Fall back to patch plan/context pack candidates when apply_patch_plan v1 uses a different shape.
    for item in as_list(dig(patch_plan, "implementation", "candidate_files", default=[])):
        if isinstance(item, str):
            allowed_prod.append(item)
        elif isinstance(item, dict):
            allowed_prod.append(coalesce(item.get("path"), item.get("file"), default=""))
    for item in as_list(dig(patch_plan, "candidate_files", default=[])):
        if isinstance(item, str):
            allowed_prod.append(item)
        elif isinstance(item, dict):
            allowed_prod.append(coalesce(item.get("path"), item.get("file"), default=""))

    for item in as_list(dig(context_pack, "selected_files", default=[])):
        if isinstance(item, str):
            if not allowed_prod:
                allowed_prod.append(item)
        elif isinstance(item, dict):
            path = coalesce(item.get("path"), item.get("file"), default="")
            # context files are fallback only; avoid automatically allowing test docs if manifest exists.
            if path and not allowed_prod:
                allowed_prod.append(path)

    for item in as_list(dig(patch_plan, "tests", "required", default=[])) + as_list(dig(patch_plan, "test_plan", "required_tests", default=[])) + as_list(dig(context_pack, "selected_tests", default=[])):
        if isinstance(item, str):
            required_tests.append(item)
        elif isinstance(item, dict):
            required_tests.append(coalesce(item.get("path"), item.get("test"), item.get("name"), default=""))

    return {
        "allowed_files": [x for x in unique_preserve(allowed_prod + allowed_tests) if norm(x)],
        "allowed_production_files": [x for x in unique_preserve(allowed_prod) if norm(x)],
        "allowed_test_files": [x for x in unique_preserve(allowed_tests) if norm(x)],
        "forbidden_files": [x for x in unique_preserve(forbidden) if norm(x)],
        "review_context_files": [x for x in unique_preserve(review_context) if norm(x)],
        "required_tests": [x for x in unique_preserve(required_tests) if norm(x)],
    }


def extract_repository_binding(manifest: Dict[str, Any]) -> Dict[str, Any]:
    metadata = manifest.get("artifact_metadata") if isinstance(manifest.get("artifact_metadata"), dict) else {}
    run_manifest_path = norm(metadata.get("run_manifest"))
    run_manifest = read_json(run_manifest_path)
    repo = run_manifest.get("repo") if isinstance(run_manifest.get("repo"), dict) else {}
    return {
        "run_id": norm(metadata.get("run_id")),
        "run_manifest": run_manifest_path,
        "path": norm(repo.get("path")),
        "base_ref": norm(repo.get("base_ref")),
        "head_sha": norm(repo.get("head_sha")),
        "state_sha256": norm(metadata.get("repo_state_sha256")),
    }


def check_repository_binding(repository: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(repository)
    result["check_status"] = "not_requested"
    path = norm(repository.get("path"))
    base_ref = norm(repository.get("base_ref"))
    expected = norm(repository.get("state_sha256"))
    if not path or not base_ref or not expected:
        result.update({"check_status": "blocked", "check_error": "repository binding is incomplete"})
        return result
    try:
        current = collect_repo_state(path, base_ref)
    except Exception as exc:
        result.update({"check_status": "blocked", "check_error": str(exc)})
        return result
    result.update({
        "current_head_sha": norm(current.get("head_sha")),
        "current_state_sha256": norm(current.get("state_sha256")),
        "check_status": "matched" if current.get("state_sha256") == expected else "drifted",
    })
    return result


def artifact_hashes(paths: Dict[str, str]) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for name, raw in paths.items():
        path = Path(str(raw or "")).expanduser()
        result[name] = sha256_file(path.resolve()) if path.is_file() else ""
    return result


def build_candidate_attempt(
    repository: Dict[str, Any],
    manifest_path: str,
    source_paths: Dict[str, str],
    *,
    prepared: bool,
) -> Dict[str, Any]:
    manifest = Path(manifest_path).expanduser().resolve()
    manifest_sha = sha256_file(manifest) if manifest.is_file() else ""
    inputs = artifact_hashes(source_paths)
    run_id = norm(repository.get("run_id"))
    identity_payload = json.dumps(
        {
            "run_id": run_id,
            "attempt_number": 1,
            "manifest_sha256": manifest_sha,
            "input_artifact_hashes": inputs,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return {
        "attempt_id": hashlib.sha256(identity_payload.encode("utf-8")).hexdigest(),
        "attempt_number": 1,
        "status": "prepared" if prepared else "terminal_blocked",
        "manifest_sha256": manifest_sha,
        "input_artifact_hashes": inputs,
        "previous_attempt_sha256": "",
        "repairs_used": 0,
        "max_repairs": 1,
        "manifest_immutable": True,
        "allowed_transitions": (
            ["generated", "terminal_blocked"]
            if prepared
            else []
        ),
    }


def extract_spec_summary(spec_change: Dict[str, Any], spec_proposal_text: str) -> Dict[str, Any]:
    summary = coalesce(
        spec_change.get("summary"),
        spec_change.get("title"),
        dig(spec_change, "proposal", "summary"),
        dig(spec_change, "change", "summary"),
        default="",
    )
    non_goals = []
    for key in ("non_goals", "non-goals"):
        non_goals.extend(as_list(spec_change.get(key)))
    non_goals.extend(as_list(dig(spec_change, "proposal", "non_goals", default=[])))
    requirements = []
    requirements.extend(as_list(spec_change.get("requirements")))
    requirements.extend(as_list(dig(spec_change, "requirements", "items", default=[])))
    validation = []
    validation.extend(as_list(spec_change.get("validation")))
    validation.extend(as_list(dig(spec_change, "validation", "required_tests", default=[])))

    if not summary and spec_proposal_text:
        first_heading = re.search(r"^#\s+(.+?)\s*$", spec_proposal_text, re.M)
        summary = first_heading.group(1).strip() if first_heading else spec_proposal_text.strip().splitlines()[0][:200]

    return {
        "summary": norm(summary),
        "non_goals": [stringify_item(x) for x in unique_preserve(non_goals) if stringify_item(x)],
        "requirements": [stringify_item(x) for x in unique_preserve(requirements) if stringify_item(x)][:20],
        "validation": [stringify_item(x) for x in unique_preserve(validation) if stringify_item(x)][:20],
    }


def stringify_item(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        for key in ("summary", "requirement", "text", "name", "path", "test"):
            if value.get(key):
                return str(value[key]).strip()
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).strip()


def extract_failure(failure_analysis: Dict[str, Any]) -> Dict[str, Any]:
    if not failure_analysis:
        return {"overall_status": "not_available", "dominant_category": None, "recommended_next_action": "No failure analysis was found. Run make failure-log-analyzer after validation failures.", "findings": []}
    return {
        "overall_status": coalesce(failure_analysis.get("overall_status"), failure_analysis.get("status"), default="unknown"),
        "dominant_category": coalesce(failure_analysis.get("dominant_category"), default=None),
        "recommended_next_action": coalesce(failure_analysis.get("recommended_next_action"), default="Review failure-analysis.json before the next patch iteration."),
        "findings": as_list(failure_analysis.get("findings"))[:20],
    }


def failure_finding_tokens(failure: Dict[str, Any]) -> str:
    parts: List[str] = []
    for key in ("overall_status", "dominant_category", "recommended_next_action"):
        value = failure.get(key)
        if value:
            parts.append(str(value))
    for item in as_list(failure.get("findings")):
        if isinstance(item, dict):
            for key in ("category", "signal", "severity", "summary", "recommended_next_action"):
                value = item.get(key)
                if value:
                    parts.append(str(value))
            for ev in as_list(item.get("evidence")):
                if ev:
                    parts.append(str(ev))
        elif item:
            parts.append(str(item))
    return lower_token(" ".join(parts))


def is_validation_incomplete(failure: Dict[str, Any]) -> bool:
    status = lower_token(failure.get("overall_status"))
    dominant = lower_token(failure.get("dominant_category"))
    tokens = failure_finding_tokens(failure)
    if status not in {"warning", "incomplete", "validation_incomplete"}:
        return False
    if "validation_incomplete" in dominant or ("validation" in dominant and "incomplete" in dominant):
        return True
    if "no_regression_candidates" in tokens or ("no_regression" in tokens and "candidate" in tokens):
        return True
    if "no_candidates" in tokens and "regression" in tokens:
        return True
    return False


def missing_changed_files_in_post_patch(patch_permission: Dict[str, Any]) -> bool:
    """True when post-patch validation is requested before any real diff exists."""
    phase = lower_token(patch_permission.get("patch_phase"))
    required = [lower_token(x) for x in as_list(patch_permission.get("required_before_patch"))]
    reason = lower_token(patch_permission.get("reason"))
    if phase != "post_patch":
        return False
    return "changed_files" in required or "changed_files" in reason or "changed_file" in reason


def has_file_conflict(allowed: Sequence[str], forbidden: Sequence[str]) -> List[str]:
    allowed_set = {norm(x) for x in allowed}
    forbidden_set = {norm(x) for x in forbidden}
    return sorted(x for x in allowed_set & forbidden_set if x)


def decide_state(
    patch_permission: Dict[str, Any],
    reproduction: Dict[str, Any],
    files: Dict[str, List[str]],
    failure: Dict[str, Any],
) -> Dict[str, Any]:
    pp_status = lower_token(patch_permission.get("status"))
    repro_status = lower_token(reproduction.get("status"))
    allowed_files = files.get("allowed_files", [])
    forbidden_files = files.get("forbidden_files", [])
    conflicts = has_file_conflict(allowed_files, forbidden_files)
    dominant = failure.get("dominant_category")
    failure_status = lower_token(failure.get("overall_status"))

    reasons: List[str] = []
    status = "ready_for_human_or_agent_patch"

    if pp_status not in PATCH_ALLOWED_STATUSES:
        if missing_changed_files_in_post_patch(patch_permission):
            status = "validation_incomplete_no_changed_files"
            reasons.append("post-patch validation was requested but no changed_files were detected")
        else:
            status = "blocked_no_patch_permission"
            reasons.append(f"patch_permission.status is {patch_permission.get('status') or 'unknown'}")
    elif repro_status in BLOCKING_REPRO_STATUSES:
        status = "blocked_missing_evidence"
        reasons.append(f"reproduction.status is {reproduction.get('status') or 'unknown'}")
    elif repro_status and repro_status not in PATCH_READY_REPRO_STATUSES:
        status = "blocked_missing_evidence"
        reasons.append(f"reproduction.status is not patch-ready: {reproduction.get('status')}")
    elif not allowed_files:
        status = "blocked_no_allowed_files"
        reasons.append("patch-edit-manifest does not contain allowed_files")
    elif conflicts:
        status = "blocked_file_scope_conflict"
        reasons.append("allowed_files overlaps forbidden_files: " + ", ".join(conflicts[:10]))
    elif is_validation_incomplete(failure):
        status = "validation_incomplete_no_regression_candidates"
        reasons.append(f"existing failure analysis is warning/incomplete: dominant_category={dominant}")
    elif failure_status in {"blocked", "failed", "failure", "error"} and dominant:
        status = "validation_failed_needs_analysis"
        reasons.append(f"existing failure analysis dominant_category={dominant}")
    elif failure_status == "warning" and dominant:
        status = "validation_warning_needs_review"
        reasons.append(f"existing failure analysis warning: dominant_category={dominant}")
    else:
        status = "ready_for_human_or_agent_patch"
        reasons.append("patch permission, evidence, and file scope gates passed")

    next_action = next_action_for_state(status, dominant, patch_permission, reproduction)
    return {"status": status, "reasons": reasons, "next_action": next_action, "conflicts": conflicts}


def next_action_for_state(status: str, dominant: Optional[str], patch_permission: Dict[str, Any], reproduction: Dict[str, Any]) -> str:
    if status == "validation_incomplete_no_changed_files":
        return "Post-patch validation was requested, but no changed files were detected. Run this after a real patch diff exists, or regenerate a pre-patch plan for patch planning."
    if status == "blocked_no_patch_permission":
        required = patch_permission.get("required_before_patch") or []
        if required:
            return "Do not patch. Satisfy patch gate requirements first: " + ", ".join(str(x) for x in required)
        return "Do not patch. Re-run patch planning after evidence is collected or imported."
    if status == "blocked_missing_evidence":
        return "Do not patch. Import issue/CI evidence or reproduce locally before allowing source edits."
    if status == "blocked_no_allowed_files":
        return "Do not patch. Run apply_patch_plan.py or manually review patch-plan/context-pack to produce allowed_files."
    if status == "blocked_file_scope_conflict":
        return "Do not patch. Resolve allowed_files/forbidden_files conflict in patch-edit-manifest."
    if status == "validation_failed_needs_analysis":
        return action_for_failure_category(dominant)
    if status == "validation_incomplete_no_regression_candidates":
        return "Selected tests passed, but post-patch regression evidence has no candidates. Add or run targeted regression evidence before marking the patch fully validated."
    if status == "validation_warning_needs_review":
        return "Review warning-level failure analysis before continuing the patch loop or promoting the case card."
    return "Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full."


def action_for_failure_category(category: Optional[str]) -> str:
    c = lower_token(category)
    if c == "compile_failure" or c == "compile_failure" or "compile" in c:
        return "Fix compilation first within allowed_files, then rerun selected tests and regression evidence."
    if "selector" in c:
        return "Fix test selector or regression candidate selection before changing production code further."
    if "environment" in c:
        return "Stop patch loop and resolve environment or external dependency issue before retrying."
    if "planner" in c:
        return "Inspect planner stack trace and expand FE planner/Nereids context before the next patch."
    if "runtime" in c or "crash" in c:
        return "Collect BE/runtime stack trace and switch to crash investigation before patching further."
    if "regression" in c or "selected_tests" in c or "selected" in c:
        return "Review failing test output, update patch or tests within manifest scope, then rerun post-patch check."
    return "Review failure-analysis.json and decide whether to continue, block, or expand context."


def build_loop_state(args: argparse.Namespace) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    patch_plan = read_json(args.patch_plan)
    context_pack = read_json(args.context_pack)
    evidence = read_yaml(args.evidence)
    spec_change = read_json(args.spec_change)
    spec_proposal = read_text(args.spec_proposal)
    manifest = read_json(args.patch_edit_manifest)
    if manifest.get('semantic_review') or manifest.get('reviewed_assertions') or manifest.get('reviewed_exceptions'):
        try:
            from scripts.patch_executor import validate_manifest
        except ImportError:
            from patch_executor import validate_manifest
        validate_manifest(manifest)
    failure_analysis = read_json(args.failure_analysis)

    patch_permission = extract_patch_permission(patch_plan, manifest)
    reproduction = extract_reproduction(evidence, patch_plan)
    files = extract_files_from_manifest(manifest, patch_plan, context_pack)
    repository = extract_repository_binding(manifest)
    spec = extract_spec_summary(spec_change, spec_proposal)
    failure = extract_failure(failure_analysis)
    decision = decide_state(patch_permission, reproduction, files, failure)
    if getattr(args, "require_repo_binding", False):
        repository = check_repository_binding(repository)
        if repository.get("check_status") != "matched":
            decision = {
                "status": "blocked_repository_state_drift",
                "reasons": [f"candidate repository binding check failed: {repository.get('check_status')}"],
                "next_action": "Do not generate a candidate. Restore the recorded repository state or start a new run from the intended base.",
                "conflicts": decision.get("conflicts", []),
            }

    source_artifacts = {
        "patch_plan": args.patch_plan,
        "context_pack": args.context_pack,
        "evidence": args.evidence,
        "spec_change": args.spec_change,
        "spec_proposal": args.spec_proposal,
        "patch_edit_manifest": args.patch_edit_manifest,
        "failure_analysis": args.failure_analysis,
    }
    attempt = build_candidate_attempt(
        repository,
        args.patch_edit_manifest,
        source_artifacts,
        prepared=decision["status"] == "ready_for_human_or_agent_patch",
    )

    loop_state: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "cirrodata_agent_patch_loop_state",
        "generator": {"name": "agent_patch_loop.py", "version": VERSION, "generated_at": now_iso()},
        "status": decision["status"],
        "reasons": decision["reasons"],
        "next_action": decision["next_action"],
        "human_review_required": True,
        "patch_permission": patch_permission,
        "reproduction": reproduction,
        "spec_change": spec,
        "scope": {
            "allowed_files": files["allowed_files"],
            "allowed_production_files": files["allowed_production_files"],
            "allowed_test_files": files["allowed_test_files"],
            "forbidden_files": files["forbidden_files"],
            "review_context_files": files["review_context_files"],
            "file_scope_conflicts": decision.get("conflicts", []),
        },
        "validation": {
            "reviewed_assertions": manifest.get('reviewed_assertions', []),
            "reviewed_exceptions": manifest.get('reviewed_exceptions', []),
            "required_tests": files["required_tests"],
            "post_patch_command": args.post_patch_command,
            "case_card_command": args.case_card_command,
        },
        "failure_analysis": failure,
        "source_artifacts": source_artifacts,
        "loop_policy": {
            "does_modify_source": False,
            "does_call_llm": False,
            "does_create_commit": False,
            "allowed_to_expand_file_scope": False,
            "max_iterations": args.max_iterations,
        },
        "candidate_generation": {
            "attempt": attempt,
            "repository": repository,
            "editable_files": files["allowed_files"],
            "read_only_files": files["review_context_files"],
            "outputs": {
                "candidate_patch": str(Path(args.candidate_dir).expanduser() / "candidate.patch"),
                "proposal_input": str(Path(args.candidate_dir).expanduser() / "patch-proposal-input.json"),
            },
            "policy": {
                "target_worktree_mutation_allowed": False,
                "historical_issue_fix_allowed": False,
                "prior_run_candidate_allowed": False,
                "scope_expansion_allowed": False,
                "max_repairs": 1,
            },
            "finalize_command": args.candidate_finalize_command,
        },
    }
    loaded = {
        "patch_plan_loaded": bool(patch_plan),
        "context_pack_loaded": bool(context_pack),
        "evidence_loaded": bool(evidence),
        "spec_change_loaded": bool(spec_change),
        "patch_edit_manifest_loaded": bool(manifest),
        "failure_analysis_loaded": bool(failure_analysis),
    }
    return loop_state, loaded


def render_instructions(loop_state: Dict[str, Any]) -> str:
    status = loop_state.get("status")
    spec = loop_state.get("spec_change", {})
    scope = loop_state.get("scope", {})
    validation = loop_state.get("validation", {})
    failure = loop_state.get("failure_analysis", {})
    generation = loop_state.get("candidate_generation", {})
    attempt = generation.get("attempt", {}) if isinstance(generation, dict) else {}

    lines = [
        "# CirroData Agent Patch Loop Instructions",
        "",
        f"Status: **{status}**",
        "",
        "## Decision",
        "",
    ]
    for reason in loop_state.get("reasons", []):
        lines.append(f"- {reason}")
    lines += ["", f"Next action: **{loop_state.get('next_action')}**", ""]

    lines += [
        "## Candidate attempt",
        "",
        f"- Attempt ID: `{attempt.get('attempt_id', '')}`",
        f"- Attempt number: `{attempt.get('attempt_number', '')}`",
        f"- Attempt status: `{attempt.get('status', '')}`",
        f"- Immutable manifest SHA-256: `{attempt.get('manifest_sha256', '')}`",
        f"- Repair budget: `{attempt.get('repairs_used', 0)}/{attempt.get('max_repairs', 1)}`",
        "",
    ]

    lines += [
        "## Safety policy",
        "",
        "- This plan does not modify source code by itself.",
        "- Source edits require human review or an external coding agent controlled by this manifest.",
        "- Do not edit files outside `allowed_files`.",
        "- Do not edit any file listed in `forbidden_files`.",
        "- Do not broaden scope without regenerating patch plan, context pack, and patch-edit manifest.",
        "- After any patch, run the post-patch validation command before case-card promotion.",
        "",
    ]

    lines += ["## Change intent", ""]
    summary = spec.get("summary") or "Not captured"
    lines.append(f"- Summary: {summary}")
    if spec.get("requirements"):
        lines.append("- Requirements:")
        for item in spec.get("requirements", [])[:20]:
            lines.append(f"  - {item}")
    if spec.get("non_goals"):
        lines.append("- Non-goals:")
        for item in spec.get("non_goals", [])[:20]:
            lines.append(f"  - {item}")
    lines.append("")

    lines += ["## Allowed files", ""]
    allowed = scope.get("allowed_files", [])
    lines.extend([f"- `{path}`" for path in allowed] or ["- None. Do not patch until allowed files are provided."])
    lines += ["", "## Forbidden files", ""]
    forbidden = scope.get("forbidden_files", [])
    lines.extend([f"- `{path}`" for path in forbidden] or ["- None recorded"])
    lines.append("")

    lines += ["## Required validation", ""]
    if validation.get('reviewed_assertions'):
        lines += ['Approved SQL/golden authoring plan (not runtime proof):',
                  '```json', json.dumps(validation['reviewed_assertions'], ensure_ascii=False, indent=2), '```', '']
    tests = validation.get("required_tests", [])
    lines.extend([f"- `{test}`" for test in tests] or ["- No required tests recorded. Use patch plan/context pack to decide tests before review."])
    lines += ["", "Commands:", "", f"```bash\n{validation.get('post_patch_command')}\n{validation.get('case_card_command')}\n```", ""]

    lines += ["## Current failure analysis", ""]
    lines.append(f"- Overall status: `{failure.get('overall_status')}`")
    lines.append(f"- Dominant category: `{failure.get('dominant_category')}`")
    lines.append(f"- Recommended next action: {failure.get('recommended_next_action')}")
    findings = failure.get("findings") or []
    if findings:
        lines.append("- Findings:")
        for finding in findings[:10]:
            if isinstance(finding, dict):
                lines.append(f"  - `{finding.get('category', 'unknown')}` {finding.get('source_file', '')}: {finding.get('summary') or finding.get('message') or ''}")
            else:
                lines.append(f"  - {finding}")
    lines.append("")

    lines += ["## Patch execution checklist", ""]
    checklist = [
        "Confirm `status` is `ready_for_human_or_agent_patch` before editing source.",
        "If status is `validation_incomplete_no_changed_files`, run post-patch validation only after a real patch diff exists, or regenerate a pre-patch plan for patch planning.",
        "If status is `validation_incomplete_no_regression_candidates`, do not mark the patch fully validated yet.",
        "Open only the allowed files and context-pack files needed for understanding.",
        "Make the smallest semantic change that satisfies the spec and evidence.",
        "Add or update regression tests only when they are inside allowed scope or explicitly required.",
        "Run post-patch validation.",
        "If validation fails or is incomplete, run failure-log-analyzer and regenerate this patch-loop plan.",
        "Generate full case card after validation or after a blocked/incomplete decision.",
    ]
    lines.extend([f"- [ ] {item}" for item in checklist])
    lines.append("")
    return "\n".join(lines)


def render_next_actions(loop_state: Dict[str, Any]) -> str:
    lines = [
        "# CirroData Agent Patch Loop Next Actions",
        "",
        f"Status: `{loop_state.get('status')}`",
        "",
        f"Primary next action: {loop_state.get('next_action')}",
        "",
    ]
    status = loop_state.get("status")
    if status == "ready_for_human_or_agent_patch":
        lines += [
            "## Recommended sequence",
            "",
            "1. Review `patch-instructions.md`.",
            "2. Apply a small patch only within `allowed_files`.",
            "3. Run `make cirrodata-post-patch-check`.",
            "4. Run `make failure-log-analyzer` if validation fails.",
            "5. Run `make cirrodata-case-card-full` to archive the outcome.",
            "",
        ]
    elif status == "validation_incomplete_no_changed_files":
        lines += [
            "## Validation incomplete handling",
            "",
            "1. This is a post-patch validation state, not a pre-patch planning state.",
            "2. Confirm `git diff --name-only <base>...HEAD` contains the intended source changes.",
            "3. If no patch has been applied yet, regenerate the pre-patch plan and patch-loop state instead of treating this as a failed patch.",
            "4. If a patch exists but changed files are not detected, verify `BASE_REF`, branch, and checkout state.",
            "",
        ]
    elif str(status).startswith("blocked"):
        lines += [
            "## Blocked handling",
            "",
            "1. Do not edit source code yet.",
            "2. Fix the missing gate listed in `loop-state.json`.",
            "3. Regenerate patch plan, context pack, patch-edit manifest, and this patch-loop plan.",
            "",
        ]
    elif status == "validation_incomplete_no_regression_candidates":
        lines += [
            "## Validation incomplete handling",
            "",
            "1. Do not mark this patch fully validated yet.",
            "2. Add a targeted regression `.groovy` candidate or run an existing suite manually and import the evidence.",
            "3. Re-run `make cirrodata-post-patch-check` and regenerate this patch-loop plan.",
            "4. Archive the incomplete state with `make cirrodata-case-card-full` if regression validation cannot be completed locally.",
            "",
        ]
    else:
        lines += [
            "## Failure or warning handling",
            "",
            "1. Inspect `.skill-runs/failure-analysis.json`.",
            "2. Follow the dominant-category recommendation.",
            "3. Do not broaden file scope without regenerating manifest artifacts.",
            "",
        ]
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a constrained CirroData agent patch-loop plan.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--patch-plan", default=".skill-runs/patch-plan.json", help="Patch plan JSON.")
    parser.add_argument("--context-pack", default=".skill-runs/context-pack/context-pack.json", help="Context pack JSON.")
    parser.add_argument("--evidence", default=".skill-runs/evidence.yaml", help="Evidence YAML.")
    parser.add_argument("--spec-change", default=".skill-runs/spec-change/spec-change.json", help="Spec change JSON.")
    parser.add_argument("--spec-proposal", default=".skill-runs/spec-change/proposal.md", help="Spec proposal Markdown fallback.")
    parser.add_argument("--patch-edit-manifest", default=".skill-runs/patch-apply/patch-edit-manifest.json", help="Patch edit manifest JSON.")
    parser.add_argument("--failure-analysis", default=".skill-runs/failure-analysis.json", help="Failure analysis JSON.")
    parser.add_argument("--output-dir", default=".skill-runs/agent-patch-loop", help="Output directory.")
    parser.add_argument("--post-patch-command", default="make cirrodata-post-patch-check", help="Post-patch validation command recorded in instructions.")
    parser.add_argument("--case-card-command", default="make cirrodata-case-card-full", help="Case-card archive command recorded in instructions.")
    parser.add_argument("--max-iterations", type=int, default=3, help="Policy value recorded in loop-state. v1 does not run iterations.")
    parser.add_argument("--candidate-dir", default=".skill-runs/candidate", help="Current-run directory for candidate outputs.")
    parser.add_argument("--candidate-finalize-command", default="make candidate-patch-finalize", help="Deterministic candidate validation command.")
    parser.add_argument("--require-repo-binding", action="store_true", help="Block candidate handoff unless the current repository state matches the manifest binding.")
    parser.add_argument("--force", action="store_true", help="Overwrite output files.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero when patch loop is blocked or validation has failed.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    loop_state, loaded = build_loop_state(args)
    loop_state["artifact_loaded"] = loaded
    out_dir = Path(args.output_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    loop_state_path = out_dir / "loop-state.json"
    loop_state = attach_artifact_metadata(
        loop_state,
        schema_version=SCHEMA_VERSION,
        artifact_type="loop_state",
        producer_name="agent_patch_loop.py",
        producer_version=VERSION,
        output_path=loop_state_path,
        parent_paths=[
            args.patch_plan,
            args.context_pack,
            args.evidence,
            args.spec_change,
            args.spec_proposal,
            args.patch_edit_manifest,
            args.failure_analysis,
        ],
    )

    if loop_state_path.exists() and not args.force:
        raise FileExistsError(f"Output already exists: {loop_state_path}. Use --force to overwrite.")
    atomic_write_json(loop_state_path, loop_state)
    write_text(out_dir / "patch-instructions.md", render_instructions(loop_state), args.force)
    write_text(out_dir / "next-actions.md", render_next_actions(loop_state), args.force)

    print(f"Agent patch loop version: {VERSION}")
    print(f"Status: {loop_state.get('status')}")
    print(f"Next action: {loop_state.get('next_action')}")
    print(f"Output directory: {out_dir.resolve()}")

    if args.strict and loop_state.get("status") != "ready_for_human_or_agent_patch":
        return 1
    if args.strict and loop_state.get("failure_analysis", {}).get("overall_status") in {"blocked", "failed", "failure"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
