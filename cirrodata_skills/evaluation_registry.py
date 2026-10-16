"""Append-only local evaluation receipts; never authorize source edits or held-out claims."""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from .qualification import QualificationError, document, safe_file, validate_document
from .repair_cycle_bootstrap import now_iso, run_git, verify_contract


CASE_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}\Z")
CLAIM = "Local audit receipts only; eligibility is not held-out acceptance or execution authorization."


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def case_directory(root: Path, workspace: Path, case_id: str) -> Path:
    if not CASE_PATTERN.fullmatch(case_id):
        raise QualificationError("invalid evaluation case_id")
    workspace = workspace.expanduser().absolute()
    destination = workspace / "evaluation" / "cases" / case_id
    if destination.resolve().is_relative_to(root.resolve()):
        raise QualificationError("evaluation store must be caller-owned, outside the control plane")
    if any(parent.is_symlink() for parent in (destination, *destination.parents)
           if parent != workspace.parent and parent.is_relative_to(workspace)):
        raise QualificationError("evaluation paths must not be symlinks")
    return destination


def receipt(path: Path, payload: dict) -> dict:
    record = {"schema_version": "cirrodata.evaluation-receipt/v1", "recorded_at": now_iso(),
              "payload": payload, "payload_sha256": digest(canonical(payload)), "claim": CLAIM}
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise QualificationError(f"frozen record already exists: {path.name}; do not overwrite first evidence") from exc
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(canonical(record))
    return record


def read_receipt(path: Path) -> dict:
    if path.is_symlink():
        raise QualificationError("evaluation receipt cannot be a symlink")
    record = document(path)
    if (record.get("schema_version") != "cirrodata.evaluation-receipt/v1"
            or not isinstance(record.get("payload"), dict)
            or record.get("payload_sha256") != digest(canonical(record["payload"]))):
        raise QualificationError(f"evaluation receipt integrity mismatch: {path.name}")
    try:
        if datetime.fromisoformat(record["recorded_at"].replace("Z", "+00:00")).tzinfo is None:
            raise ValueError("missing timezone")
    except (KeyError, TypeError, ValueError) as exc:
        raise QualificationError("invalid receipt timestamp") from exc
    return record


def freeze_input(root: Path, workspace: Path, admission: Path, input_path: Path, baseline: Path) -> dict:
    metadata = validate_document(root, admission, "evaluation-admission.schema.json")
    comparison = validate_document(root, baseline, "evaluation-baseline.schema.json")
    destination = case_directory(root, workspace, metadata["case_id"])
    raw = input_path.read_bytes()
    value = document(input_path)
    if not isinstance(value, dict) or value.get("schema_version") != "cirrodata.localization-input/v1":
        raise QualificationError("expected a localization-input/v1, not evaluator labels or a patch")
    permitted = {"schema_version", "case_id", "issue_ref", "task_type", "description", "reproduction", "source_policy"}
    if set(value) - permitted or value.get("case_id") != metadata["case_id"]:
        raise QualificationError("input case mismatch or evaluator-only fields present")
    policy = value.get("source_policy", {})
    if not isinstance(policy, dict) or policy.get("historical_patch_available") is not False or policy.get("labels_available") is not False:
        raise QualificationError("input must explicitly exclude historical patches and evaluator labels")
    if not isinstance(value.get("description"), str) or not value["description"].strip() or not isinstance(value.get("reproduction"), dict) or not value["reproduction"]:
        raise QualificationError("input description and reproduction are required")
    payload = {"kind": "input", "admission": metadata, "baseline": comparison,
               "input_text": raw.decode("utf-8"), "input_sha256": digest(raw)}
    return receipt(destination / "input.json", payload)


def require_producer(producer_repo: Path, baseline: dict) -> None:
    if run_git(producer_repo, "rev-parse", "HEAD") != baseline["control_commit"] or run_git(producer_repo, "status", "--porcelain"):
        raise QualificationError("producer checkout must be clean at the frozen commit")
    for name, key in (("localization-rules.yaml", "localization_rules_sha256"),
                      ("branch-overlays.yaml", "branch_overlays_sha256")):
        if digest(safe_file(producer_repo, f"knowledge-map/{name}").read_bytes()) != baseline[key]:
            raise QualificationError("producer rules or branch overlays differ from frozen baseline")


