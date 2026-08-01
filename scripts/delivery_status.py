#!/usr/bin/env python3
"""Close a verified run with an explicit, local-first delivery disposition."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file  # type: ignore


VERSION = "2026-08-01-v1-local-first-delivery"
SCHEMA_VERSION = "cirrodata.delivery-status/v1"
DELIVERY_STATES = {"committed_local", "pushed_fork", "submitted_upstream"}


class DeliveryStatusError(RuntimeError):
    pass


def read_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DeliveryStatusError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise DeliveryStatusError(f"JSON root must be an object: {path}")
    return value


def git(repo: Path, args: Sequence[str]) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise DeliveryStatusError(proc.stderr.strip() or proc.stdout.strip() or f"git {' '.join(args)} failed")
    return proc.stdout.strip()


def build_report(
    repo: Path,
    commit_plan: Dict[str, Any],
    commit_plan_path: Path,
    *,
    delivery_state: str,
    remote_url: str = "",
    remote_ref: str = "",
    pull_request_url: str = "",
    external_delivery_confirmed: bool = False,
    upstream_submission_authorized: bool = False,
) -> Dict[str, Any]:
    blockers: List[str] = []
    checks: List[Dict[str, Any]] = []
    if delivery_state not in DELIVERY_STATES:
        blockers.append(f"unsupported delivery state: {delivery_state}")
    if commit_plan.get("status") != "committed":
        blockers.append(f"commit plan status is not committed: {commit_plan.get('status')}")
    plan_repo = Path(str((commit_plan.get("repository") or {}).get("path") or "")).expanduser().resolve()
    if plan_repo != repo.resolve():
        blockers.append(f"commit plan repository mismatch: expected={plan_repo}, actual={repo.resolve()}")
    commit = commit_plan.get("commit") if isinstance(commit_plan.get("commit"), dict) else {}
    commit_sha = str(commit.get("sha") or "")
    commit_exists = False
    actual_paths: List[str] = []
    if commit_sha:
        try:
            git(repo, ["cat-file", "-e", f"{commit_sha}^{{commit}}"])
            commit_exists = True
            actual_paths = [line for line in git(repo, ["diff-tree", "--no-commit-id", "--name-only", "-r", commit_sha]).splitlines() if line]
        except DeliveryStatusError:
            commit_exists = False
    if not commit_exists:
        blockers.append("committed SHA is not present in the local repository")
    allowed_paths = [str(path) for path in commit_plan.get("allowed_paths") or []]
    paths_match = set(actual_paths) == set(allowed_paths) if commit_exists else False
    if not paths_match:
        blockers.append(f"commit paths differ from verified paths: commit={actual_paths}, verified={allowed_paths}")
    checks.extend([
        {"name": "commit_exists_local", "status": "pass" if commit_exists else "fail", "detail": commit_sha},
        {"name": "commit_paths_verified", "status": "pass" if paths_match else "fail", "detail": f"commit={actual_paths}, verified={allowed_paths}"},
    ])

    if delivery_state in {"pushed_fork", "submitted_upstream"}:
        if not external_delivery_confirmed:
            blockers.append("external delivery state requires explicit confirmation")
        if not remote_url or not remote_ref:
            blockers.append("external delivery state requires remote_url and remote_ref")
    if delivery_state == "submitted_upstream":
        if not upstream_submission_authorized:
            blockers.append("upstream submission requires separate human authorization")
        if not pull_request_url:
            blockers.append("submitted_upstream requires pull_request_url")
    elif upstream_submission_authorized or pull_request_url:
        blockers.append("upstream submission fields are only valid for submitted_upstream")

    metadata = commit_plan.get("artifact_metadata") if isinstance(commit_plan.get("artifact_metadata"), dict) else {}
    return {
        "delivery_version": VERSION,
        "status": "closed" if not blockers else "blocked",
        "run_id": str(metadata.get("run_id") or ""),
        "repository": {"path": str(repo.resolve()), "base_ref": str((commit_plan.get("repository") or {}).get("base_ref") or "")},
        "verification": dict(commit_plan.get("verification") or {}),
        "commit": {"sha": commit_sha, "message": str(commit.get("message") or ""), "verified_paths": allowed_paths, "actual_paths": actual_paths},
        "delivery": {
            "state": delivery_state,
            "default_stop": "committed_local",
            "remote_url": remote_url,
            "remote_ref": remote_ref,
            "pull_request_url": pull_request_url,
            "external_delivery_confirmed": external_delivery_confirmed,
            "upstream_submission_authorized": upstream_submission_authorized,
            "submitted_to_upstream": delivery_state == "submitted_upstream",
        },
        "policy": {
            "local_commit_is_default_terminal_state": True,
            "push_requires_separate_human_action": True,
            "upstream_submission_requires_separate_authorization": True,
        },
        "checks": checks,
        "blockers": blockers,
        "inputs": {"commit_plan": str(commit_plan_path), "commit_plan_sha256": sha256_file(commit_plan_path)},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    delivery = report["delivery"]
    lines = [
        "# Run Delivery Status",
        "",
        f"- Status: `{report['status']}`",
        f"- Delivery state: `{delivery['state']}`",
        f"- Commit: `{report['commit']['sha']}`",
        f"- Submitted upstream: `{delivery['submitted_to_upstream']}`",
        "",
        "## Policy",
        "",
        "- The default terminal state is a verified local commit.",
        "- Push and upstream submission are separate human-authorized actions.",
    ]
    if report["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in report["blockers"]]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Record the delivery disposition of a verified local commit.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--commit-plan", default="")
    parser.add_argument("--delivery-state", choices=sorted(DELIVERY_STATES), default="committed_local")
    parser.add_argument("--remote-url", default="")
    parser.add_argument("--remote-ref", default="")
    parser.add_argument("--pull-request-url", default="")
    parser.add_argument("--external-delivery-confirmed", action="store_true")
    parser.add_argument("--upstream-submission-authorized", action="store_true")
    parser.add_argument("--output-dir", default=".skill-runs/delivery-status")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "delivery-status.json"
    output_md = output_dir / "delivery-status.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    try:
        repo = Path(args.repo_dir).expanduser().resolve()
        commit_plan_path = Path(args.commit_plan).expanduser().resolve()
        if not commit_plan_path.is_file():
            raise DeliveryStatusError(f"commit plan not found: {commit_plan_path}")
        report = build_report(
            repo,
            read_object(commit_plan_path),
            commit_plan_path,
            delivery_state=args.delivery_state,
            remote_url=args.remote_url,
            remote_ref=args.remote_ref,
            pull_request_url=args.pull_request_url,
            external_delivery_confirmed=args.external_delivery_confirmed,
            upstream_submission_authorized=args.upstream_submission_authorized,
        )
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="delivery_status",
            producer_name="delivery_status.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=[str(commit_plan_path)],
        )
        atomic_write_json(output_json, report)
        atomic_write_text(output_md, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Delivery status: {report['status']} ({report['delivery']['state']})")
    print(f"Delivery report: {output_json}")
    return 0 if report["status"] == "closed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
