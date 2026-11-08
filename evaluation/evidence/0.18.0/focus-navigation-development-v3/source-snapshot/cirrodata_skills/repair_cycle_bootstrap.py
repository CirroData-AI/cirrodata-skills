"""Create and verify an isolated repair-cycle input contract."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence


SCHEMA_VERSION = "cirrodata.repair-cycle-input/v1"
RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,127}$")


class BootstrapError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_object(value: dict[str, Any]) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def atomic_write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temporary)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip() or f"exit={result.returncode}"
        raise BootstrapError(f"git {' '.join(args)} failed for {repo}: {detail}")
    return result.stdout.strip()


def clean_repo_binding(repo: Path, base_ref: str) -> dict[str, Any]:
    if not repo.is_dir() or run_git(repo, "rev-parse", "--is-inside-work-tree") != "true":
        raise BootstrapError(f"CIRRODATA_REPO is not a Git worktree: {repo}")
    head_sha = run_git(repo, "rev-parse", "HEAD")
    base_sha = run_git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}")
    status = run_git(repo, "status", "--porcelain=v1", "--untracked-files=normal")
    if status:
        dirty = [line[3:] if len(line) > 3 else line for line in status.splitlines()]
        raise BootstrapError("CIRRODATA_REPO must be clean before bootstrap; dirty paths: " + ", ".join(dirty))
    if head_sha != base_sha:
        raise BootstrapError(
            f"CIRRODATA_REPO HEAD must equal BASE_REF for a clean replay: head={head_sha}, base={base_sha}"
        )
    return {"path": str(repo), "base_ref": base_ref, "head_sha": head_sha, "base_sha": base_sha}


def require_within(path: Path, root: Path, label: str) -> None:
    if not path.is_relative_to(root):
        raise BootstrapError(f"{label} must be inside {root}: {path}")


def contract_path(workspace: Path, run_id: str) -> Path:
    return workspace / "runs" / run_id / "repair-cycle-input.json"


def create_contract(
    *,
    workspace_value: str,
    run_id: str,
    repo_value: str,
    base_ref: str,
    query: str,
    evidence_values: Sequence[str],
    control_root_value: str,
) -> Path:
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise BootstrapError("RUN_ID must be 3-128 safe filename characters")
    if not query.strip():
        raise BootstrapError("issue query/evidence summary is required")
    if not base_ref.strip():
        raise BootstrapError("BASE_REF is required")
    if not evidence_values:
        raise BootstrapError("at least one explicit issue evidence file is required")

    workspace = Path(workspace_value).expanduser().resolve()
    repo = Path(repo_value).expanduser().resolve()
    control_root = Path(control_root_value).expanduser().resolve()
    input_root = workspace / "inputs" / run_id
    run_dir = workspace / "runs" / run_id
    output = contract_path(workspace, run_id)

    if workspace == repo or workspace.is_relative_to(repo) or repo.is_relative_to(workspace):
        raise BootstrapError("CIRRODATA_WORKSPACE and CIRRODATA_REPO must be separate directory trees")
    if workspace == control_root or workspace.is_relative_to(control_root):
        raise BootstrapError("CIRRODATA_WORKSPACE must not be inside the read-only control-plane root")
    if run_dir.exists() and any(run_dir.iterdir()):
        raise BootstrapError(f"RUN_ID already has artifacts; use a new RUN_ID or explicit bootstrap-check: {run_dir}")

    evidence: list[dict[str, Any]] = []
    for raw in evidence_values:
        path = Path(raw).expanduser().resolve()
        require_within(path, input_root, "evidence file")
        if not path.is_file() or path.is_symlink():
            raise BootstrapError(f"evidence must be a regular file: {path}")
        evidence.append({"path": str(path), "sha256": sha256_file(path), "size": path.stat().st_size})

    repository = clean_repo_binding(repo, base_ref)
    binding = {
        "run_id": run_id,
        "workspace": str(workspace),
        "run_dir": str(run_dir),
        "input_root": str(input_root),
        "query": query.strip(),
        "repository": repository,
        "evidence": evidence,
        "allowed_read_roots": [str(control_root), str(repo), str(input_root), str(run_dir)],
        "source_policy": {
            "filesystem_discovery_allowed": False,
            "prior_run_used": False,
            "prior_candidate_used": False,
            "historical_fix_used": False,
        },
    }
    payload = {
        "schema_version": SCHEMA_VERSION,
        "status": "ready",
        "created_at": now_iso(),
        **binding,
        "binding_sha256": sha256_object(binding),
    }
    atomic_write(output, payload)
    return output


def read_contract(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BootstrapError(f"repair-cycle input contract is missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise BootstrapError(f"repair-cycle input contract is invalid JSON: {path}: {exc}") from exc
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise BootstrapError(f"unsupported repair-cycle input contract: {path}")
    return value


def verify_contract(
    *, workspace_value: str, run_id: str, repo_value: str, base_ref: str,
    allow_post_execution: bool = False, allow_descendant_head: bool = False,
) -> Path:
    workspace = Path(workspace_value).expanduser().resolve()
    path = contract_path(workspace, run_id)
    payload = read_contract(path)
    if payload.get("run_id") != run_id or payload.get("workspace") != str(workspace):
        raise BootstrapError("repair-cycle input contract identity drifted")
    repo = Path(repo_value).expanduser().resolve()
    if allow_post_execution:
        recorded = payload.get("repository")
        if not isinstance(recorded, dict) or recorded.get("path") != str(repo) or recorded.get("base_ref") != base_ref:
            raise BootstrapError("repair-cycle repository binding drifted")
        base_sha = run_git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}")
        if recorded.get("base_sha") != base_sha:
            raise BootstrapError("repair-cycle repository baseline drifted")
        head_sha = run_git(repo, "rev-parse", "HEAD")
        if head_sha != recorded.get("head_sha"):
            if not allow_descendant_head:
                raise BootstrapError("repair-cycle repository HEAD drifted before commit closure")
            run_git(repo, "merge-base", "--is-ancestor", str(recorded.get("head_sha") or ""), "HEAD")
    elif payload.get("repository") != clean_repo_binding(repo, base_ref):
        raise BootstrapError("repair-cycle repository binding drifted")
    evidence = payload.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        raise BootstrapError("repair-cycle input contract has no evidence")
    input_root = Path(str(payload.get("input_root") or "")).resolve()
    for item in evidence:
        if not isinstance(item, dict):
            raise BootstrapError("repair-cycle evidence entry is invalid")
        evidence_path = Path(str(item.get("path") or "")).resolve()
        require_within(evidence_path, input_root, "evidence file")
        if not evidence_path.is_file() or evidence_path.is_symlink():
            raise BootstrapError(f"evidence is missing or not regular: {evidence_path}")
        if item.get("sha256") != sha256_file(evidence_path) or item.get("size") != evidence_path.stat().st_size:
            raise BootstrapError(f"evidence hash or size drifted: {evidence_path}")
    binding = {key: payload[key] for key in (
        "run_id", "workspace", "run_dir", "input_root", "query", "repository", "evidence",
        "allowed_read_roots", "source_policy",
    )}
    if payload.get("binding_sha256") != sha256_object(binding):
        raise BootstrapError("repair-cycle input binding hash drifted")
    return path
