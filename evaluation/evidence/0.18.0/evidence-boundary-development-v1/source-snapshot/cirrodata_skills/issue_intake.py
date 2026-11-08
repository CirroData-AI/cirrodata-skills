"""Caller-owned project settings and explicit issue drafts before repair bootstrap."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import hashlib
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from .repair_cycle_bootstrap import RUN_ID_PATTERN, atomic_write, now_iso, sha256_file
from .run_status import build_status


class IntakeError(RuntimeError):
    pass


PROJECT_SCHEMA = "cirrodata.project-config/v1"
DRAFT_SCHEMA_V1 = "cirrodata.issue-draft/v1"
DRAFT_SCHEMA = "cirrodata.issue-draft/v2"
FIELDS = ("description", "reproduction", "actual", "expected", "version")
PROBLEM_TYPES = ("wrong_result", "crash", "load", "performance", "feature", "environment", "other")
VALIDATION_PURPOSES = ("real_issue", "historical_replay", "branch_qualification", "controlled_scenario", "held_out")
EVIDENCE_KINDS = (
    "reproduction_sql", "execution_command", "error_log", "stack_trace", "data_sample",
    "profile", "expected_output", "design_notes", "deployment_proof", "baseline_commit", "frozen_input",
)
MAX_TEXT_BYTES = 1024 * 1024
MAX_ATTACHMENT_BYTES = 16 * 1024 * 1024


def resolved_workspace(value: str) -> Path:
    return Path(value).expanduser().resolve()


def require_run_id(run_id: str) -> None:
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise IntakeError("RUN_ID must be 3-128 safe filename characters")


def read_object(path: Path, schema: str) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise IntakeError(f"required caller-owned file is missing or is a symlink: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IntakeError(f"invalid JSON file {path}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != schema:
        raise IntakeError(f"unsupported file contract: {path}")
    return value


def read_json_object(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise IntakeError(f"required caller-owned file is missing or is a symlink: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IntakeError(f"invalid JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise IntakeError(f"expected JSON object: {path}")
    return value


def project_path(workspace: Path) -> Path:
    return workspace / "project.json"


def configure_project(workspace_value: str, repo_value: str, base_ref: str, *, replace: bool = False) -> Path:
    workspace = resolved_workspace(workspace_value)
    repo = Path(repo_value).expanduser().resolve()
    if workspace == repo or workspace.is_relative_to(repo) or repo.is_relative_to(workspace):
        raise IntakeError("workspace and Doris repository must be separate directory trees")
    if not repo.is_dir() or not base_ref.strip():
        raise IntakeError("existing Doris repository and non-empty Git baseline are required")
    probe = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--is-inside-work-tree"],
        text=True, capture_output=True, check=False,
    )
    baseline = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", f"{base_ref}^{{commit}}"],
        text=True, capture_output=True, check=False,
    )
    if probe.returncode or probe.stdout.strip() != "true" or baseline.returncode:
        raise IntakeError("Doris repository or Git baseline cannot be resolved")
    path = project_path(workspace)
    if (path.exists() or path.is_symlink()) and not replace:
        raise IntakeError(f"project config already exists: {path}; use --replace to change future runs")
    if path.is_symlink():
        raise IntakeError(f"project config is a symlink: {path}")
    atomic_write(path, {
        "schema_version": PROJECT_SCHEMA,
        "repository": str(repo),
        "base_ref": base_ref.strip(),
        "configured_at": now_iso(),
    })
    return path


def read_project(workspace_value: str) -> dict[str, Any]:
    workspace = resolved_workspace(workspace_value)
    value = read_object(project_path(workspace), PROJECT_SCHEMA)
    if set(value) != {"schema_version", "repository", "base_ref", "configured_at"}:
        raise IntakeError("project config fields do not match the v1 contract")
    if (not isinstance(value.get("repository"), str) or not value["repository"]
            or not isinstance(value.get("base_ref"), str) or not value["base_ref"]
            or not isinstance(value.get("configured_at"), str)):
        raise IntakeError("project config has invalid repository or base_ref")
    return value


def draft_root(workspace: Path, run_id: str) -> Path:
    require_run_id(run_id)
    if (workspace / "inputs").is_symlink() or (workspace / "runs").is_symlink():
        raise IntakeError("workspace inputs and runs directories must not be symlinks")
    return workspace / "inputs" / run_id


def draft_path(workspace: Path, run_id: str) -> Path:
    return draft_root(workspace, run_id) / "issue-draft.json"


def read_draft(workspace_value: str, run_id: str) -> dict[str, Any]:
    workspace = resolved_workspace(workspace_value)
    value = read_json_object(draft_path(workspace, run_id))
    schema = value.get("schema_version")
    common = {"schema_version", "run_id", "created_at", "updated_at", "issue_ref", "fields", "attachments"}
    expected = common if schema == DRAFT_SCHEMA_V1 else common | {
        "problem_type", "validation_purpose", "evidence_kinds", "revision_count",
    }
    if schema not in {DRAFT_SCHEMA_V1, DRAFT_SCHEMA} or set(value) != expected:
        raise IntakeError("issue draft fields do not match a supported contract")
    if value.get("run_id") != run_id:
        raise IntakeError("issue draft run identity does not match")
    fields = value.get("fields")
    if (not isinstance(fields, dict) or set(fields) != set(FIELDS)
            or any(not isinstance(fields.get(name), str) for name in FIELDS)):
        raise IntakeError("issue draft fields are invalid")
    if not isinstance(value.get("attachments"), list):
        raise IntakeError("issue draft attachments are invalid")
    if (not isinstance(value.get("issue_ref"), str)
            or not isinstance(value.get("created_at"), str) or not isinstance(value.get("updated_at"), str) or any(
        not isinstance(item, dict) or set(item) != {"name", "sha256", "size"}
        or not isinstance(item.get("name"), str)
        or not isinstance(item.get("sha256"), str) or not isinstance(item.get("size"), int)
        for item in value["attachments"]
    )):
        raise IntakeError("issue draft attachment metadata is invalid")
    if schema == DRAFT_SCHEMA and (
        value.get("problem_type") not in (*PROBLEM_TYPES, "")
        or value.get("validation_purpose") not in (*VALIDATION_PURPOSES, "")
        or not isinstance(value.get("evidence_kinds"), list)
        or not isinstance(value.get("revision_count"), int) or value["revision_count"] < 0
        or any(kind not in EVIDENCE_KINDS for kind in value["evidence_kinds"])
        or len(value["evidence_kinds"]) != len(set(value["evidence_kinds"]))
    ):
        raise IntakeError("issue draft classification is invalid")
    return value


def read_explicit_text(path_value: str) -> str:
    path = Path(path_value).expanduser()
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_TEXT_BYTES:
        raise IntakeError(f"text input must be a regular file of at most 1 MiB: {path}")
    try:
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as exc:
        raise IntakeError(f"cannot read UTF-8 text input {path}: {exc}") from exc


def write_text_atomic(path: Path, value: str) -> None:
    if path.is_symlink():
        raise IntakeError(f"output file is a symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temporary)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def render_issue(draft: dict[str, Any]) -> str:
    fields = draft["fields"]
    rows = [f"# Issue {draft.get('issue_ref') or draft['run_id']}", ""]
    if draft.get("schema_version") == DRAFT_SCHEMA:
        evidence = ", ".join(f"`{item}`" for item in draft["evidence_kinds"]) or "none"
        rows.extend((
            "## Validation classification", "",
            f"- Problem type: `{draft['problem_type'] or 'pending'}`",
            f"- Validation purpose: `{draft['validation_purpose'] or 'pending'}`",
            f"- Evidence kinds: {evidence}", "",
        ))
    for name, heading in (
        ("description", "Problem"), ("version", "Doris version"),
        ("reproduction", "Reproduction"), ("actual", "Actual"), ("expected", "Expected"),
    ):
        rows.extend((f"## {heading}", "", fields[name] or "Pending confirmation", ""))
    if draft["attachments"]:
        rows.extend(("## Explicit attachments", ""))
        rows.extend(f"- {item['name']} (SHA-256: {item['sha256']})" for item in draft["attachments"])
        rows.append("")
    return "\n".join(rows)


def missing_fields(draft: dict[str, Any]) -> list[str]:
    required = {
        "feature": ("description", "expected", "version"),
        "environment": ("description", "actual", "expected", "version"),
    }.get(draft.get("problem_type"), FIELDS)
    return [name for name in required if not draft["fields"].get(name, "").strip()]


def missing_evidence(draft: dict[str, Any]) -> list[str]:
    if draft.get("schema_version") == DRAFT_SCHEMA_V1:
        return []
    kinds = set(draft["evidence_kinds"])
    alternatives = {
        "crash": ({"error_log", "stack_trace"},),
        "load": ({"reproduction_sql", "execution_command"},),
        "performance": ({"profile"},),
        "feature": ({"design_notes"},),
    }.get(draft["problem_type"], ())
    missing = [" or ".join(sorted(group)) for group in alternatives if not group.intersection(kinds)]
    purpose_required = {
        "historical_replay": "baseline_commit",
        "branch_qualification": "baseline_commit",
        "held_out": "frozen_input",
    }.get(draft["validation_purpose"])
    if purpose_required and purpose_required not in kinds:
        missing.append(purpose_required)
    return missing


def claim_boundary(draft: dict[str, Any]) -> str:
    return {
        "real_issue": "Real-use qualification only; not held-out unless frozen before rule inspection.",
        "historical_replay": "Repeatability/workflow qualification only; not independent held-out evidence.",
        "branch_qualification": "Branch support requires repository and runtime evidence for that branch.",
        "controlled_scenario": "Safety/usability evidence only; does not measure issue generalization.",
        "held_out": "Provisional until contamination review and a frozen label-blind prediction complete.",
    }.get(draft.get("validation_purpose"), "Legacy v1 input has no validation-purpose claim.")


def draft_report(draft: dict[str, Any], workspace: Path) -> dict[str, Any]:
    missing = missing_fields(draft)
    evidence_gaps = missing_evidence(draft)
    classification_gaps = [] if draft.get("schema_version") == DRAFT_SCHEMA_V1 else [
        name for name in ("problem_type", "validation_purpose") if not draft.get(name)
    ]
    ready = not missing and not evidence_gaps and not classification_gaps
    return {
        "run_id": draft["run_id"],
        "status": "ready_to_bind" if ready else "needs_information",
        "missing_fields": missing,
        "missing_classification": classification_gaps,
        "missing_evidence": evidence_gaps,
        "problem_type": draft.get("problem_type", "legacy_unclassified"),
        "validation_purpose": draft.get("validation_purpose", "legacy_unclassified"),
        "claim_boundary": claim_boundary(draft),
        "draft": str(draft_path(workspace, draft["run_id"])),
        "evidence": str(draft_root(workspace, draft["run_id"]) / "issue.md"),
        "next_action": "bind" if ready else "update missing facts/evidence or explicitly confirm incomplete input",
    }


def save_draft(
    workspace_value: str, run_id: str, *, fields: dict[str, str | None],
    issue_ref: str | None = None, attachment_values: list[str] | None = None, update: bool = False,
    problem_type: str | None = None, validation_purpose: str | None = None,
    evidence_kinds: list[str] | None = None, replace_evidence_kinds: bool = False,
) -> dict[str, Any]:
    workspace = resolved_workspace(workspace_value)
    root = draft_root(workspace, run_id)
    if (workspace / "runs" / run_id / "repair-cycle-input.json").exists():
        raise IntakeError("this run is already bound; preserve it and use a new RUN_ID for changed input")
    path = draft_path(workspace, run_id)
    if root.is_symlink() or path.is_symlink() or (root / "issue.md").is_symlink():
        raise IntakeError("input directory or draft output is a symlink")
    if update:
        draft = read_draft(workspace_value, run_id)
        original = deepcopy(draft)
        if draft["schema_version"] == DRAFT_SCHEMA_V1:
            draft.update(
                schema_version=DRAFT_SCHEMA,
                problem_type="other",
                validation_purpose="real_issue",
                evidence_kinds=[],
                revision_count=0,
            )
    else:
        if root.exists() and (path.exists() or any(root.iterdir())):
            raise IntakeError(f"input directory already contains files: {root}; use issue update or a new RUN_ID")
        draft = {
            "schema_version": DRAFT_SCHEMA,
            "run_id": run_id,
            "created_at": now_iso(),
            "issue_ref": "",
            "fields": {name: "" for name in FIELDS},
            "attachments": [],
            "problem_type": problem_type or "other",
            "validation_purpose": validation_purpose or "real_issue",
            "evidence_kinds": [],
            "revision_count": 0,
        }
        original = None
    for name in FIELDS:
        value = fields.get(name)
        if value is not None:
            draft["fields"][name] = value.strip()
    if issue_ref is not None:
        draft["issue_ref"] = issue_ref.strip()
    if problem_type is not None:
        draft["problem_type"] = problem_type
    if validation_purpose is not None:
        draft["validation_purpose"] = validation_purpose
    if replace_evidence_kinds:
        draft["evidence_kinds"] = list(dict.fromkeys(evidence_kinds or []))
    elif evidence_kinds:
        draft["evidence_kinds"] = list(dict.fromkeys([*draft["evidence_kinds"], *evidence_kinds]))
    if update:
        draft["revision_count"] += 1
    attachments = draft["attachments"]
    planned: list[tuple[Path, str, Path]] = []
    for raw in attachment_values or []:
        source = Path(raw).expanduser()
        if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_ATTACHMENT_BYTES:
            raise IntakeError(f"attachment must be a regular file of at most 16 MiB: {source}")
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", source.name)
        name = f"attachment-{len(attachments) + len(planned) + 1:02d}-{safe_name}"
        target = root / name
        if target.exists() or target.is_symlink():
            raise IntakeError(f"attachment output already exists: {target}")
        planned.append((source, name, target))
    staged: list[tuple[Path, str, Path]] = []
    installed: list[Path] = []
    try:
        root.mkdir(parents=True, exist_ok=True)
        for source, name, target in planned:
            fd, temporary = tempfile.mkstemp(prefix=f".{name}.", suffix=".tmp", dir=str(root))
            staged_path = Path(temporary)
            staged.append((staged_path, name, target))
            with os.fdopen(fd, "wb") as outgoing, source.open("rb") as incoming:
                shutil.copyfileobj(incoming, outgoing)
                outgoing.flush()
                os.fsync(outgoing.fileno())
        for staged_path, name, target in staged:
            staged_path.replace(target)
            installed.append(target)
            attachments.append({"name": name, "sha256": sha256_file(target), "size": target.stat().st_size})
        draft["updated_at"] = now_iso()
        write_text_atomic(root / "issue.md", render_issue(draft))
        atomic_write(path, draft)
    except Exception as exc:
        for staged_path, _name, _target in staged:
            if staged_path.exists():
                staged_path.unlink()
        for target in installed:
            if target.exists():
                target.unlink()
        try:
            if original is not None:
                write_text_atomic(root / "issue.md", render_issue(original))
                atomic_write(path, original)
            else:
                for output in (root / "issue.md", path):
                    if output.is_file() and not output.is_symlink():
                        output.unlink()
                if root.is_dir() and not any(root.iterdir()):
                    root.rmdir()
        except OSError:
            pass
        if isinstance(exc, OSError):
            raise IntakeError(f"failed to save issue draft atomically: {exc}") from exc
        raise
    return draft_report(draft, workspace)


def verify_draft_files(draft: dict[str, Any], workspace: Path) -> list[str]:
    root = draft_root(workspace, draft["run_id"])
    errors: list[str] = []
    issue = root / "issue.md"
    try:
        rendered = issue.read_text(encoding="utf-8") if issue.is_file() and not issue.is_symlink() else None
    except (OSError, UnicodeError):
        rendered = None
    if rendered != render_issue(draft):
        errors.append("rendered issue.md is missing or differs from the draft")
    for item in draft["attachments"]:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            errors.append("invalid attachment entry")
            continue
        name = item["name"]
        if Path(name).name != name or not name.startswith("attachment-"):
            errors.append("unsafe attachment name")
            continue
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != item.get("size") or sha256_file(path) != item.get("sha256"):
            errors.append(f"attachment changed or missing: {name}")
    return errors


def check_draft(workspace_value: str, run_id: str) -> dict[str, Any]:
    workspace = resolved_workspace(workspace_value)
    draft = read_draft(workspace_value, run_id)
    report = draft_report(draft, workspace)
    errors = verify_draft_files(draft, workspace)
    if errors:
        report.update(status="input_drift", errors=errors, next_action="preserve this draft and investigate drift")
    return report


def list_tasks(workspace_value: str) -> list[dict[str, Any]]:
    workspace = resolved_workspace(workspace_value)
    input_root, runs_root = workspace / "inputs", workspace / "runs"
    if input_root.is_symlink() or runs_root.is_symlink():
        raise IntakeError("workspace inputs and runs directories must not be symlinks")
    ids: set[str] = set()
    for root in (input_root, runs_root):
        if root.is_dir():
            ids.update(child.name for child in root.iterdir() if child.is_dir() and not child.is_symlink() and RUN_ID_PATTERN.fullmatch(child.name))
    tasks: list[dict[str, Any]] = []
    for run_id in sorted(ids):
        if (runs_root / run_id / "repair-cycle-input.json").is_file():
            try:
                state = build_status(workspace, run_id)
                contract = read_object(runs_root / run_id / "repair-cycle-input.json", "cirrodata.repair-cycle-input/v1")
                draft = read_draft(workspace_value, run_id) if draft_path(workspace, run_id).is_file() else None
                tasks.append({
                    "run_id": run_id, "issue_ref": draft.get("issue_ref", "") if draft else "",
                    "summary": draft["fields"]["description"] if draft else str(contract.get("query") or ""),
                    "updated_at": str((draft or contract).get("updated_at") or contract.get("created_at") or ""),
                    "status": state["status"], "stage": state["authoritative_stage"],
                    "next_action": str(state.get("next_action") or ""), "bound": True,
                    "problem_type": draft.get("problem_type", "legacy_unclassified") if draft else "legacy_unclassified",
                    "validation_purpose": draft.get("validation_purpose", "legacy_unclassified") if draft else "legacy_unclassified",
                })
            except Exception as exc:
                tasks.append({"run_id": run_id, "issue_ref": "", "summary": "", "updated_at": "",
                              "status": "artifact_error", "stage": str(exc), "next_action": "inspect task artifacts", "bound": True})
        elif draft_path(workspace, run_id).is_file():
            try:
                draft = read_draft(workspace_value, run_id)
                state = check_draft(workspace_value, run_id)
                tasks.append({
                    "run_id": run_id, "issue_ref": draft.get("issue_ref", ""),
                    "summary": draft["fields"]["description"], "updated_at": draft.get("updated_at", ""),
                    "status": state["status"], "stage": "draft", "next_action": state["next_action"], "bound": False,
                    "problem_type": draft.get("problem_type", "legacy_unclassified"),
                    "validation_purpose": draft.get("validation_purpose", "legacy_unclassified"),
                })
            except IntakeError as exc:
                tasks.append({"run_id": run_id, "issue_ref": "", "summary": "", "updated_at": "",
                              "status": "artifact_error", "stage": str(exc), "next_action": "inspect task artifacts", "bound": False})
    return sorted(tasks, key=lambda item: (str(item.get("updated_at") or ""), item["run_id"]), reverse=True)


def elapsed_seconds(start: str, end: str) -> int | None:
    try:
        return max(0, int((datetime.fromisoformat(end.replace("Z", "+00:00"))
                           - datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()))
    except (TypeError, ValueError):
        return None


def task_diagnostic(workspace_value: str, run_id: str, product_version: str) -> dict[str, Any]:
    """Build a shareable task summary without issue text, paths, identifiers, or attachment names."""
    workspace = resolved_workspace(workspace_value)
    require_run_id(run_id)
    draft_file = draft_path(workspace, run_id)
    draft = read_draft(workspace_value, run_id) if draft_file.is_file() else None
    bound_file = workspace / "runs" / run_id / "repair-cycle-input.json"
    contract = read_object(bound_file, "cirrodata.repair-cycle-input/v1") if bound_file.is_file() else None
    if draft is None and contract is None:
        raise IntakeError("task does not exist in this workspace")
    input_report = draft_report(draft, workspace) if draft else None
    status = build_status(workspace, run_id) if contract else None
    blockers = status.get("blockers") if isinstance(status, dict) else {}
    if not isinstance(blockers, dict):
        blockers = {}
    draft_created = str(draft.get("created_at") or "") if draft else ""
    bound_created = str(contract.get("created_at") or "") if contract else ""
    return {
        "schema_version": "cirrodata.task-diagnostic/v1",
        "product_version": product_version,
        "task_fingerprint": hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:16],
        "generated_at": now_iso(),
        "classification": {
            "problem_type": draft.get("problem_type", "legacy_unclassified") if draft else "legacy_unclassified",
            "validation_purpose": draft.get("validation_purpose", "legacy_unclassified") if draft else "legacy_unclassified",
            "claim_boundary": claim_boundary(draft) if draft else "Direct bootstrap input has no validation-purpose claim.",
        },
        "input": {
            "draft_schema": draft.get("schema_version", "none") if draft else "none",
            "status": input_report.get("status", "bound_directly") if input_report else "bound_directly",
            "missing_field_count": len(input_report.get("missing_fields") or []) if input_report else 0,
            "missing_evidence_count": len(input_report.get("missing_evidence") or []) if input_report else 0,
            "evidence_kinds": list(draft.get("evidence_kinds") or []) if draft else [],
            "attachment_count": len(draft.get("attachments") or []) if draft else None,
            "revision_count": draft.get("revision_count") if draft and draft.get("schema_version") == DRAFT_SCHEMA else None,
        },
        "progress": {
            "bound": contract is not None,
            "status": status.get("status", "draft") if status else "draft",
            "stage": status.get("authoritative_stage", "draft") if status else "draft",
            "completed_gate_count": len(status.get("completed_gates") or []) if status else 0,
            "blocker_counts": {name: len(items or []) for name, items in sorted(blockers.items())},
        },
        "timing": {
            "draft_created_at": draft_created or None,
            "bound_at": bound_created or None,
            "draft_to_bind_seconds": elapsed_seconds(draft_created, bound_created) if draft_created and bound_created else None,
        },
        "redaction": {
            "issue_text_included": False,
            "issue_reference_included": False,
            "repository_path_included": False,
            "attachment_names_included": False,
        },
    }
