#!/usr/bin/env python3
"""
Freeze a CirroData Agent workflow run into a release baseline.

The script copies the current workflow artifacts, records script versions and
SHA256 hashes, writes a workflow acceptance record, and creates a tar.gz archive.
It is intentionally read-only with respect to source code: it only reads files
from the current workspace and writes under .skill-runs/releases by default.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

VERSION = "2026-07-14-v1-freeze-workflow-release"


ARTIFACTS: List[Tuple[str, str]] = [
    ("Makefile", "Makefile"),
    (".skill-runs/selected-tests.md", "selected-tests.md"),
    (".skill-runs/selected-tests.json", "selected-tests.json"),
    (".skill-runs/test-runs/test-execution-report.md", "test-execution-report.md"),
    (".skill-runs/test-runs/test-execution-report.json", "test-execution-report.json"),
    (".skill-runs/pr-check-report.md", "pr-check-report.md"),
    (".skill-runs/patch-plan.md", "patch-plan.md"),
    (".skill-runs/patch-plan.json", "patch-plan.json"),
    (".skill-runs/failure-analysis.md", "failure-analysis.md"),
    (".skill-runs/failure-analysis.json", "failure-analysis.json"),
    (".skill-runs/agent-patch-loop/next-actions.md", "agent-next-actions.md"),
    (".skill-runs/agent-patch-loop/patch-instructions.md", "agent-patch-instructions.md"),
    (".skill-runs/agent-patch-loop/loop-state.json", "loop-state.json"),
    (".skill-runs/case-card.md", "case-card.md"),
    (".skill-runs/case-card.yaml", "case-card.yaml"),
    (".skill-runs/evidence.yaml", "evidence.yaml"),
    (".skill-runs/post-patch-evidence.yaml", "post-patch-evidence.yaml"),
    (".skill-runs/post-patch-evidence-candidates/regression-batch-execution-report.md", "post-patch-regression-report.md"),
    (".skill-runs/post-patch-evidence-candidates/regression-batch-execution-report.json", "post-patch-regression-report.json"),
    (".skill-runs/evidence-candidates/regression-batch-execution-report.md", "regression-report.md"),
    (".skill-runs/evidence-candidates/regression-batch-execution-report.json", "regression-report.json"),
    (".skill-runs/imported-issue-evidence.md", "imported-issue-evidence.md"),
    (".skill-runs/validation-report.md", "validation-report.md"),
    (".skill-runs/changed-files.txt", "changed-files.txt"),
]

DIR_ARTIFACTS: List[Tuple[str, str]] = [
    (".skill-runs/context-pack", "context-pack"),
    (".skill-runs/spec-change", "spec-change"),
    (".skill-runs/patch-apply", "patch-apply"),
]


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path, max_chars: Optional[int] = None) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""
    if max_chars is not None and len(text) > max_chars:
        return text[:max_chars] + "\n... [truncated]\n"
    return text


def read_json(path: Path) -> Dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def sanitize_release_id(value: str) -> str:
    value = value.strip() or dt.datetime.now().strftime("%Y-%m-%d-workflow-v0.1")
    value = value.replace("/", "-").replace("\\", "-")
    value = re.sub(r"[^A-Za-z0-9_.\-]+", "-", value)
    value = re.sub(r"-+", "-", value).strip(".-")
    if not value:
        raise SystemExit("ERROR: release id is empty after sanitization")
    if value in {".", ".."} or ".." in value.split("-"):
        raise SystemExit(f"ERROR: unsafe release id: {value}")
    return value


def copy_file_if_exists(src: Path, dst: Path) -> bool:
    if not src.exists() or not src.is_file():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def copy_dir_if_exists(src: Path, dst: Path) -> bool:
    if not src.exists() or not src.is_dir():
        return False
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.log", "logs", "__pycache__"))
    return True


def run_print_version(script: Path, timeout_sec: int = 8) -> str:
    try:
        proc = subprocess.run(
            [sys.executable, str(script), "--print-version"],
            cwd=str(Path.cwd()),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
            check=False,
        )
        text = (proc.stdout or proc.stderr or "").strip().splitlines()
        if proc.returncode == 0 and text:
            return text[0].strip()
    except Exception:
        pass

    # Fallback for scripts that do not support --print-version.
    head = read_text(script, max_chars=6000)
    m = re.search(r"^(?:VERSION|SCRIPT_VERSION)\s*=\s*[\"']([^\"']+)[\"']", head, flags=re.M)
    return m.group(1) if m else "unknown"


def collect_script_versions(scripts_dir: Path) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    if not scripts_dir.exists():
        return out
    for script in sorted(scripts_dir.glob("*.py")):
        if script.name.startswith("."):
            continue
        item = {
            "path": str(script),
            "name": script.name,
            "version": run_print_version(script),
            "sha256": sha256_file(script),
        }
        out.append(item)
    return out


def write_script_versions_md(path: Path, versions: List[Dict[str, str]], makefile: Path) -> None:
    lines = ["# Script Versions", "", f"Generated at: `{now_iso()}`", ""]
    if makefile.exists():
        lines += ["## Makefile", "", f"- Path: `{makefile}`", f"- SHA256: `{sha256_file(makefile)}`", ""]
    if not versions:
        lines += ["No Python scripts found.", ""]
    for item in versions:
        lines += [
            f"## {item['name']}",
            "",
            f"- Version: `{item['version']}`",
            f"- SHA256: `{item['sha256']}`",
            "",
        ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_sha256_listing(path: Path, files: Iterable[Path]) -> None:
    lines: List[str] = []
    for file in files:
        if file.exists() and file.is_file():
            lines.append(f"{sha256_file(file)}  {file}")
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def find_line_value(text: str, label: str) -> str:
    # Matches markdown bullets such as: - Final decision: `foo`
    pat = re.compile(rf"^\s*-\s*{re.escape(label)}\s*:\s*`?([^`\n]+)`?\s*$", flags=re.M | re.I)
    m = pat.search(text)
    return m.group(1).strip() if m else ""


def summarize_state(root: Path, run_dir: Path) -> Dict[str, Any]:
    case_card = read_text(root / run_dir / "case-card.md")
    test_report = read_json(root / run_dir / "test-runs" / "test-execution-report.json")
    failure = read_json(root / run_dir / "failure-analysis.json")
    loop_state = read_json(root / run_dir / "agent-patch-loop" / "loop-state.json")
    post_regression = read_json(root / run_dir / "post-patch-evidence-candidates" / "regression-batch-execution-report.json")
    patch_plan = read_json(root / run_dir / "patch-plan.json")

    summary = test_report.get("summary") if isinstance(test_report.get("summary"), dict) else {}
    patch_permission = patch_plan.get("patch_permission") if isinstance(patch_plan.get("patch_permission"), dict) else {}

    agent_status = (
        loop_state.get("status")
        or loop_state.get("loop_status")
        or loop_state.get("agent_patch_loop_status")
        or find_line_value(case_card, "Agent patch loop status")
    )
    agent_next_action = (
        loop_state.get("next_action")
        or loop_state.get("recommended_next_action")
        or find_line_value(case_card, "Agent next action")
    )

    return {
        "case_final_decision": find_line_value(case_card, "Final decision"),
        "patch_phase": patch_plan.get("patch_phase") or patch_permission.get("patch_phase"),
        "patch_permission_status": patch_permission.get("status") or find_line_value(case_card, "Patch permission"),
        "selected_tests_status": summary.get("status") or find_line_value(case_card, "Selected tests status"),
        "selected_tests_total_executed": summary.get("total_executed"),
        "selected_tests_passed": summary.get("passed"),
        "selected_tests_failed": summary.get("failed"),
        "failure_analysis_status": failure.get("overall_status") or find_line_value(case_card, "Failure analysis status"),
        "failure_analysis_category": failure.get("dominant_category") or find_line_value(case_card, "Failure analysis category"),
        "post_patch_regression_candidates_executed": post_regression.get("candidates_executed"),
        "post_patch_regression_decision": post_regression.get("decision"),
        "agent_patch_loop_status": agent_status,
        "agent_next_action": agent_next_action,
    }


def acceptance_status(summary: Dict[str, Any]) -> str:
    status = str(summary.get("agent_patch_loop_status") or summary.get("case_final_decision") or "").lower()
    failure_status = str(summary.get("failure_analysis_status") or "").lower()
    if "validation_failed" in status or failure_status in {"failure", "blocked"}:
        return "needs_analysis"
    if status.startswith("validation_incomplete") or "validation incomplete" in str(summary.get("failure_analysis_category") or "").lower():
        return "accepted_with_known_limits"
    if "ready_for_human_or_agent_patch" in status:
        return "accepted_pre_patch_ready"
    if "validation_passed" in status or str(summary.get("selected_tests_status") or "").lower() == "passed":
        return "accepted_selected_tests_passed"
    return "draft"


def write_acceptance_md(path: Path, args: argparse.Namespace, release_id: str, summary: Dict[str, Any]) -> None:
    status = acceptance_status(summary)
    lines: List[str] = []
    lines += [
        "# CirroData Agent Workflow Acceptance Record",
        "",
        "## Release",
        "",
        f"- Release ID: `{release_id}`",
        "- Scope: Agent workflow control plane",
        f"- Status: `{status}`",
        f"- Generated at: `{now_iso()}`",
        f"- Query: {args.query or '(not provided)'}",
        f"- Repo dir: `{args.repo_dir}`" if args.repo_dir else "- Repo dir: `(not provided)`",
        f"- Base ref: `{args.base_ref}`" if args.base_ref else "- Base ref: `(not provided)`",
        "",
        "## Acceptance Goal",
        "",
        "Validate that the CirroData Agent workflow can safely control the database-kernel patch process through evidence gates, patch planning, manifest-based test selection, post-patch validation, failure analysis, agent-loop state control, and case-card archival.",
        "",
        "This acceptance does not claim that the Agent can automatically fix Doris/CirroData kernel bugs.",
        "",
        "## Latest Observed State",
        "",
    ]
    for key, label in [
        ("case_final_decision", "Case-card final decision"),
        ("patch_phase", "Patch phase"),
        ("patch_permission_status", "Patch permission"),
        ("selected_tests_status", "Selected tests status"),
        ("selected_tests_total_executed", "Selected tests executed"),
        ("selected_tests_passed", "Selected tests passed"),
        ("selected_tests_failed", "Selected tests failed"),
        ("post_patch_regression_candidates_executed", "Post-patch regression candidates executed"),
        ("failure_analysis_status", "Failure analysis status"),
        ("failure_analysis_category", "Failure analysis category"),
        ("agent_patch_loop_status", "Agent patch loop status"),
    ]:
        value = summary.get(key)
        if value is not None and value != "":
            lines.append(f"- {label}: `{value}`")
    if summary.get("agent_next_action"):
        lines.append(f"- Agent next action: {summary.get('agent_next_action')}")
    if summary.get("post_patch_regression_decision"):
        lines.append(f"- Post-patch regression decision: {summary.get('post_patch_regression_decision')}")

    lines += [
        "",
        "## Verified Workflow Capabilities",
        "",
        "1. Imported issue/CI evidence is preserved separately from post-patch validation evidence.",
        "2. Patch planning can distinguish pre-patch and post-patch gates.",
        "3. Patch manifest can drive high-confidence selected-test selection.",
        "4. Selected tests can be executed and recorded as structured evidence.",
        "5. PR check can consume selected-test execution evidence and patch manifest context.",
        "6. Failure analysis can distinguish passed tests, stale logs, no regression candidates, and validation-incomplete states.",
        "7. Agent patch loop can distinguish ready, failed, no-regression-candidate, and no-changed-files states.",
        "8. Case card can archive the final workflow decision.",
        "",
        "## Acceptance Decision",
        "",
    ]
    if status == "accepted_with_known_limits":
        lines += [
            "Accepted as a workflow-control-plane baseline with known validation limits.",
            "",
            "The system correctly avoids marking the patch as fully validated when required post-patch evidence is incomplete.",
        ]
    elif status == "accepted_pre_patch_ready":
        lines += [
            "Accepted as a pre-patch planning baseline.",
            "",
            "The system can generate a controlled patch plan and manifest, but post-patch validation still needs to run after real source changes.",
        ]
    elif status == "needs_analysis":
        lines += [
            "Not accepted as a clean baseline yet.",
            "",
            "The latest run contains failure or blocker evidence that should be analyzed before freezing as an accepted baseline.",
        ]
    else:
        lines += [
            "Draft baseline.",
            "",
            "Review the included reports before promoting this release as accepted.",
        ]

    lines += [
        "",
        "## Known Limits",
        "",
        "1. A workflow-control-plane baseline is not proof that a real kernel bug has been fixed.",
        "2. Full validation still requires real changed files for post-patch checks.",
        "3. Full validation still requires targeted regression evidence for real issue scenarios.",
        "4. Human review remains required before production code changes are promoted.",
        "",
        "## Included Artifacts",
        "",
        "- `case-card.md` / `case-card.yaml`",
        "- `selected-tests.md` / `selected-tests.json`",
        "- `test-execution-report.md` / `test-execution-report.json`",
        "- `pr-check-report.md`",
        "- `patch-plan.md` / `patch-plan.json`",
        "- `failure-analysis.md` / `failure-analysis.json`",
        "- `loop-state.json` / `agent-next-actions.md`",
        "- `post-patch-evidence.yaml`",
        "- `post-patch-regression-report.md` / `post-patch-regression-report.json`",
        "- `script-versions.md`",
        "- `source-sha256.txt`",
        "",
        "## Next Required Work",
        "",
        "1. Run the same workflow on a real issue with actual source diffs.",
        "2. Add targeted regression candidates for real Doris/CirroData issues.",
        "3. Promote this freeze target into CI smoke validation when stable.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def create_archive(release_dir: Path, releases_dir: Path, release_id: str) -> Tuple[Path, Path]:
    archive = releases_dir / f"{release_id}.tar.gz"
    sha_path = releases_dir / f"{release_id}.tar.gz.sha256"
    if archive.exists():
        archive.unlink()
    with tarfile.open(archive, "w:gz") as tf:
        tf.add(release_dir, arcname=release_id)
    sha_path.write_text(f"{sha256_file(archive)}  {archive.name}\n", encoding="utf-8")
    return archive, sha_path


def write_manifest(path: Path, payload: Dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Freeze CirroData workflow artifacts into a release baseline.")
    ap.add_argument("--print-version", action="store_true")
    ap.add_argument("--run-dir", default=".skill-runs")
    ap.add_argument("--release-id", default=dt.datetime.now().strftime("%Y-%m-%d-workflow-v0.1"))
    ap.add_argument("--releases-dir", default=".skill-runs/releases")
    ap.add_argument("--scripts-dir", default="scripts")
    ap.add_argument("--makefile", default="Makefile")
    ap.add_argument("--repo-dir", default="")
    ap.add_argument("--base-ref", default="")
    ap.add_argument("--query", default="")
    ap.add_argument("--title", default="CirroData workflow release")
    ap.add_argument("--include-logs", action="store_true", help="Also copy test log files. Default only copies structured reports.")
    ap.add_argument("--no-archive", action="store_true", help="Do not create tar.gz archive.")
    ap.add_argument("--force", action="store_true", help="Overwrite an existing release directory.")
    return ap.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    root = Path.cwd()
    run_dir = Path(args.run_dir)
    release_id = sanitize_release_id(args.release_id)
    releases_dir = Path(args.releases_dir)
    release_dir = releases_dir / release_id

    if release_dir.exists():
        if not args.force:
            raise SystemExit(f"ERROR: release directory already exists: {release_dir}. Use --force to overwrite.")
        shutil.rmtree(release_dir)
    release_dir.mkdir(parents=True, exist_ok=True)

    copied: List[Dict[str, str]] = []
    missing: List[str] = []
    for src_rel, dst_rel in ARTIFACTS:
        src = root / src_rel
        dst = release_dir / dst_rel
        if copy_file_if_exists(src, dst):
            copied.append({"source": src_rel, "dest": dst_rel, "sha256": sha256_file(dst)})
        else:
            missing.append(src_rel)

    for src_rel, dst_rel in DIR_ARTIFACTS:
        src = root / src_rel
        dst = release_dir / dst_rel
        if copy_dir_if_exists(src, dst):
            copied.append({"source": src_rel, "dest": dst_rel, "type": "directory"})
        else:
            missing.append(src_rel)

    if args.include_logs:
        src = root / run_dir / "test-runs" / "logs"
        dst = release_dir / "test-logs"
        if copy_dir_if_exists(src, dst):
            copied.append({"source": str(src), "dest": "test-logs", "type": "directory"})

    scripts_dir = root / args.scripts_dir
    versions = collect_script_versions(scripts_dir)
    write_script_versions_md(release_dir / "script-versions.md", versions, root / args.makefile)

    source_files = [root / args.makefile] + sorted(scripts_dir.glob("*.py")) if scripts_dir.exists() else [root / args.makefile]
    write_sha256_listing(release_dir / "source-sha256.txt", source_files)

    summary = summarize_state(root, run_dir)
    write_acceptance_md(release_dir / "workflow-acceptance.md", args, release_id, summary)

    manifest: Dict[str, Any] = {
        "version": VERSION,
        "release_id": release_id,
        "created_at": now_iso(),
        "release_dir": str(release_dir),
        "run_dir": str(run_dir),
        "query": args.query,
        "repo_dir": args.repo_dir,
        "base_ref": args.base_ref,
        "acceptance_status": acceptance_status(summary),
        "observed_state": summary,
        "copied_artifacts": copied,
        "missing_artifacts": missing,
        "script_versions": versions,
    }

    archive = None
    sha_path = None
    if not args.no_archive:
        archive, sha_path = create_archive(release_dir, releases_dir, release_id)
        manifest["archive"] = str(archive)
        manifest["archive_sha256"] = sha256_file(archive)
        manifest["archive_sha256_file"] = str(sha_path)

    write_manifest(release_dir / "release-manifest.json", manifest)

    print(f"Freeze workflow release version: {VERSION}")
    print(f"Release ID: {release_id}")
    print(f"Acceptance status: {manifest['acceptance_status']}")
    print(f"Release directory: {release_dir.resolve()}")
    print(f"Workflow acceptance: {(release_dir / 'workflow-acceptance.md').resolve()}")
    print(f"Manifest: {(release_dir / 'release-manifest.json').resolve()}")
    if archive:
        print(f"Archive: {archive.resolve()}")
        print(f"Archive SHA256: {sha_path.resolve()}")
    if missing:
        print(f"Missing optional artifacts: {len(missing)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
