#!/usr/bin/env python3
"""Create and verify isolated CirroData workflow run manifests.

The run manifest binds workflow artifacts to one run ID, query, repository,
base ref, and repository state. The artifact inventory provides SHA-256 hashes
for files produced under the run directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


VERSION = "2026-07-15-v1-run-manifest-lineage"
RUN_SCHEMA_VERSION = "cirrodata.run-manifest/v1"
INVENTORY_SCHEMA_VERSION = "cirrodata.artifact-inventory/v1"

INVENTORY_EXCLUDED_NAMES = {
    "artifact-inventory.json",
    "workflow-smoke-test.json",
    "workflow-smoke-test.md",
}


class ManifestError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    return sha256_bytes(value.encode("utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def read_json_object(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ManifestError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ManifestError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"JSON root must be an object: {path}")
    return data


def run_git(repo: Path, args: Sequence[str], *, allow_failure: bool = False) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0 and not allow_failure:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
        raise ManifestError(f"git {' '.join(args)} failed in {repo}: {detail}")
    return proc


def git_lines(repo: Path, args: Sequence[str]) -> List[str]:
    proc = run_git(repo, args)
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def validate_repo(repo_dir: str) -> Path:
    repo = Path(repo_dir).expanduser().resolve()
    if not repo.is_dir():
        raise ManifestError(f"Repository directory does not exist: {repo}")
    probe = run_git(repo, ["rev-parse", "--is-inside-work-tree"], allow_failure=True)
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        raise ManifestError(f"Not a Git work tree: {repo}")
    return repo


def collect_changed_files(repo: Path, base_ref: str) -> Dict[str, List[str]]:
    committed = git_lines(repo, ["diff", "--name-only", f"{base_ref}...HEAD"])
    staged = git_lines(repo, ["diff", "--cached", "--name-only"])
    unstaged = git_lines(repo, ["diff", "--name-only"])
    # Preserve Git's directory-level representation for untracked directories.
    # `git ls-files --others` expands a replaced submodule/gitlink into thousands
    # of vendored files, which overwhelms routing and test selection.
    status_z = run_git(repo, ["status", "--porcelain=v1", "-z", "--untracked-files=normal"]).stdout
    untracked = sorted({record[3:].rstrip("/") for record in status_z.split("\0") if record.startswith("?? ") and record[3:]})
    combined = sorted(set(committed + staged + unstaged + untracked))
    return {
        "all": combined,
        "committed": sorted(set(committed)),
        "staged": sorted(set(staged)),
        "unstaged": sorted(set(unstaged)),
        "untracked": sorted(set(untracked)),
    }


def fingerprint_untracked_path(repo: Path, rel_path: str) -> Dict[str, Any]:
    path = repo / rel_path
    if path.is_file() and not path.is_symlink():
        return {"path": rel_path, "kind": "file", "sha256": sha256_file(path), "size": path.stat().st_size}
    if path.is_symlink():
        return {"path": rel_path, "kind": "symlink", "target": os.readlink(path)}
    if path.is_dir():
        metadata: List[Tuple[str, int, int]] = []
        for child in sorted(path.rglob("*")):
            if child.is_file() and not child.is_symlink():
                stat = child.stat()
                metadata.append((child.relative_to(path).as_posix(), stat.st_size, stat.st_mtime_ns))
        return {
            "path": rel_path,
            "kind": "directory",
            "entry_count": len(metadata),
            "metadata_sha256": sha256_text(json.dumps(metadata, ensure_ascii=False, separators=(",", ":"))),
        }
    return {"path": rel_path, "kind": "missing"}


def collect_repo_state(repo_dir: str, base_ref: str) -> Dict[str, Any]:
    repo = validate_repo(repo_dir)
    head_sha = run_git(repo, ["rev-parse", "HEAD"]).stdout.strip()
    base_probe = run_git(repo, ["rev-parse", "--verify", f"{base_ref}^{{commit}}"], allow_failure=True)
    if base_probe.returncode != 0:
        detail = base_probe.stderr.strip() or f"Base ref cannot be resolved: {base_ref}"
        raise ManifestError(detail)
    base_sha = base_probe.stdout.strip()
    changed = collect_changed_files(repo, base_ref)
    status = run_git(repo, ["status", "--porcelain=v1", "--untracked-files=normal"]).stdout
    unstaged_diff = run_git(repo, ["diff", "--binary"]).stdout
    staged_diff = run_git(repo, ["diff", "--cached", "--binary"]).stdout
    untracked_fingerprints = [fingerprint_untracked_path(repo, path) for path in changed["untracked"]]
    state_identity = {
        "head_sha": head_sha,
        "base_ref": base_ref,
        "base_sha": base_sha,
        "changed_files": changed,
        "status_porcelain": status.splitlines(),
        "unstaged_diff_sha256": sha256_text(unstaged_diff),
        "staged_diff_sha256": sha256_text(staged_diff),
        "untracked_fingerprints": untracked_fingerprints,
    }
    return {
        "path": str(repo),
        **state_identity,
        "state_sha256": sha256_text(json.dumps(state_identity, ensure_ascii=False, sort_keys=True)),
        "captured_at": now_iso(),
    }


def validate_run_manifest(data: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if data.get("schema_version") != RUN_SCHEMA_VERSION:
        errors.append(f"schema_version must be {RUN_SCHEMA_VERSION}")
    for key in ("run_id", "workflow", "query_sha256", "created_at", "repo"):
        if not data.get(key):
            errors.append(f"missing required field: {key}")
    repo = data.get("repo")
    if not isinstance(repo, dict):
        errors.append("repo must be an object")
    else:
        for key in ("path", "head_sha", "base_ref", "base_sha", "state_sha256"):
            if not repo.get(key):
                errors.append(f"repo missing required field: {key}")
    return errors


def validate_inventory(data: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if data.get("schema_version") != INVENTORY_SCHEMA_VERSION:
        errors.append(f"schema_version must be {INVENTORY_SCHEMA_VERSION}")
    if not data.get("run_id"):
        errors.append("missing required field: run_id")
    if not isinstance(data.get("repo_state"), dict):
        errors.append("repo_state must be an object")
    artifacts = data.get("artifacts")
    if not isinstance(artifacts, list):
        errors.append("artifacts must be an array")
    else:
        for index, item in enumerate(artifacts):
            if not isinstance(item, dict):
                errors.append(f"artifacts[{index}] must be an object")
                continue
            for key in ("path", "sha256", "size"):
                if key not in item:
                    errors.append(f"artifacts[{index}] missing field: {key}")
    return errors


def create_or_refresh_manifest(
    manifest_path: Path,
    run_id: str,
    workflow: str,
    query: str,
    repo_dir: str,
    base_ref: str,
) -> Dict[str, Any]:
    repo_state = collect_repo_state(repo_dir, base_ref)
    query_hash = sha256_text(query)
    timestamp = now_iso()

    if manifest_path.exists():
        payload = read_json_object(manifest_path)
        errors = validate_run_manifest(payload)
        if errors:
            raise ManifestError("Existing run manifest is invalid: " + "; ".join(errors))
        identity_checks = {
            "run_id": (payload.get("run_id"), run_id),
            "workflow": (payload.get("workflow"), workflow),
            "query_sha256": (payload.get("query_sha256"), query_hash),
            "repo.path": ((payload.get("repo") or {}).get("path"), repo_state["path"]),
            "repo.base_ref": ((payload.get("repo") or {}).get("base_ref"), base_ref),
            "repo.base_sha": ((payload.get("repo") or {}).get("base_sha"), repo_state["base_sha"]),
        }
        conflicts = [f"{key}: existing={old!r}, requested={new!r}" for key, (old, new) in identity_checks.items() if old != new]
        if conflicts:
            raise ManifestError("Run identity conflict: " + "; ".join(conflicts))
        checkpoints = payload.setdefault("repo_checkpoints", [])
        previous_state = (payload.get("repo") or {}).get("state_sha256")
        if previous_state != repo_state["state_sha256"]:
            checkpoints.append({"captured_at": timestamp, "previous_state_sha256": previous_state, "repo": payload.get("repo")})
        payload["repo"] = repo_state
        payload["updated_at"] = timestamp
    else:
        payload = {
            "schema_version": RUN_SCHEMA_VERSION,
            "run_id": run_id,
            "workflow": workflow,
            "query": query,
            "query_sha256": query_hash,
            "created_at": timestamp,
            "updated_at": timestamp,
            "repo": repo_state,
            "repo_checkpoints": [],
            "generator": {"name": "run_manifest.py", "version": VERSION},
        }

    errors = validate_run_manifest(payload)
    if errors:
        raise ManifestError("Run manifest validation failed: " + "; ".join(errors))
    atomic_write_json(manifest_path, payload)
    return payload


def iter_artifact_files(run_dir: Path) -> Iterable[Path]:
    for path in sorted(run_dir.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        rel = path.relative_to(run_dir)
        if rel.parts and rel.parts[0] == "releases":
            continue
        if path.name in INVENTORY_EXCLUDED_NAMES or path.name.endswith(".tmp"):
            continue
        yield path


def create_inventory(run_dir: Path, manifest_path: Path, inventory_path: Path) -> Dict[str, Any]:
    manifest = read_json_object(manifest_path)
    errors = validate_run_manifest(manifest)
    if errors:
        raise ManifestError("Run manifest validation failed: " + "; ".join(errors))

    artifacts: List[Dict[str, Any]] = []
    for path in iter_artifact_files(run_dir):
        rel = path.relative_to(run_dir).as_posix()
        artifacts.append({"path": rel, "sha256": sha256_file(path), "size": path.stat().st_size})

    payload = {
        "schema_version": INVENTORY_SCHEMA_VERSION,
        "run_id": manifest["run_id"],
        "generated_at": now_iso(),
        "repo_state": manifest["repo"],
        "artifact_count": len(artifacts),
        "artifacts": artifacts,
        "generator": {"name": "run_manifest.py", "version": VERSION},
    }
    errors = validate_inventory(payload)
    if errors:
        raise ManifestError("Artifact inventory validation failed: " + "; ".join(errors))
    atomic_write_json(inventory_path, payload)
    return payload


def verify_lineage(
    run_dir: Path,
    manifest_path: Path,
    inventory_path: Path,
    repo_dir: str = "",
    base_ref: str = "",
) -> Dict[str, Any]:
    findings: List[Dict[str, str]] = []
    try:
        manifest = read_json_object(manifest_path)
        errors = validate_run_manifest(manifest)
        for error in errors:
            findings.append({"severity": "failure", "code": "LINEAGE-MANIFEST-INVALID", "detail": error})
    except ManifestError as exc:
        return {"status": "failure", "findings": [{"severity": "failure", "code": "LINEAGE-MANIFEST-MISSING", "detail": str(exc)}]}

    try:
        inventory = read_json_object(inventory_path)
        errors = validate_inventory(inventory)
        for error in errors:
            findings.append({"severity": "failure", "code": "LINEAGE-INVENTORY-INVALID", "detail": error})
    except ManifestError as exc:
        return {"status": "failure", "findings": findings + [{"severity": "failure", "code": "LINEAGE-INVENTORY-MISSING", "detail": str(exc)}]}

    if inventory.get("run_id") != manifest.get("run_id"):
        findings.append({"severity": "failure", "code": "LINEAGE-RUN-ID-MISMATCH", "detail": f"manifest={manifest.get('run_id')}, inventory={inventory.get('run_id')}"})

    expected_paths = set()
    for item in inventory.get("artifacts") or []:
        rel = str(item.get("path") or "")
        expected_paths.add(rel)
        path = run_dir / rel
        if not path.is_file():
            findings.append({"severity": "failure", "code": "LINEAGE-ARTIFACT-MISSING", "detail": rel})
            continue
        actual_hash = sha256_file(path)
        if actual_hash != item.get("sha256"):
            findings.append({"severity": "failure", "code": "LINEAGE-ARTIFACT-HASH-MISMATCH", "detail": rel})

    current_paths = {path.relative_to(run_dir).as_posix() for path in iter_artifact_files(run_dir)}
    for rel in sorted(current_paths - expected_paths):
        findings.append({"severity": "failure", "code": "LINEAGE-ARTIFACT-UNTRACKED", "detail": rel})

    effective_repo = repo_dir or str((manifest.get("repo") or {}).get("path") or "")
    effective_base = base_ref or str((manifest.get("repo") or {}).get("base_ref") or "")
    try:
        current_repo = collect_repo_state(effective_repo, effective_base)
        inventory_repo = inventory.get("repo_state") or {}
        if current_repo.get("state_sha256") != inventory_repo.get("state_sha256"):
            findings.append({
                "severity": "failure",
                "code": "LINEAGE-REPO-STATE-MISMATCH",
                "detail": f"inventory={inventory_repo.get('state_sha256')}, current={current_repo.get('state_sha256')}",
            })
    except ManifestError as exc:
        findings.append({"severity": "failure", "code": "LINEAGE-REPO-INVALID", "detail": str(exc)})

    failures = sum(1 for item in findings if item["severity"] == "failure")
    return {
        "status": "failure" if failures else "pass",
        "run_id": manifest.get("run_id"),
        "artifact_count": len(inventory.get("artifacts") or []),
        "findings": findings,
    }


def write_changed_files(repo_dir: str, base_ref: str, output: Path) -> Dict[str, Any]:
    state = collect_repo_state(repo_dir, base_ref)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(f"{path}\n" for path in state["changed_files"]["all"]), encoding="utf-8")
    return state


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manage isolated CirroData workflow run manifests and artifact lineage.")
    parser.add_argument("--print-version", action="store_true")
    sub = parser.add_subparsers(dest="command")

    init = sub.add_parser("init", help="Create or refresh run-manifest.json.")
    init.add_argument("--run-dir", required=True)
    init.add_argument("--manifest", default="")
    init.add_argument("--run-id", required=True)
    init.add_argument("--workflow", required=True)
    init.add_argument("--query", default="")
    init.add_argument("--repo-dir", required=True)
    init.add_argument("--base-ref", required=True)

    snapshot = sub.add_parser("snapshot", help="Hash current workflow artifacts.")
    snapshot.add_argument("--run-dir", required=True)
    snapshot.add_argument("--manifest", default="")
    snapshot.add_argument("--inventory", default="")

    verify = sub.add_parser("verify", help="Verify manifest identity, repo state, and artifact hashes.")
    verify.add_argument("--run-dir", required=True)
    verify.add_argument("--manifest", default="")
    verify.add_argument("--inventory", default="")
    verify.add_argument("--repo-dir", default="")
    verify.add_argument("--base-ref", default="")

    changed = sub.add_parser("changed-files", help="Write committed, staged, unstaged, and untracked changed files.")
    changed.add_argument("--repo-dir", required=True)
    changed.add_argument("--base-ref", required=True)
    changed.add_argument("--output", required=True)
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    if not args.command:
        print("ERROR: a command is required", file=sys.stderr)
        return 2
    try:
        if args.command == "init":
            run_dir = Path(args.run_dir).expanduser().resolve()
            manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else run_dir / "run-manifest.json"
            payload = create_or_refresh_manifest(manifest_path, args.run_id, args.workflow, args.query, args.repo_dir, args.base_ref)
            print(f"Run manifest: {manifest_path}")
            print(f"Run ID: {payload['run_id']}")
            print(f"Changed files: {len(payload['repo']['changed_files']['all'])}")
        elif args.command == "snapshot":
            run_dir = Path(args.run_dir).expanduser().resolve()
            manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else run_dir / "run-manifest.json"
            inventory_path = Path(args.inventory).expanduser().resolve() if args.inventory else run_dir / "artifact-inventory.json"
            payload = create_inventory(run_dir, manifest_path, inventory_path)
            print(f"Artifact inventory: {inventory_path}")
            print(f"Artifacts: {payload['artifact_count']}")
        elif args.command == "verify":
            run_dir = Path(args.run_dir).expanduser().resolve()
            manifest_path = Path(args.manifest).expanduser().resolve() if args.manifest else run_dir / "run-manifest.json"
            inventory_path = Path(args.inventory).expanduser().resolve() if args.inventory else run_dir / "artifact-inventory.json"
            payload = verify_lineage(run_dir, manifest_path, inventory_path, args.repo_dir, args.base_ref)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 1 if payload["status"] == "failure" else 0
        elif args.command == "changed-files":
            state = write_changed_files(args.repo_dir, args.base_ref, Path(args.output).expanduser().resolve())
            print(f"Changed files: {len(state['changed_files']['all'])}")
            print(f"Output: {Path(args.output).expanduser().resolve()}")
    except ManifestError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