def freeze_prediction(root: Path, workspace: Path, case_id: str, prediction_path: Path,
                      source_workspace: Path, producer_repo: Path) -> dict:
    destination = case_directory(root, workspace, case_id)
    frozen = read_receipt(destination / "input.json")
    payload = frozen["payload"]
    metadata, baseline = payload["admission"], payload["baseline"]
    require_producer(producer_repo, baseline)
    prediction = document(prediction_path)
    generation = prediction.get("generation", {})
    policy = prediction.get("source_policy", {})
    manifest = prediction.get("manifest", {})
    if (prediction.get("schema_version") != "cirrodata.localization-prediction/v1"
            or prediction.get("case_id") != case_id
            or generation.get("control_plane_commit") != baseline["control_commit"]
            or generation.get("control_plane_worktree_clean") is not True
            or generation.get("localization_rules_sha256") != baseline["localization_rules_sha256"]
            or generation.get("repository", {}).get("base_ref") != metadata["repository_commit"]):
        raise QualificationError("prediction is not bound to the frozen clean control/source baseline")
    if (policy.get("labels_read_before_prediction") is not False
            or policy.get("historical_patch_used") is not False
            or manifest.get("worktree_unchanged_before_executor") is not True):
        raise QualificationError("prediction must attest label/patch isolation and pre-Executor immutability")
    if manifest.get("decision") not in {"resolved", "ambiguous", "insufficient", "legacy_resolved"}:
        raise QualificationError("unknown localization decision")
    if not isinstance(manifest.get("allowed_files"), list) or not isinstance(manifest.get("required_tests"), list):
        raise QualificationError("prediction must preserve production and test selection")
    source_input = safe_file(source_workspace, f"inputs/{case_id}/input.yaml")
    if digest(source_input.read_bytes()) != payload["input_sha256"]:
        raise QualificationError("prediction source input differs from frozen input")
    artifacts = prediction.get("source_artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise QualificationError("prediction requires hash-bound source artifacts")
    sources = {}
    frozen_at = datetime.fromisoformat(frozen["recorded_at"].replace("Z", "+00:00"))
    for item in artifacts:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise QualificationError("invalid source artifact reference")
        path = safe_file(source_workspace, item["path"])
        raw = path.read_bytes()
        if digest(raw) != item.get("sha256"):
            raise QualificationError("prediction source artifact hash mismatch")
        data = document(path)
        binding = data.get("artifact_metadata", {})
        try:
            generated_at = datetime.fromisoformat(binding["generated_at"].replace("Z", "+00:00"))
            timely = generated_at >= frozen_at
        except (KeyError, TypeError, ValueError):
            timely = False
        if binding.get("run_id") != case_id or binding.get("lineage_status") != "bound" or not timely:
            raise QualificationError("artifact is unbound, from another run, or predates input freeze")
        if data.get("schema_version") in sources:
            raise QualificationError("duplicate source artifact type")
        sources[data.get("schema_version")] = data
    context = sources.get("cirrodata.context-pack/v1")
    plan = sources.get("cirrodata.patch-plan/v1")
    edit = sources.get("cirrodata.patch-edit-manifest/v2") or sources.get("cirrodata.patch-edit-manifest/v1")
    if context is None or plan is None or edit is None:
        raise QualificationError("prediction requires plan, context and Manifest artifacts")
    if plan.get("task", {}).get("target_branch") != metadata["branch"]:
        raise QualificationError("prediction branch differs from admission")
    if edit.get("allowed_files") != manifest["allowed_files"] or edit.get("required_tests") != manifest["required_tests"]:
        raise QualificationError("prediction scope differs from source Manifest")
    if edit.get("localization", {}).get("decision") != manifest["decision"]:
        raise QualificationError("prediction decision differs from source Manifest")
    budget = baseline["budget"]
    measured = context.get("context_budget", {})
    if (type(measured.get("used_total_bytes")) is not int
            or measured["used_total_bytes"] < 0
            or measured["used_total_bytes"] > budget["max_context_bytes"]
            or len(context.get("context_files", [])) > budget["max_context_files"]):
        raise QualificationError("Context Pack exceeds the frozen budget or lacks measured bytes")
    return receipt(destination / "prediction.json", {
        "kind": "first_prediction", "input_receipt_sha256": digest((destination / "input.json").read_bytes()),
        "prediction": prediction, "prediction_sha256": digest(prediction_path.read_bytes()),
        "source_artifacts": artifacts, "candidate_execution_evaluated": False,
    })


def freeze_blocker(root: Path, workspace: Path, case_id: str, source_workspace: Path,
                   producer_repo: Path) -> dict:
    destination = case_directory(root, workspace, case_id)
    frozen = read_receipt(destination / "input.json")
    payload = frozen["payload"]
    require_producer(producer_repo, payload["baseline"])
    source_input = safe_file(source_workspace, f"inputs/{case_id}/input.yaml")
    if digest(source_input.read_bytes()) != payload["input_sha256"]:
        raise QualificationError("blocked attempt source input differs from frozen input")
    path = safe_file(source_workspace, f"runs/{case_id}/patch-planning-failure.json")
    failure = document(path)
    binding = failure.get("artifact_metadata", {})
    try:
        generated = datetime.fromisoformat(binding["generated_at"].replace("Z", "+00:00"))
        timely = generated >= datetime.fromisoformat(frozen["recorded_at"].replace("Z", "+00:00"))
    except (KeyError, TypeError, ValueError):
        timely = False
    if (failure.get("schema_version") != "cirrodata.planning-failure/v1"
            or failure.get("status") != "blocked" or not failure.get("code")
            or binding.get("run_id") != case_id or binding.get("lineage_status") != "bound"
            or not timely or failure.get("base_ref") != payload["admission"]["repository_commit"]):
        raise QualificationError("planning blocker is not bound to the frozen run and baseline")
    verify_contract(workspace_value=str(source_workspace), run_id=case_id,
                    repo_value=failure["repository"], base_ref=failure["base_ref"])
    return receipt(destination / "prediction.json", {
        "kind": "first_prediction_blocked", "input_receipt_sha256": digest((destination / "input.json").read_bytes()),
        "failure": failure, "source_artifact": {"path": str(path.relative_to(source_workspace)), "sha256": digest(path.read_bytes())},
        "control_plane_commit": payload["baseline"]["control_commit"],
        "candidate_execution_evaluated": False,
    })


def mark_development(root: Path, workspace: Path, case_id: str, reason: str) -> dict:
    destination = case_directory(root, workspace, case_id)
    read_receipt(destination / "input.json")
    if not reason.strip():
        raise QualificationError("development exposure requires a reason")
    return receipt(destination / "development.json", {"kind": "development_exposure", "reason": reason,
                   "input_receipt_sha256": digest((destination / "input.json").read_bytes())})


def summarize(root: Path, workspace: Path) -> dict:
    parent = case_directory(root, workspace, "summary").parent
    entries = []
    for directory in sorted(parent.iterdir()) if parent.exists() else []:
        destination = case_directory(root, workspace, directory.name)
        frozen = read_receipt(destination / "input.json")
        payload = frozen["payload"]
        metadata = payload["admission"]
        input_hash = digest((destination / "input.json").read_bytes())
        prediction = None
        failure = None
        development = metadata["exposure"] == "used_for_development"
        for name in ("prediction.json", "development.json"):
            path = destination / name
            if path.exists() or path.is_symlink():
                entry = read_receipt(path)["payload"]
                if entry.get("input_receipt_sha256") != input_hash:
                    raise QualificationError("evaluation receipt parent hash mismatch")
                if name == "prediction.json":
                    if entry.get("kind") == "first_prediction_blocked":
                        failure = entry["failure"]
                    else:
                        prediction = entry["prediction"]
                else:
                    development = True
        entries.append({"case_id": metadata["case_id"], "family_id": metadata["family_id"],
                        "domain": metadata["domain"], "branch": metadata["branch"],
                        "metadata": metadata, "development": development, "prediction": prediction, "failure": failure})
    contaminated = {entry["family_id"] for entry in entries if entry["development"]}
    exposed = {entry["family_id"] for entry in entries
               if entry["metadata"]["exposure"] == "public_solution"
               or entry["metadata"]["source_kind"] == "historical"}
    rows = []
    for entry in entries:
        metadata, prediction = entry.pop("metadata"), entry.pop("prediction")
        failure = entry.pop("failure")
        if entry["family_id"] in contaminated:
            role = "development"
        elif metadata["source_kind"] == "controlled":
            role = "controlled"
        elif metadata["exposure"] == "unknown" or not metadata["reproduction_ready"]:
            role = "admission_pending"
        elif entry["family_id"] in exposed:
            role = "historical_qualification"
        else:
            role = "independent_candidate"
        rows.append({**entry, "role": role, "prediction_recorded": prediction is not None,
                     "first_attempt_recorded": prediction is not None or failure is not None,
                     "decision": prediction["manifest"]["decision"] if prediction else "planning_blocked" if failure else "not_predicted",
                     "blocker_category": failure["code"] if failure else prediction.get("outcome", {}).get("blocker_category", "unrecorded") if prediction else "unrecorded"})
    roles = sorted({entry["role"] for entry in rows})
    return {"cases": rows, "registered_cases": len(rows),
            "distinct_families": len({entry["family_id"] for entry in rows}),
            "by_role": {role: {"cases": sum(entry["role"] == role for entry in rows),
                                 "families": len({entry["family_id"] for entry in rows if entry["role"] == role})} for role in roles},
            "by_branch": dict(Counter(entry["branch"] for entry in rows)),
            "decisions": dict(Counter(entry["decision"] for entry in rows)),
            "blockers": dict(Counter(entry["blocker_category"] for entry in rows)),
            "held_out_acceptance": "not_evaluated", "claim": CLAIM}
