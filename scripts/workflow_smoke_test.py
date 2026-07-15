#!/usr/bin/env python3
"""
Smoke-test the CirroData Agent workflow control-plane artifacts.

This script does not run Doris/CirroData builds or regression tests. It validates
that the latest .skill-runs artifacts are present, parseable, and mutually
consistent enough to trust the workflow state machine.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from scripts.run_manifest import verify_lineage
except ImportError:  # Direct `python scripts/workflow_smoke_test.py` execution.
    from run_manifest import verify_lineage  # type: ignore

VERSION = "2026-07-15-v1.2-run-lineage-validation"

KNOWN_LOOP_STATUSES = {
    "ready_for_human_or_agent_patch",
    "validation_incomplete_no_regression_candidates",
    "validation_incomplete_no_changed_files",
    "validation_failed_needs_analysis",
    "blocked_no_patch_permission",
    "blocked_missing_evidence",
    "blocked_no_allowed_files",
    "blocked_file_scope_conflict",
}


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return None, "JSON root is not an object"
        return data, None
    except Exception as exc:
        return None, str(exc)


def read_text(path: Path, limit: int = 200_000) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        if len(text) > limit:
            return text[:limit] + "\n... [truncated]"
        return text
    except Exception:
        return ""


def inspect_git_repo(repo_dir: Optional[str], base_ref: Optional[str]) -> Dict[str, Any]:
    """Validate repository inputs before interpreting an empty diff.

    Missing repositories, non-Git directories, invalid base refs, and Git failures
    must not be reported as "no changed files" because each has a different
    operational meaning for post-patch validation.
    """
    result: Dict[str, Any] = {
        "status": "not_requested",
        "repo_dir": repo_dir or "",
        "base_ref": base_ref or "",
        "changed_files": [],
        "detail": "",
    }
    if not repo_dir and not base_ref:
        return result
    if not repo_dir:
        result.update(status="repo_dir_missing", detail="--repo-dir is required when --base-ref is provided")
        return result
    if not base_ref:
        result.update(status="base_ref_missing", detail="--base-ref is required when --repo-dir is provided")
        return result

    repo = Path(repo_dir).expanduser().resolve()
    result["repo_dir"] = str(repo)
    if not repo.exists() or not repo.is_dir():
        result.update(status="repo_missing", detail=f"Repository directory does not exist: {repo}")
        return result

    try:
        probe = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=str(repo),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            detail = probe.stderr.strip() or f"Not a Git work tree: {repo}"
            result.update(status="not_git_repo", detail=detail)
            return result

        ref_probe = subprocess.run(
            ["git", "rev-parse", "--verify", f"{base_ref}^{{commit}}"],
            cwd=str(repo),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if ref_probe.returncode != 0:
            detail = ref_probe.stderr.strip() or f"Base ref cannot be resolved: {base_ref}"
            result.update(status="base_ref_invalid", detail=detail)
            return result

        proc = subprocess.run(
            ["git", "diff", "--name-only", f"{base_ref}...HEAD"],
            cwd=str(repo),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            detail = proc.stderr.strip() or "git diff failed"
            result.update(status="diff_failed", detail=detail)
            return result
        changed_files = [x.strip() for x in proc.stdout.splitlines() if x.strip()]
        result.update(status="ok", changed_files=changed_files, detail=f"changed_files={len(changed_files)}")
        return result
    except Exception as exc:
        result.update(status="git_error", detail=f"{type(exc).__name__}: {exc}")
        return result


def finding(severity: str, code: str, title: str, detail: str, recommendation: str = "") -> Dict[str, Any]:
    return {
        "severity": severity,
        "code": code,
        "title": title,
        "detail": detail,
        "recommendation": recommendation,
    }


def file_check(findings: List[Dict[str, Any]], code: str, path: Path, required: bool, label: str) -> bool:
    if path.exists():
        findings.append(finding("pass", code, f"{label} exists", str(path)))
        return True
    sev = "failure" if required else "warning"
    findings.append(finding(
        sev,
        code,
        f"{label} missing",
        str(path),
        "Run the corresponding workflow step or check RUN_DIR/RELEASE_ID paths.",
    ))
    return False


def selected_test_count(plan: Dict[str, Any]) -> int:
    selected = plan.get("selected_tests") if isinstance(plan.get("selected_tests"), dict) else {}
    return sum(len(selected.get(tier) or []) for tier in ("fast", "medium", "heavy"))


def summarize_test_execution(report: Dict[str, Any]) -> Dict[str, Any]:
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    return {
        "status": summary.get("status"),
        "total_executed": int(summary.get("total_executed") or 0),
        "passed": int(summary.get("passed") or 0),
        "failed": int(summary.get("failed") or 0),
        "timeout": int(summary.get("timeout") or 0),
        "missing_command": int(summary.get("missing_command") or 0),
        "dry_run": bool(report.get("dry_run")),
    }


def get_patch_permission(plan: Dict[str, Any]) -> Dict[str, Any]:
    pp = plan.get("patch_permission")
    if isinstance(pp, dict):
        return pp
    return {}


def get_loop_status(loop_state: Dict[str, Any]) -> str:
    for key in ("status", "loop_status", "state"):
        value = loop_state.get(key)
        if isinstance(value, str) and value:
            return value
    # Some older versions nested status under decision.
    decision = loop_state.get("decision")
    if isinstance(decision, dict):
        value = decision.get("status")
        if isinstance(value, str):
            return value
    return "unknown"


def analyze(args: argparse.Namespace) -> Dict[str, Any]:
    run_dir = Path(args.run_dir).expanduser().resolve()
    paths = {
        "run_manifest": run_dir / "run-manifest.json",
        "artifact_inventory": run_dir / "artifact-inventory.json",
        "evidence": run_dir / "evidence.yaml",
        "post_patch_evidence": run_dir / "post-patch-evidence.yaml",
        "patch_plan_json": run_dir / "patch-plan.json",
        "context_pack_json": run_dir / "context-pack" / "context-pack.json",
        "patch_edit_manifest": run_dir / "patch-apply" / "patch-edit-manifest.json",
        "selected_tests_json": run_dir / "selected-tests.json",
        "test_execution_json": run_dir / "test-runs" / "test-execution-report.json",
        "pr_check_report": run_dir / "pr-check-report.md",
        "failure_analysis_json": run_dir / "failure-analysis.json",
        "loop_state_json": run_dir / "agent-patch-loop" / "loop-state.json",
        "case_card_md": run_dir / "case-card.md",
        "case_card_yaml": run_dir / "case-card.yaml",
        "post_patch_regression_json": run_dir / "post-patch-evidence-candidates" / "regression-batch-execution-report.json",
        "workflow_acceptance_md": run_dir / "releases" / str(args.release_id) / "workflow-acceptance.md" if args.release_id else Path(""),
    }

    findings: List[Dict[str, Any]] = []
    lineage_requested = bool(getattr(args, "require_lineage", False) or paths["run_manifest"].exists() or paths["artifact_inventory"].exists())
    if lineage_requested:
        manifest_exists = file_check(findings, "SMOKE-LINEAGE-001", paths["run_manifest"], True, "run-manifest.json")
        inventory_exists = file_check(findings, "SMOKE-LINEAGE-002", paths["artifact_inventory"], True, "artifact-inventory.json")
        if manifest_exists and inventory_exists:
            lineage = verify_lineage(run_dir, paths["run_manifest"], paths["artifact_inventory"], args.repo_dir, args.base_ref)
            if lineage.get("status") == "pass":
                findings.append(finding("pass", "SMOKE-LINEAGE-003", "Artifact lineage verified", f"run_id={lineage.get('run_id')}, artifacts={lineage.get('artifact_count')}"))
            else:
                for item in lineage.get("findings") or []:
                    findings.append(finding(
                        "failure",
                        str(item.get("code") or "SMOKE-LINEAGE-FAILURE"),
                        "Artifact lineage verification failed",
                        str(item.get("detail") or "unknown lineage failure"),
                        "Regenerate the artifact inventory only after all workflow artifacts are finalized.",
                    ))
    file_check(findings, "SMOKE-FILE-001", paths["evidence"], True, "gate evidence.yaml")
    file_check(findings, "SMOKE-FILE-002", paths["patch_plan_json"], True, "patch-plan.json")
    file_check(findings, "SMOKE-FILE-003", paths["selected_tests_json"], True, "selected-tests.json")
    file_check(findings, "SMOKE-FILE-004", paths["test_execution_json"], True, "test-execution-report.json")
    file_check(findings, "SMOKE-FILE-005", paths["failure_analysis_json"], True, "failure-analysis.json")
    file_check(findings, "SMOKE-FILE-006", paths["loop_state_json"], True, "agent loop-state.json")
    file_check(findings, "SMOKE-FILE-007", paths["context_pack_json"], False, "context-pack.json")
    file_check(findings, "SMOKE-FILE-008", paths["patch_edit_manifest"], False, "patch-edit-manifest.json")
    file_check(findings, "SMOKE-FILE-009", paths["post_patch_evidence"], False, "post-patch-evidence.yaml")
    file_check(findings, "SMOKE-FILE-010", paths["post_patch_regression_json"], False, "post-patch regression report JSON")
    file_check(findings, "SMOKE-FILE-011", paths["case_card_md"], False, "case-card.md")
    file_check(findings, "SMOKE-FILE-012", paths["case_card_yaml"], False, "case-card.yaml")
    if args.release_id:
        file_check(findings, "SMOKE-FILE-013", paths["workflow_acceptance_md"], False, "workflow acceptance record")

    loaded: Dict[str, Dict[str, Any]] = {}
    for key in ("patch_plan_json", "selected_tests_json", "test_execution_json", "failure_analysis_json", "loop_state_json", "post_patch_regression_json", "patch_edit_manifest", "context_pack_json"):
        path = paths[key]
        if not path.exists():
            continue
        data, err = read_json(path)
        if err:
            findings.append(finding("failure", "SMOKE-JSON-001", f"Cannot parse {path.name}", f"{path}: {err}"))
        elif data is not None:
            loaded[key] = data
            findings.append(finding("pass", "SMOKE-JSON-002", f"Parsed {path.name}", str(path)))

    selected_count = None
    if "selected_tests_json" in loaded:
        selected_count = selected_test_count(loaded["selected_tests_json"])
        if selected_count > 0:
            findings.append(finding("pass", "SMOKE-TEST-001", "Selected tests are available", f"selected_count={selected_count}"))
        else:
            findings.append(finding("warning", "SMOKE-TEST-001", "No selected tests", "selected-tests.json has no fast/medium/heavy candidates."))

    test_summary: Dict[str, Any] = {}
    if "test_execution_json" in loaded:
        test_summary = summarize_test_execution(loaded["test_execution_json"])
        if test_summary["dry_run"]:
            findings.append(finding("warning", "SMOKE-TEST-002", "Selected tests were dry-run only", json.dumps(test_summary, ensure_ascii=False)))
        elif test_summary["failed"] or test_summary["timeout"] or test_summary["missing_command"] or test_summary["status"] == "failed":
            findings.append(finding("failure", "SMOKE-TEST-002", "Selected test execution failed", json.dumps(test_summary, ensure_ascii=False)))
        elif test_summary["total_executed"] > 0 and test_summary["status"] == "passed":
            findings.append(finding("pass", "SMOKE-TEST-002", "Selected tests passed", json.dumps(test_summary, ensure_ascii=False)))
        else:
            findings.append(finding("warning", "SMOKE-TEST-002", "Selected test execution incomplete", json.dumps(test_summary, ensure_ascii=False)))

    patch_permission: Dict[str, Any] = {}
    if "patch_plan_json" in loaded:
        patch_plan = loaded["patch_plan_json"]
        patch_permission = get_patch_permission(patch_plan)
        status = patch_permission.get("status") or patch_plan.get("patch_permission_status") or "unknown"
        phase = patch_permission.get("patch_phase") or patch_plan.get("patch_phase") or "unknown"
        if status in {"patch_allowed", "investigation_only", "blocked"} or str(status).startswith("patch_"):
            findings.append(finding("pass", "SMOKE-PATCH-001", "Patch permission parsed", f"status={status}, phase={phase}"))
        else:
            findings.append(finding("warning", "SMOKE-PATCH-001", "Patch permission status is unknown", f"status={status}, phase={phase}"))

    failure_status = "unknown"
    failure_category = "unknown"
    if "failure_analysis_json" in loaded:
        fa = loaded["failure_analysis_json"]
        failure_status = str(fa.get("overall_status") or "unknown")
        failure_category = str(fa.get("dominant_category") or "unknown")
        if failure_status in {"pass", "passed", "ok", "success", "clean"}:
            findings.append(finding("pass", "SMOKE-FAILURE-001", "Failure analysis is clean", f"overall_status={failure_status}, dominant_category={failure_category}"))
        elif failure_status == "warning" and failure_category == "validation incomplete":
            findings.append(finding("warning", "SMOKE-FAILURE-001", "Failure analysis reports validation incomplete", "This is acceptable for workflow-control-plane smoke tests but not full patch validation."))
        elif failure_status in {"failure", "blocked", "failed"}:
            findings.append(finding("failure", "SMOKE-FAILURE-001", "Failure analysis reports failure", f"overall_status={failure_status}, dominant_category={failure_category}"))
        else:
            findings.append(finding("warning", "SMOKE-FAILURE-001", "Failure analysis status is unknown", f"overall_status={failure_status}, dominant_category={failure_category}"))

    loop_status = "unknown"
    if "loop_state_json" in loaded:
        loop_status = get_loop_status(loaded["loop_state_json"])
        if loop_status in KNOWN_LOOP_STATUSES:
            sev = "warning" if loop_status.startswith("validation_incomplete") else "pass"
            if loop_status.startswith("validation_failed") or loop_status.startswith("blocked"):
                sev = "warning"
            findings.append(finding(sev, "SMOKE-LOOP-001", "Agent loop status recognized", loop_status))
        else:
            findings.append(finding("failure", "SMOKE-LOOP-001", "Agent loop status is unknown", loop_status))

    if "post_patch_regression_json" in loaded:
        rr = loaded["post_patch_regression_json"]
        executed = int(rr.get("candidates_executed") or 0)
        decision = str(rr.get("decision") or "")
        if executed == 0 and "no regression" in decision.lower():
            findings.append(finding("warning", "SMOKE-REG-001", "No post-patch regression candidates", decision))
        elif executed > 0:
            findings.append(finding("pass", "SMOKE-REG-001", "Post-patch regression candidates executed", f"candidates_executed={executed}"))
        else:
            findings.append(finding("warning", "SMOKE-REG-001", "Post-patch regression state unclear", f"candidates_executed={executed}, decision={decision}"))

    # Cross-artifact consistency checks.
    if test_summary.get("status") == "passed" and failure_status in {"failure", "failed"}:
        findings.append(finding(
            "failure",
            "SMOKE-CONSISTENCY-001",
            "Selected tests passed but failure analysis reports failure",
            "This may indicate stale logs or analyzer misclassification.",
            "Clean test-runs/logs or upgrade failure_log_analyzer.py.",
        ))

    if failure_status == "warning" and failure_category == "validation incomplete" and loop_status == "ready_for_human_or_agent_patch":
        findings.append(finding(
            "failure",
            "SMOKE-CONSISTENCY-002",
            "Agent loop ignored validation incomplete state",
            "failure-analysis.json is warning/validation incomplete but agent loop says ready_for_human_or_agent_patch.",
            "Upgrade agent_patch_loop.py or rerun it after failure analysis.",
        ))

    repo_check = inspect_git_repo(args.repo_dir, args.base_ref)
    changed_files = repo_check["changed_files"]
    if repo_check["status"] == "ok":
        if changed_files:
            findings.append(finding("pass", "SMOKE-GIT-001", "Git changed files detected", f"changed_files={len(changed_files)}"))
        else:
            findings.append(finding("warning", "SMOKE-GIT-001", "No git changed files detected", "Post-patch validation cannot become fully validated without a real diff."))
    elif repo_check["status"] != "not_requested":
        findings.append(finding(
            "failure",
            "SMOKE-GIT-002",
            "Git repository preflight failed",
            repo_check["detail"],
            "Provide an existing Git checkout and a resolvable commit-like base ref.",
        ))

    failures = sum(1 for f in findings if f["severity"] == "failure")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    passes = sum(1 for f in findings if f["severity"] == "pass")
    overall = "failure" if failures else "warning" if warnings else "pass"

    return {
        "version": VERSION,
        "generated_at": now_iso(),
        "run_dir": str(run_dir),
        "repo_dir": args.repo_dir or "",
        "base_ref": args.base_ref or "",
        "release_id": args.release_id or "",
        "overall_status": overall,
        "counts": {"pass": passes, "warning": warnings, "failure": failures},
        "summary": {
            "selected_test_count": selected_count,
            "test_execution": test_summary,
            "failure_analysis_status": failure_status,
            "failure_analysis_category": failure_category,
            "agent_loop_status": loop_status,
            "git_changed_files": len(changed_files),
            "git_preflight": repo_check,
        },
        "findings": findings,
    }


def render_markdown(payload: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# CirroData Workflow Smoke Test")
    lines.append("")
    lines.append(f"- Version: `{payload['version']}`")
    lines.append(f"- Generated at: `{payload['generated_at']}`")
    lines.append(f"- Run dir: `{payload['run_dir']}`")
    if payload.get("repo_dir"):
        lines.append(f"- Repo dir: `{payload['repo_dir']}`")
    if payload.get("base_ref"):
        lines.append(f"- Base ref: `{payload['base_ref']}`")
    if payload.get("release_id"):
        lines.append(f"- Release ID: `{payload['release_id']}`")
    lines.append(f"- Overall status: `{payload['overall_status']}`")
    counts = payload.get("counts") or {}
    lines.append(f"- Counts: pass={counts.get('pass', 0)}, warning={counts.get('warning', 0)}, failure={counts.get('failure', 0)}")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    summary = payload.get("summary") or {}
    for key, value in summary.items():
        if isinstance(value, dict):
            lines.append(f"- {key}: `{json.dumps(value, ensure_ascii=False)}`")
        else:
            lines.append(f"- {key}: `{value}`")
    lines.append("")
    lines.append("## Findings")
    lines.append("")
    for item in payload.get("findings") or []:
        lines.append(f"### {item.get('code')} - {item.get('severity')}")
        lines.append("")
        lines.append(f"- Title: {item.get('title')}")
        lines.append(f"- Detail: {item.get('detail')}")
        if item.get("recommendation"):
            lines.append(f"- Recommendation: {item.get('recommendation')}")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Smoke-test CirroData workflow control-plane artifacts.")
    ap.add_argument("--print-version", action="store_true")
    ap.add_argument("--run-dir", default=".skill-runs")
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--base-ref", default="")
    ap.add_argument("--release-id", default="")
    ap.add_argument("--output-md", default=".skill-runs/workflow-smoke-test.md")
    ap.add_argument("--output-json", default=".skill-runs/workflow-smoke-test.json")
    ap.add_argument("--strict", action="store_true", help="Return non-zero when failures are found. Warnings remain exit 0.")
    ap.add_argument("--require-lineage", action="store_true", help="Require and verify run-manifest.json and artifact-inventory.json.")
    return ap.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    payload = analyze(args)
    out_json = Path(args.output_json).expanduser().resolve()
    out_md = Path(args.output_md).expanduser().resolve()
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    out_md.write_text(render_markdown(payload), encoding="utf-8")

    print(f"Workflow smoke test version: {VERSION}")
    print(f"Overall status: {payload['overall_status']}")
    print(f"Report: {out_md}")
    print(f"JSON: {out_json}")

    if args.strict and payload["overall_status"] == "failure":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
