"""Caller-owned project settings and explicit issue drafts before repair bootstrap."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .repair_cycle_bootstrap import RUN_ID_PATTERN, atomic_write, now_iso, sha256_file
from .run_status import build_status


class IntakeError(RuntimeError):
    pass


PROJECT_SCHEMA = "cirrodata.project-config/v1"
DRAFT_SCHEMA = "cirrodata.issue-draft/v1"
FIELDS = ("description", "reproduction", "actual", "expected", "version")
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
    if not isinstance(value.get("repository"), str) or not isinstance(value.get("base_ref"), str):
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
    value = read_object(draft_path(workspace, run_id), DRAFT_SCHEMA)
    if value.get("run_id") != run_id:
        raise IntakeError("issue draft run identity does not match")
    fields = value.get("fields")
    if not isinstance(fields, dict) or any(not isinstance(fields.get(name), str) for name in FIELDS):
        raise IntakeError("issue draft fields are invalid")
    if not isinstance(value.get("attachments"), list):
        raise IntakeError("issue draft attachments are invalid")
    if not isinstance(value.get("issue_ref"), str) or any(
        not isinstance(item, dict) or not isinstance(item.get("name"), str)
        or not isinstance(item.get("sha256"), str) or not isinstance(item.get("size"), int)
        for item in value["attachments"]
    ):
        raise IntakeError("issue draft attachment metadata is invalid")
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
    return [name for name in FIELDS if not draft["fields"].get(name, "").strip()]


def draft_report(draft: dict[str, Any], workspace: Path) -> dict[str, Any]:
    missing = missing_fields(draft)
    return {
        "run_id": draft["run_id"],
        "status": "ready_to_bind" if not missing else "needs_information",
        "missing_fields": missing,
        "draft": str(draft_path(workspace, draft["run_id"])),
        "evidence": str(draft_root(workspace, draft["run_id"]) / "issue.md"),
        "next_action": "bind" if not missing else "update missing fields or explicitly confirm incomplete input",
    }


def save_draft(
    workspace_value: str, run_id: str, *, fields: dict[str, str | None],
    issue_ref: str | None = None, attachment_values: list[str] | None = None, update: bool = False,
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
        }
    for name in FIELDS:
        value = fields.get(name)
        if value is not None:
            draft["fields"][name] = value.strip()
    if issue_ref is not None:
        draft["issue_ref"] = issue_ref.strip()
    attachments = draft["attachments"]
    for raw in attachment_values or []:
        source = Path(raw).expanduser()
        if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_ATTACHMENT_BYTES:
            raise IntakeError(f"attachment must be a regular file of at most 16 MiB: {source}")
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", source.name)
        name = f"attachment-{len(attachments) + 1:02d}-{safe_name}"
        target = root / name
        if target.exists() or target.is_symlink():
            raise IntakeError(f"attachment output already exists: {target}")
        root.mkdir(parents=True, exist_ok=True)
        with source.open("rb") as incoming, target.open("xb") as outgoing:
            shutil.copyfileobj(incoming, outgoing)
        attachments.append({"name": name, "sha256": sha256_file(target), "size": target.stat().st_size})
    draft["updated_at"] = now_iso()
    write_text_atomic(root / "issue.md", render_issue(draft))
    atomic_write(path, draft)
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
                tasks.append({"run_id": run_id, "status": state["status"], "stage": state["authoritative_stage"], "bound": True})
            except Exception as exc:
                tasks.append({"run_id": run_id, "status": "artifact_error", "stage": str(exc), "bound": True})
        elif draft_path(workspace, run_id).is_file():
            try:
                state = check_draft(workspace_value, run_id)
                tasks.append({"run_id": run_id, "status": state["status"], "stage": "draft", "bound": False})
            except IntakeError as exc:
                tasks.append({"run_id": run_id, "status": "artifact_error", "stage": str(exc), "bound": False})
    return tasks
