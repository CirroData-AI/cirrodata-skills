#!/usr/bin/env python3
"""Plan and optionally create a Git commit constrained by a verified patch report."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file, validate_artifact_lineage
    from scripts.run_manifest import collect_repo_state, create_or_refresh_manifest
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file, validate_artifact_lineage  # type: ignore
    from run_manifest import collect_repo_state, create_or_refresh_manifest  # type: ignore


VERSION = "2026-08-05-v1.2-issue-verified-only"
SCHEMA_VERSION = "cirrodata.commit-plan/v1"


class CommitPlanError(RuntimeError):
    pass


def read_object(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise CommitPlanError(f"JSON root must be an object: {path}")
    return value


def git(repo: Path, args: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(["git", "-C", str(repo), *args], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if check and proc.returncode != 0:
        raise CommitPlanError(proc.stderr.strip() or proc.stdout.strip() or f"git {' '.join(args)} failed")
    return proc


def status_paths(repo: Path) -> List[str]:
    raw = git(repo, ["status", "--porcelain=v1", "-z", "--untracked-files=normal"]).stdout
    paths: List[str] = []
    records = raw.split("\0")
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        status = record[:2]
        path = record[3:]
        if status[0] in {"R", "C"} or status[1] in {"R", "C"}:
            if index < len(records):
                index += 1
            raise CommitPlanError("renamed/copied working-tree paths are not supported")
        if path and path not in paths:
            paths.append(path.rstrip("/"))
    return paths


def default_message(verification: Dict[str, Any]) -> str:
    paths = [str(item.get("path") or "") for item in verification.get("file_snapshots") or [] if isinstance(item, dict)]
    if any("/functions/" in path or "function_" in path for path in paths):
        return "[fix](function) apply verified function correction"
    if any("/nereids/" in path for path in paths):
        return "[fix](nereids) apply verified planner correction"
    return "fix: apply verified patch"


def approval_token(verification_sha: str, repo_state_sha: str, message: str) -> str:
    return hashlib.sha256(f"{verification_sha}\n{repo_state_sha}\n{message}\n".encode("utf-8")).hexdigest()


def build_plan(repo: Path, verification: Dict[str, Any], verification_path: Path, message: str) -> Dict[str, Any]:
    snapshots = verification.get("file_snapshots") if isinstance(verification.get("file_snapshots"), list) else []
    allowed_paths = [str(item.get("path") or "") for item in snapshots if isinstance(item, dict) and item.get("path")]
    expected_hashes = {str(item.get("path")): str(item.get("sha256") or "") for item in snapshots if isinstance(item, dict)}
    changed = status_paths(repo)
    unrelated = [path for path in changed if path not in allowed_paths]
    missing_changes = [path for path in allowed_paths if path not in changed]
    hash_mismatches: List[str] = []
    for path in allowed_paths:
        target = repo / path
        if not target.is_file() or target.is_symlink() or sha256_file(target) != expected_hashes.get(path):
            hash_mismatches.append(path)
    base_ref = str((verification.get("repository") or {}).get("base_ref") or "")
    verified_repo = Path(str((verification.get("repository") or {}).get("path") or "")).expanduser().resolve()
    blockers: List[str] = []
    decision = verification.get("decision") or {}
    if (
        verification.get("status") != "issue_verified"
        or not decision.get("patch_verified")
        or not decision.get("issue_reproduction_verified")
        or not decision.get("commit_allowed")
    ):
        blockers.append(f"verification status is not issue_verified: {verification.get('status')}")
    if not base_ref:
        blockers.append("verification repository.base_ref is missing")
    if verified_repo != repo.resolve():
        blockers.append(f"verification repository mismatch: expected={verified_repo}, actual={repo.resolve()}")
    if not allowed_paths:
        blockers.append("verification contains no file snapshots")
    if unrelated:
        blockers.append("unrelated working-tree changes: " + ", ".join(unrelated))
    if missing_changes:
        blockers.append("verified paths are not pending changes: " + ", ".join(missing_changes))
    if hash_mismatches:
        blockers.append("verified file hash mismatch: " + ", ".join(hash_mismatches))
    if not message.strip():
        blockers.append("commit message is empty")
    repo_state = collect_repo_state(str(repo), base_ref) if base_ref else {"state_sha256": ""}
    status = "ready" if not blockers else "blocked"
    token = (
        approval_token(sha256_file(verification_path), str(repo_state.get("state_sha256") or ""), message)
        if status == "ready"
        else ""
    )
    return {
        "planner_version": VERSION,
        "status": status,
        "repository": {"path": str(repo), "base_ref": base_ref, "state_sha256": repo_state.get("state_sha256", "")},
        "verification": {"path": str(verification_path), "sha256": sha256_file(verification_path), "status": verification.get("status")},
        "allowed_paths": allowed_paths,
        "working_tree_paths": changed,
        "unrelated_paths": unrelated,
        "missing_changes": missing_changes,
        "hash_mismatches": hash_mismatches,
        "commit": {"message": message, "sha": ""},
        "approval": {"required": status == "ready", "expected_token": token, "provided": False, "matched": False},
        "blockers": blockers,
        "inputs": {},
    }


def render_markdown(plan: Dict[str, Any]) -> str:
    token = str(plan["approval"].get("expected_token") or "not issued")
    lines = ["# Verified Patch Commit Plan", "", f"- Status: `{plan['status']}`", f"- Message: `{plan['commit']['message']}`", f"- Approval token: `{token}`", "", "## Allowed Paths", ""]
    lines.extend(f"- `{path}`" for path in plan["allowed_paths"])
    if plan["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in plan["blockers"]]
    lines.append("")
    return "\n".join(lines)


def execute_plan(repo: Path, plan: Dict[str, Any], provided_token: str) -> Dict[str, str]:
    if plan.get("status") != "ready":
        raise CommitPlanError("commit plan is blocked")
    expected_token = str((plan.get("approval") or {}).get("expected_token") or "")
    if not provided_token or provided_token != expected_token:
        raise CommitPlanError("approval token is missing or does not match the reviewed plan")
    allowed_paths = [str(path) for path in plan.get("allowed_paths") or []]
    git(repo, ["add", "--", *allowed_paths])
    staged = [line for line in git(repo, ["diff", "--cached", "--name-only"]).stdout.splitlines() if line]
    if set(staged) != set(allowed_paths):
        git(repo, ["restore", "--staged", "--", *allowed_paths], check=False)
        raise CommitPlanError(f"staged paths differ from verified paths: {staged}")
    committed = git(repo, ["commit", "-m", str((plan.get("commit") or {}).get("message") or "")])
    return {"sha": git(repo, ["rev-parse", "HEAD"]).stdout.strip(), "output": committed.stdout.strip()[-2000:]}


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plan or execute a commit constrained by patch-verification-report.json.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--verification-report", default=".skill-runs/patch-verification/patch-verification-report.json")
    parser.add_argument("--commit-message", default="")
    parser.add_argument("--output-dir", default=".skill-runs/commit-plan")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--approval-token", default="")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "commit-plan.json"
    output_md = output_dir / "commit-plan.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    plan: Dict[str, Any] = {}
    try:
        repo = Path(args.repo_dir).expanduser().resolve()
        verification_path = Path(args.verification_report).expanduser().resolve()
        verification = read_object(verification_path)
        lineage_errors = validate_artifact_lineage(verification.get("artifact_metadata"))
        if lineage_errors:
            raise CommitPlanError("verification lineage invalid: " + "; ".join(lineage_errors))
        message = args.commit_message.strip() or default_message(verification)
        plan = build_plan(repo, verification, verification_path, message)
        plan["inputs"] = {"verification_report": str(verification_path)}
        expected_token = str(plan["approval"].get("expected_token") or "")
        plan["approval"].update({
            "provided": bool(args.approval_token),
            "matched": bool(expected_token) and args.approval_token == expected_token,
        })
        if args.execute:
            result = execute_plan(repo, plan, args.approval_token)
            plan["status"] = "committed"
            plan["commit"].update(result)
            metadata = verification.get("artifact_metadata") if isinstance(verification.get("artifact_metadata"), dict) else {}
            run_manifest_path = Path(str(metadata.get("run_manifest") or "")).expanduser().resolve()
            run_manifest = read_object(run_manifest_path)
            create_or_refresh_manifest(
                run_manifest_path,
                str(run_manifest.get("run_id") or ""),
                str(run_manifest.get("workflow") or ""),
                str(run_manifest.get("query") or ""),
                str(repo),
                str(plan["repository"]["base_ref"]),
            )
    except Exception as exc:
        if plan:
            plan["status"] = "failed" if args.execute else "blocked"
            plan.setdefault("blockers", []).append(str(exc))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    plan = attach_artifact_metadata(
        plan,
        schema_version=SCHEMA_VERSION,
        artifact_type="commit_plan",
        producer_name="commit_planner.py",
        producer_version=VERSION,
        output_path=output_json,
        parent_paths=[args.verification_report],
    )
    atomic_write_json(output_json, plan)
    atomic_write_text(output_md, render_markdown(plan))
    print(f"Commit plan status: {plan['status']}")
    if plan.get("approval", {}).get("expected_token"):
        print(f"Approval token: {plan['approval']['expected_token']}")
    else:
        print("Approval token: not issued")
    print(f"Commit plan written to: {output_json}")
    return 0 if plan["status"] in {"ready", "committed"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
