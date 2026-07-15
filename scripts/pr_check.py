#!/usr/bin/env python3
"""
Apache Doris Knowledge Map PR readiness checker.

This script turns a local change set (git diff / changed files / query text) into a
PR readiness report using the Doris knowledge-map YAML files.

It is intentionally conservative: it does not run builds or tests. It checks
whether the PR appears to include the expected tests, docs, review focus, and
risk notes for the matched Doris development pattern.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc

VERSION = "2026-07-15-v3.2-artifact-lineage"
SCHEMA_VERSION = "cirrodata.pr-check/v1"

KNOWLEDGE_FILES = [
    "modules.yaml",
    "directories.yaml",
    "files.yaml",
    "development-patterns.yaml",
    "test-map.yaml",
    "docs-map.yaml",
    "risk-map.yaml",
    "review-rules.yaml",
    "pr-checklist.yaml",
    "router.yaml",
    "commands.yaml",
]

BUGFIX_WORDS = {
    "fix", "bug", "wrong", "incorrect", "error", "failure", "failed", "regression",
    "修复", "错误", "结果错误", "不正确", "失败", "问题", "bugfix",
}
USER_VISIBLE_WORDS = {
    "sql", "syntax", "function", "config", "variable", "load", "privilege", "auth",
    "statement", "docs", "document", "用户", "文档", "配置", "函数", "语法", "权限", "导入",
}

TEST_PATH_HINTS = (
    "regression-test/", "/test/", "src/test/", "be/test/", "pytest/", "test/", "tests/"
)
DOC_PATH_HINTS = (
    "docs/", "README", "readme", ".md", ".mdx"
)
CODE_EXTENSIONS = (
    ".java", ".cpp", ".cc", ".c", ".h", ".hpp", ".proto", ".thrift", ".groovy", ".py"
)
BUILD_PATH_HINTS = (
    "CMakeLists.txt", "build", "cmake/", ".github/", "docker/", "Dockerfile", "pom.xml", "thirdparty/"
)
IDL_HINTS = (
    "gensrc/thrift/", "gensrc/proto/", ".thrift", ".proto"
)


def normalize_token(value: Any) -> str:
    text = str(value or "").strip()
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    text = text.replace("/", "_").replace("-", "_").replace(" ", "_")
    text = re.sub(r"[^a-zA-Z0-9_]+", "", text)
    text = re.sub(r"_+", "_", text)
    return text.lower().strip("_")


def as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def unique_preserve(items: Iterable[Any]) -> List[Any]:
    seen: Set[str] = set()
    out: List[Any] = []
    for item in items:
        if item is None:
            continue
        key = json.dumps(item, sort_keys=True, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


def load_knowledge_map(knowledge_dir: Path) -> Dict[str, Dict[str, Any]]:
    return {name: load_yaml(knowledge_dir / name) for name in KNOWLEDGE_FILES}


def read_text(path: Optional[Path]) -> str:
    if not path:
        return ""
    if not path.exists():
        raise FileNotFoundError(str(path))
    return path.read_text(encoding="utf-8", errors="replace")


def read_json_file(path: Optional[Path]) -> Dict[str, Any]:
    if not path:
        return {}
    if not path.exists():
        raise FileNotFoundError(str(path))
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, dict) else {}


def run_git(repo_dir: Path, args: Sequence[str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(repo_dir), text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def parse_changed_files_from_diff(diff_text: str) -> List[str]:
    files: List[str] = []
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                candidate = parts[3]
                if candidate.startswith("b/"):
                    candidate = candidate[2:]
                files.append(candidate)
        elif line.startswith("+++ b/"):
            files.append(line[len("+++ b/"):].strip())
    return unique_preserve(files)


def load_changed_files(args: argparse.Namespace) -> Tuple[List[str], str]:
    changed: List[str] = []
    diff_text = ""

    if args.changed_files:
        changed.extend(args.changed_files)
    if args.changed_files_file:
        content = read_text(Path(args.changed_files_file))
        changed.extend([line.strip() for line in content.splitlines() if line.strip()])
    if args.diff_file:
        diff_text = read_text(Path(args.diff_file))
        changed.extend(parse_changed_files_from_diff(diff_text))

    if args.repo_dir and args.base_ref and not changed:
        repo_dir = Path(args.repo_dir).expanduser().resolve()
        changed_text = run_git(repo_dir, ["diff", "--name-only", f"{args.base_ref}...HEAD"])
        changed.extend([line.strip() for line in changed_text.splitlines() if line.strip()])
        if not diff_text:
            diff_text = run_git(repo_dir, ["diff", f"{args.base_ref}...HEAD"])

    if args.repo_dir and args.staged and not changed:
        repo_dir = Path(args.repo_dir).expanduser().resolve()
        changed_text = run_git(repo_dir, ["diff", "--cached", "--name-only"])
        changed.extend([line.strip() for line in changed_text.splitlines() if line.strip()])
        if not diff_text:
            diff_text = run_git(repo_dir, ["diff", "--cached"])

    return unique_preserve(changed), diff_text


def path_matches(pattern: str, path: str) -> bool:
    pattern = pattern.strip()
    if not pattern:
        return False
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern:
        return fnmatch.fnmatch(path, pattern)
    return path == pattern or path.startswith(pattern.rstrip("/") + "/")


def score_route(route: Dict[str, Any], text: str, changed_files: List[str]) -> Tuple[int, List[str]]:
    match = route.get("match", {}) if isinstance(route.get("match"), dict) else {}
    score = 0
    reasons: List[str] = []
    lower_text = text.lower()

    for keyword in as_list(match.get("keywords")):
        keyword_text = str(keyword).strip()
        if keyword_text and keyword_text.lower() in lower_text:
            score += 3
            reasons.append(f"keyword:{keyword_text}")

    for regex in as_list(match.get("regex") or match.get("regexes")):
        try:
            if re.search(str(regex), text, re.IGNORECASE):
                score += 4
                reasons.append(f"regex:{regex}")
        except re.error:
            continue

    for pattern in as_list(match.get("paths")):
        matched = [p for p in changed_files if path_matches(str(pattern), p)]
        if matched:
            score += min(6, 2 * len(matched))
            reasons.append(f"path:{pattern}")

    return score, reasons


def route_request(km: Dict[str, Dict[str, Any]], query: str, changed_files: List[str], diff_text: str) -> Dict[str, Any]:
    router = km.get("router.yaml", {})
    text = "\n".join([query or "", diff_text or "", "\n".join(changed_files)]).strip()

    matched_routes: List[Dict[str, Any]] = []
    collected: Dict[str, List[Any]] = {
        "modules": [], "patterns": [], "directories": [], "tests": [], "docs": [],
        "risks": [], "review_rules": [], "required_outputs": [],
        "candidate_root_cause_paths": [], "investigation_policy": [],
        "evidence_to_collect": [], "recommended_first_actions": [],
    }

    for route_group in ("module_routes", "pattern_routes"):
        for route in as_list(router.get(route_group)):
            if not isinstance(route, dict):
                continue
            score, reasons = score_route(route, text, changed_files)
            if score <= 0:
                continue
            route_id = route.get("id") or route.get("name") or route_group
            output = route.get("output", {}) if isinstance(route.get("output"), dict) else {}
            matched_routes.append({"id": route_id, "score": score, "reasons": reasons})
            for key in list(collected):
                values = output.get(key)
                if values is not None:
                    collected[key].extend(as_list(values))
            # Some root-cause fields may be stored directly on the route.
            for key in ("candidate_root_cause_paths", "investigation_policy", "evidence_to_collect", "recommended_first_actions"):
                if route.get(key) is not None:
                    collected[key].extend(as_list(route.get(key)))

    # Enrich from matched development patterns.
    patterns = km.get("development-patterns.yaml", {}).get("patterns", [])
    matched_pattern_tokens = {normalize_token(p) for p in collected["patterns"]}
    for pattern in as_list(patterns):
        if not isinstance(pattern, dict):
            continue
        names = {normalize_token(pattern.get(k)) for k in ("id", "name") if pattern.get(k)}
        if not names.intersection(matched_pattern_tokens):
            continue
        for key, target in (
            ("likely_modules", "modules"),
            ("likely_paths", "directories"),
            ("required_outputs", "required_outputs"),
            ("risk_points", "risks"),
        ):
            collected[target].extend(as_list(pattern.get(key)))
        for root_cause in as_list(pattern.get("candidate_root_cause_paths")):
            collected["candidate_root_cause_paths"].append(root_cause)
            if isinstance(root_cause, dict):
                collected["evidence_to_collect"].extend(as_list(root_cause.get("required_evidence")))
                collected["recommended_first_actions"].extend(as_list(root_cause.get("recommended_first_actions")))

    # If routes did not match but changed files exist, infer coarse modules.
    for p in changed_files:
        if p.startswith("fe/"):
            collected["modules"].append("FE")
        if p.startswith("be/"):
            collected["modules"].append("BE")
        if p.startswith("regression-test/"):
            collected["modules"].append("RegressionTest")
        if p.startswith("docs/"):
            collected["modules"].append("Docs")
        if p.startswith("gensrc/"):
            collected["modules"].append("Gensrc")

    return {
        "matched_routes": sorted(matched_routes, key=lambda x: x["score"], reverse=True),
        "matched_modules": unique_preserve(collected["modules"]),
        "matched_patterns": unique_preserve(collected["patterns"]),
        "related_directories": unique_preserve(collected["directories"]),
        "recommended_tests": unique_preserve(collected["tests"]),
        "required_docs": unique_preserve(collected["docs"]),
        "risks": unique_preserve(collected["risks"]),
        "review_rules": unique_preserve(collected["review_rules"]),
        "required_outputs": unique_preserve(collected["required_outputs"]),
        "candidate_root_cause_paths": unique_preserve(collected["candidate_root_cause_paths"]),
        "investigation_policy": unique_preserve(collected["investigation_policy"]),
        "evidence_to_collect": unique_preserve(collected["evidence_to_collect"]),
        "recommended_first_actions": unique_preserve(collected["recommended_first_actions"]),
    }


def classify_files(changed_files: List[str]) -> Dict[str, List[str]]:
    groups = {
        "code": [], "tests": [], "docs": [], "build_or_ci": [], "idl": [], "config": [], "other": []
    }
    for path in changed_files:
        lower = path.lower()
        matched = False
        if any(h in lower for h in TEST_PATH_HINTS):
            groups["tests"].append(path); matched = True
        if any(h.lower() in lower for h in DOC_PATH_HINTS):
            groups["docs"].append(path); matched = True
        if any(h.lower() in lower for h in BUILD_PATH_HINTS):
            groups["build_or_ci"].append(path); matched = True
        if any(h in lower for h in IDL_HINTS):
            groups["idl"].append(path); matched = True
        if "config" in lower or "sessionvariable" in lower:
            groups["config"].append(path); matched = True
        if lower.endswith(CODE_EXTENSIONS) and not any(path in groups[k] for k in ("tests", "docs")):
            groups["code"].append(path); matched = True
        if not matched:
            groups["other"].append(path)
    return groups


@dataclass
class CheckFinding:
    status: str  # pass, warning, needs_changes, blocked, manual
    code: str
    title: str
    detail: str
    recommendation: str = ""


@dataclass
class PRCheckReport:
    version: str
    readiness: str
    confidence: str
    changed_files_count: int
    file_summary: Dict[str, int]
    route: Dict[str, Any]
    findings: List[CheckFinding] = field(default_factory=list)
    suggested_pr_sections: Dict[str, Any] = field(default_factory=dict)
    dynamic_test_plan: Dict[str, Any] = field(default_factory=dict)
    test_execution_report: Dict[str, Any] = field(default_factory=dict)


def has_any_word(text: str, words: Set[str]) -> bool:
    lower = text.lower()
    return any(w.lower() in lower for w in words)


def determine_readiness(findings: List[CheckFinding]) -> str:
    if any(f.status == "blocked" for f in findings):
        return "blocked"
    if any(f.status == "needs_changes" for f in findings):
        return "needs_changes"
    if any(f.status in {"warning", "manual"} for f in findings):
        return "needs_human_review"
    return "ready"


def summarize_test_execution_report(report: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize run_selected_tests.py JSON into a compact PR-check summary."""
    if not report:
        return {"available": False}
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    results = report.get("results") if isinstance(report.get("results"), list) else []
    failed_results: List[Dict[str, Any]] = []
    passed_results: List[Dict[str, Any]] = []
    skipped_results: List[Dict[str, Any]] = []
    timeout_results: List[Dict[str, Any]] = []
    missing_command_results: List[Dict[str, Any]] = []

    for item in results:
        if not isinstance(item, dict):
            continue
        status = str(item.get("status") or "").lower()
        if status == "passed":
            passed_results.append(item)
        elif status == "timeout":
            timeout_results.append(item)
            failed_results.append(item)
        elif status == "skipped":
            skipped_results.append(item)
        elif status == "missing_command":
            missing_command_results.append(item)
            failed_results.append(item)
        elif status == "failed":
            failed_results.append(item)

    return {
        "available": True,
        "version": report.get("version"),
        "repo_dir": report.get("repo_dir"),
        "selected_tests_file": report.get("selected_tests_file"),
        "tiers_requested": report.get("tiers_requested") or [],
        "dry_run": bool(report.get("dry_run")),
        "timeout_sec": report.get("timeout_sec"),
        "summary": summary,
        "passed_count": len(passed_results),
        "failed_count": len([r for r in failed_results if str(r.get("status", "")).lower() == "failed"]),
        "timeout_count": len(timeout_results),
        "skipped_count": len(skipped_results),
        "missing_command_count": len(missing_command_results),
        "failed_results": failed_results[:10],
        "passed_results": passed_results[:10],
        "results_preview": results[:20],
    }


def add_test_execution_findings(findings: List[CheckFinding], execution: Dict[str, Any]) -> None:
    if not execution:
        return
    if not execution.get("available"):
        findings.append(CheckFinding(
            "manual",
            "PR-TEST-EXEC-001",
            "No executed test report provided",
            "PR check did not receive run_selected_tests.py JSON output.",
            "Run make run-selected-tests, then pass --test-execution-report .skill-runs/test-runs/test-execution-report.json.",
        ))
        return

    summary = execution.get("summary") or {}
    status = str(summary.get("status") or "unknown")
    total_executed = int(summary.get("total_executed") or 0)
    passed = int(summary.get("passed") or 0)
    failed = int(summary.get("failed") or 0)
    timeout = int(summary.get("timeout") or 0)
    missing_command = int(summary.get("missing_command") or 0)
    skipped = int(summary.get("skipped") or 0)
    dry_run = bool(execution.get("dry_run"))

    if dry_run or status == "dry_run":
        findings.append(CheckFinding(
            "manual",
            "PR-TEST-EXEC-001",
            "Selected tests were dry-run only",
            f"run_selected_tests.py reported dry_run with {skipped} skipped candidate(s).",
            "Run selected tests without --dry-run before relying on this PR check as execution evidence.",
        ))
        return

    if total_executed <= 0:
        findings.append(CheckFinding(
            "needs_changes",
            "PR-TEST-EXEC-001",
            "No selected tests were executed",
            f"run_selected_tests.py status is {status} with total_executed={total_executed}.",
            "Execute at least the selected fast tests or explain why execution was not possible.",
        ))
        return

    if failed or timeout or missing_command or status == "failed":
        failed_types = summary.get("failure_types") or {}
        findings.append(CheckFinding(
            "needs_changes",
            "PR-TEST-EXEC-001",
            "Executed selected tests did not pass",
            f"Executed {total_executed} selected test(s): passed={passed}, failed={failed}, timeout={timeout}, missing_command={missing_command}, failure_types={failed_types}.",
            "Fix the first failing selected test or attach an updated passing execution report.",
        ))
        return

    findings.append(CheckFinding(
        "pass",
        "PR-TEST-EXEC-001",
        "Executed selected tests passed",
        f"run_selected_tests.py executed {total_executed} selected test(s), passed={passed}, status={status}.",
    ))


def run_dynamic_test_selection(
    index_dir: Optional[str],
    query: str,
    changed_files: List[str],
    max_per_tier: int = 8,
    enabled: bool = True,
    patch_edit_manifest: Optional[str] = None,
) -> Dict[str, Any]:
    """Run scripts/select_tests.py and return its JSON plan.

    This keeps pr_check.py focused on PR readiness while delegating dynamic
    test slicing to select_tests.py. Missing index/script should not crash PR
    checking; the report records the reason and falls back to knowledge-map tests.
    """
    if not enabled:
        return {"enabled": False, "available": False, "reason": "dynamic test selection disabled"}

    resolved_index = Path(index_dir or ".generated/repo-index").expanduser()
    if not (resolved_index / "tests.jsonl").exists():
        return {
            "enabled": True,
            "available": False,
            "index_dir": str(resolved_index),
            "error": f"tests.jsonl not found under {resolved_index}",
            "suggestion": "Run make repo-index or scripts/build_repo_index.py first.",
        }

    selector = Path(__file__).resolve().with_name("select_tests.py")
    if not selector.exists():
        return {
            "enabled": True,
            "available": False,
            "index_dir": str(resolved_index),
            "error": f"select_tests.py not found beside pr_check.py: {selector}",
            "suggestion": "Place select_tests.py in the scripts/ directory.",
        }

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as tmp:
        for path in changed_files:
            tmp.write(str(path).strip() + "\n")
        changed_file_path = tmp.name

    selector_cmd = [
        sys.executable,
        str(selector),
        "--index-dir",
        str(resolved_index),
        "--query",
        query or "",
        "--changed-files-file",
        changed_file_path,
        "--max-per-tier",
        str(max_per_tier),
        "--format",
        "json",
    ]
    manifest_path = Path(patch_edit_manifest).expanduser() if patch_edit_manifest else None
    if manifest_path and manifest_path.exists():
        selector_cmd.extend(["--patch-edit-manifest", str(manifest_path)])

    try:
        proc = subprocess.run(
            selector_cmd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    finally:
        try:
            Path(changed_file_path).unlink()
        except OSError:
            pass

    if proc.returncode != 0:
        return {
            "enabled": True,
            "available": False,
            "index_dir": str(resolved_index),
            "error": (proc.stderr or proc.stdout or "select_tests.py failed").strip(),
            "suggestion": "Rebuild repo index and retry test selection.",
        }

    try:
        plan = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return {
            "enabled": True,
            "available": False,
            "index_dir": str(resolved_index),
            "error": f"select_tests.py returned non-JSON output: {exc}",
            "raw_output_preview": proc.stdout[:1000],
        }

    plan["enabled"] = True
    plan["available"] = True
    plan["index_dir"] = str(resolved_index)
    if patch_edit_manifest:
        plan["patch_edit_manifest_arg"] = str(Path(patch_edit_manifest).expanduser())
        if not (Path(patch_edit_manifest).expanduser()).exists():
            plan.setdefault("patch_manifest_evidence", {"enabled": False, "status": []})
            plan["patch_manifest_evidence"].setdefault("status", []).append(
                f"patch_manifest_missing:{Path(patch_edit_manifest).expanduser()}"
            )
    return plan


def build_pr_report(
    km: Dict[str, Dict[str, Any]],
    query: str,
    changed_files: List[str],
    diff_text: str,
    test_report_text: str = "",
    pr_description_text: str = "",
    index_dir: Optional[str] = ".generated/repo-index",
    max_selected_tests: int = 8,
    enable_dynamic_test_selection: bool = True,
    test_execution_report: Optional[Dict[str, Any]] = None,
    patch_edit_manifest: Optional[str] = None,
) -> PRCheckReport:
    route = route_request(km, query, changed_files, diff_text)
    dynamic_test_plan = run_dynamic_test_selection(
        index_dir=index_dir,
        query=query,
        changed_files=changed_files,
        max_per_tier=max_selected_tests,
        enabled=enable_dynamic_test_selection,
        patch_edit_manifest=patch_edit_manifest,
    )
    normalized_test_execution = summarize_test_execution_report(test_execution_report or {})
    groups = classify_files(changed_files)
    findings: List[CheckFinding] = []
    text_blob = "\n".join([query or "", diff_text or "", "\n".join(changed_files)])

    code_changed = bool(groups["code"] or groups["idl"] or groups["config"])
    tests_changed = bool(groups["tests"])
    docs_changed = bool(groups["docs"])
    has_test_report = bool(test_report_text.strip())
    has_executed_tests = bool(normalized_test_execution.get("available") and int((normalized_test_execution.get("summary") or {}).get("passed") or 0) > 0)
    has_pr_description = bool(pr_description_text.strip())
    is_bugfix = has_any_word(text_blob, BUGFIX_WORDS) or any("fix" in normalize_token(p) for p in route["matched_patterns"])
    user_visible = has_any_word(text_blob, USER_VISIBLE_WORDS) or bool(route["required_docs"]) or bool(groups["config"])

    if changed_files:
        findings.append(CheckFinding("pass", "PR-CONTEXT-001", "Changed files detected", f"Found {len(changed_files)} changed files."))
    else:
        findings.append(CheckFinding("manual", "PR-CONTEXT-001", "No changed files provided", "Only query text was checked. Provide changed files or diff for a real PR check.", "Run with --repo-dir and --base-ref, or pass --changed-files-file / --diff-file."))

    if route["matched_routes"]:
        findings.append(CheckFinding("pass", "PR-ROUTE-001", "Knowledge-map route matched", f"Matched {len(route['matched_routes'])} route(s): " + ", ".join(r["id"] for r in route["matched_routes"][:5])))
    else:
        findings.append(CheckFinding("manual", "PR-ROUTE-001", "No route matched", "The change did not match router.yaml strongly.", "Review router.yaml keywords or add a query describing the change."))

    if dynamic_test_plan.get("enabled") is False:
        findings.append(CheckFinding("manual", "PR-TEST-SELECT-001", "Dynamic test selection disabled", "select_tests.py was not used for this PR check.", "Enable dynamic test selection to recommend tests from the generated repo index."))
    elif dynamic_test_plan.get("available"):
        selected = dynamic_test_plan.get("selected_tests") or {}
        selected_count = sum(len(selected.get(tier) or []) for tier in ("fast", "medium", "heavy"))
        manifest = dynamic_test_plan.get("patch_manifest_evidence") or {}
        manifest_tests = int(manifest.get("tests_loaded") or 0)
        manifest_enabled = bool(manifest.get("enabled")) or manifest_tests > 0
        if selected_count:
            if manifest_enabled:
                findings.append(CheckFinding(
                    "pass",
                    "PR-TEST-SELECT-001",
                    "Patch manifest test selection available",
                    f"select_tests.py selected {selected_count} test candidate(s), including {manifest_tests} test(s) loaded from patch-edit-manifest.",
                ))
            else:
                findings.append(CheckFinding("pass", "PR-TEST-SELECT-001", "Dynamic test selection available", f"select_tests.py selected {selected_count} test candidate(s) from repo index."))
        else:
            if manifest_enabled and manifest_tests > 0:
                findings.append(CheckFinding(
                    "needs_changes",
                    "PR-TEST-SELECT-001",
                    "Patch manifest tests could not be selected",
                    f"patch-edit-manifest provided {manifest_tests} test path(s), but select_tests.py returned no selected tests.",
                    "Check that manifest required_tests / allowed_test_files are valid test paths and that select_tests.py v2.1+ is installed.",
                ))
            else:
                findings.append(CheckFinding("warning", "PR-TEST-SELECT-001", "Dynamic test selection found no precise tests", "select_tests.py ran successfully but did not select test candidates.", "Use fallback guidance and add a focused regression/unit test."))
    else:
        findings.append(CheckFinding("warning", "PR-TEST-SELECT-001", "Dynamic test selection unavailable", str(dynamic_test_plan.get("error") or "No dynamic test plan was produced."), str(dynamic_test_plan.get("suggestion") or "Run repo-index first or check scripts/select_tests.py.")))

    add_test_execution_findings(findings, normalized_test_execution)

    if is_bugfix:
        if tests_changed or has_test_report or has_executed_tests:
            findings.append(CheckFinding("pass", "PR-TEST-001", "Bugfix has test evidence", "Bugfix-like change includes tests, a test report, or executed selected-test evidence."))
        else:
            findings.append(CheckFinding("needs_changes", "PR-TEST-001", "Bugfix needs reproduction test", "Bugfix-like change does not include test files or a provided test report.", "Add a failing regression case first, or attach a test report with --test-report-file."))

    if code_changed and not tests_changed and not has_test_report and not has_executed_tests:
        findings.append(CheckFinding("warning", "PR-TEST-002", "Code changed without test evidence", "Code/IDL/config files changed but no tests or test report were found.", "Add relevant unit/regression tests or provide --test-report-file."))
    elif code_changed:
        findings.append(CheckFinding("pass", "PR-TEST-002", "Code change has test signal", "Tests changed or test report provided."))

    if user_visible:
        if docs_changed:
            findings.append(CheckFinding("pass", "PR-DOCS-001", "User-facing change has documentation signal", "Docs were changed."))
        else:
            findings.append(CheckFinding("warning", "PR-DOCS-001", "User-facing change may need docs", "Route/query suggests user-visible behavior, but no docs changed.", "Update docs/ or explain why docs are not required in the PR description."))

    if groups["idl"]:
        generated_signal = any("gen_" in p or "generated" in p.lower() or "gen_cpp" in p for p in changed_files)
        if generated_signal:
            findings.append(CheckFinding("pass", "PR-IDL-001", "IDL change has generated-code signal", "IDL and generated files appear to be updated."))
        else:
            findings.append(CheckFinding("needs_changes", "PR-IDL-001", "IDL change may need generated code", "Thrift/proto files changed but no generated-code path was detected.", "Regenerate affected FE/BE/Cloud code and include compatibility notes."))

    if any(normalize_token(m) == "nereids" for m in route["matched_modules"]):
        if route["candidate_root_cause_paths"]:
            findings.append(CheckFinding("manual", "PR-NEREIDS-001", "Nereids issue needs root-cause discrimination", "Candidate root-cause paths are present; do not assume a rule bug without evidence.", "Compare Nereids on/off results and EXPLAIN plans; check whether FE plan or BE execution is responsible."))
        if not tests_changed and not has_test_report and not has_executed_tests:
            findings.append(CheckFinding("needs_changes", "PR-NEREIDS-002", "Nereids change needs regression coverage", "Nereids-related change has no test signal.", "Add SQL regression case under regression-test/suites/ or provide test report."))

    if any(normalize_token(m) in {"be", "beexecution", "bevectorizedfunctions", "storageengine"} for m in route["matched_modules"]):
        findings.append(CheckFinding("manual", "PR-BE-001", "BE-related change needs runtime/stability review", "BE execution/storage/vectorized changes require memory, cancellation, resource, correctness, and performance review.", "Include targeted BE unit/regression test and mention profile/perf validation when relevant."))

    if not has_pr_description:
        findings.append(CheckFinding("warning", "PR-DESC-001", "PR description not provided", "No PR description file was provided, so What/Why/How/Test sections could not be checked.", "Pass --pr-description-file or generate PR description from this report."))
    else:
        required_sections = ["what", "why", "how", "test"]
        missing = [s for s in required_sections if s not in pr_description_text.lower()]
        if missing:
            findings.append(CheckFinding("warning", "PR-DESC-001", "PR description may be incomplete", f"Missing likely sections: {', '.join(missing)}.", "Use What / Why / How / Test format."))
        else:
            findings.append(CheckFinding("pass", "PR-DESC-001", "PR description has required sections", "Found What/Why/How/Test-like sections."))

    confidence = "high" if changed_files and route["matched_routes"] else "medium" if route["matched_routes"] else "low"
    readiness = determine_readiness(findings)
    file_summary = {key: len(value) for key, value in groups.items()}
    dynamic_selected_tests = dynamic_test_plan.get("selected_tests") if dynamic_test_plan.get("available") else {}
    suggested_pr_sections = {
        "what": "Summarize the changed Doris behavior and affected modules.",
        "why": "Explain the issue, requirement, or root cause being addressed.",
        "how": "Describe key implementation decisions and any compatibility considerations.",
        "tests": {
            "dynamic_selected_tests": dynamic_selected_tests or {},
            "knowledge_map_recommended_tests": route.get("recommended_tests", []),
            "fallback_guidance": dynamic_test_plan.get("fallback_guidance", []) if dynamic_test_plan.get("available") else [],
            "test_execution_report": normalized_test_execution,
        },
        "risks": route.get("risks", []),
        "review_rules": route.get("review_rules", []),
        "candidate_root_cause_paths": route.get("candidate_root_cause_paths", []),
    }
    return PRCheckReport(
        version=VERSION,
        readiness=readiness,
        confidence=confidence,
        changed_files_count=len(changed_files),
        file_summary=file_summary,
        route=route,
        findings=findings,
        suggested_pr_sections=suggested_pr_sections,
        dynamic_test_plan=dynamic_test_plan,
        test_execution_report=normalized_test_execution,
    )


def render_markdown(report: PRCheckReport) -> str:
    lines = [
        "# Doris PR Readiness Report",
        "",
        f"- Checker version: `{report.version}`",
        f"- Readiness: **{report.readiness}**",
        f"- Confidence: **{report.confidence}**",
        f"- Changed files: {report.changed_files_count}",
        "",
        "## File summary",
        "",
    ]
    for key, count in report.file_summary.items():
        lines.append(f"- {key}: {count}")

    route = report.route
    lines += ["", "## Route summary", ""]
    for title, key in (
        ("Matched modules", "matched_modules"),
        ("Matched patterns", "matched_patterns"),
        ("Recommended tests", "recommended_tests"),
        ("Required docs", "required_docs"),
        ("Risks", "risks"),
        ("Review rules", "review_rules"),
    ):
        values = route.get(key, [])
        lines.append(f"### {title}")
        if values:
            for value in values:
                lines.append(f"- `{value}`" if isinstance(value, str) else f"- `{json.dumps(value, ensure_ascii=False)}`")
        else:
            lines.append("- None")
        lines.append("")

    if route.get("candidate_root_cause_paths"):
        lines += ["## Candidate root cause paths", ""]
        for item in route["candidate_root_cause_paths"]:
            if isinstance(item, dict):
                lines.append(f"- **{item.get('id') or item.get('name', 'root_cause')}**: {item.get('description') or item.get('name', '')}")
                for evidence in as_list(item.get("required_evidence")):
                    lines.append(f"  - Evidence: {evidence}")
            else:
                lines.append(f"- `{item}`")
        lines.append("")

    plan = report.dynamic_test_plan or {}
    lines += ["## Dynamic selected tests", ""]
    if plan.get("available"):
        lines.append(f"- Selector version: `{plan.get('version', 'unknown')}`")
        lines.append(f"- Index dir: `{plan.get('index_dir', '')}`")
        inferred = plan.get("inferred_modules") or []
        lines.append("- Inferred modules: " + (", ".join(f"`{m}`" for m in inferred) if inferred else "none"))
        manifest = plan.get("patch_manifest_evidence") or {}
        if manifest:
            lines.append(f"- Patch manifest enabled: `{manifest.get('enabled')}`")
            lines.append(f"- Patch manifest tests loaded: `{manifest.get('tests_loaded', 0)}`")
            for status in as_list(manifest.get("status"))[:5]:
                lines.append(f"- Patch manifest status: `{status}`")
        lines.append("")
        selected = plan.get("selected_tests") or {}
        for tier in ("fast", "medium", "heavy"):
            items = selected.get(tier) or []
            lines.append(f"### {tier.title()} tests")
            if not items:
                lines.append("- None")
                lines.append("")
                continue
            for item in items:
                lines.append(f"- `{item.get('path')}` score={item.get('score')} confidence={item.get('confidence')}")
                if item.get("suggested_command"):
                    lines.append(f"  - Command: `{item.get('suggested_command')}`")
                if item.get("reasons"):
                    lines.append("  - Reasons: " + "; ".join(str(r) for r in item.get("reasons")[:5]))
            lines.append("")
        fallback = plan.get("fallback_guidance") or []
        if fallback:
            lines.append("### Fallback guidance")
            for item in fallback:
                lines.append(f"- {item.get('reason')}")
                if item.get("suggestion"):
                    lines.append(f"  - {item.get('suggestion')}")
            lines.append("")
    elif plan.get("enabled") is False:
        lines.append("- Dynamic test selection disabled.")
        lines.append("")
    else:
        lines.append(f"- Unavailable: {plan.get('error') or 'No dynamic test plan was produced.'}")
        if plan.get("suggestion"):
            lines.append(f"- Suggestion: {plan.get('suggestion')}")
        lines.append("")

    execution = report.test_execution_report or {}
    lines += ["## Executed selected tests", ""]
    if execution.get("available"):
        summary = execution.get("summary") or {}
        lines.append(f"- Runner version: `{execution.get('version', 'unknown')}`")
        lines.append(f"- Status: `{summary.get('status', 'unknown')}`")
        lines.append(f"- Dry run: `{str(execution.get('dry_run')).lower()}`")
        lines.append(f"- Tiers requested: {', '.join(str(x) for x in execution.get('tiers_requested') or []) or 'none'}")
        for key in ("total_candidates", "total_executed", "passed", "failed", "timeout", "skipped", "missing_command", "duration_sec"):
            if key in summary:
                lines.append(f"- {key}: `{summary.get(key)}`")
        if summary.get("failure_types"):
            lines.append("- failure_types:")
            for key, value in sorted((summary.get("failure_types") or {}).items()):
                lines.append(f"  - {key}: {value}")
        lines.append("")
        failed = execution.get("failed_results") or []
        if failed:
            lines.append("### Failed / problematic executions")
            for item in failed[:5]:
                failure = item.get("failure_summary") or {}
                lines.append(f"- `{item.get('status')}` {item.get('tier')}: `{item.get('path')}`")
                lines.append(f"  - Command: `{item.get('command')}`")
                lines.append(f"  - Log: `{item.get('log_file')}`")
                lines.append(f"  - Failure type: `{failure.get('type')}`")
                for err in as_list(failure.get("top_errors"))[:5]:
                    lines.append(f"  - Error: `{err}`")
            lines.append("")
        passed_items = execution.get("passed_results") or []
        if passed_items:
            lines.append("### Passed executions")
            for item in passed_items[:8]:
                lines.append(f"- `{item.get('tier')}`: `{item.get('path')}` duration={item.get('duration_sec')}s")
            lines.append("")
    else:
        lines.append("- No run_selected_tests.py execution report was provided.")
        lines.append("- Pass `--test-execution-report .skill-runs/test-runs/test-execution-report.json` to include executed test results.")
        lines.append("")

    lines += ["## Findings", ""]
    for finding in report.findings:
        lines.append(f"- **{finding.status.upper()}** `{finding.code}`: {finding.title}")
        lines.append(f"  - Detail: {finding.detail}")
        if finding.recommendation:
            lines.append(f"  - Recommendation: {finding.recommendation}")
    lines.append("")

    lines += ["## Suggested PR sections", ""]
    sections = report.suggested_pr_sections
    for key in ("what", "why", "how"):
        lines.append(f"### {key.capitalize()}")
        lines.append(str(sections.get(key, "")))
        lines.append("")
    lines.append("### Tests")
    tests_section = sections.get("tests")
    if isinstance(tests_section, dict):
        dyn = tests_section.get("dynamic_selected_tests") or {}
        if any(dyn.get(tier) for tier in ("fast", "medium", "heavy")):
            lines.append("Dynamic selected tests are listed above and should be used as the primary test plan.")
        km_tests = tests_section.get("knowledge_map_recommended_tests") or []
        if km_tests:
            lines.append("Knowledge-map recommended tests:")
            for item in as_list(km_tests):
                lines.append(f"- {item}")
        execution = tests_section.get("test_execution_report") or {}
        if execution.get("available"):
            summary = execution.get("summary") or {}
            lines.append(f"Executed selected tests: status={summary.get('status')}, passed={summary.get('passed')}, failed={summary.get('failed')}, timeout={summary.get('timeout')}.")
        fallback = tests_section.get("fallback_guidance") or []
        if fallback:
            lines.append("Fallback guidance:")
            for item in fallback:
                lines.append(f"- {item.get('suggestion') or item}")
    else:
        for item in as_list(tests_section):
            lines.append(f"- {item}")
    lines.append("")
    lines.append("### Risks")
    for item in as_list(sections.get("risks")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def render_json(report: PRCheckReport) -> str:
    data = asdict(report)
    data["findings"] = [asdict(f) for f in report.findings]
    return json.dumps(data, ensure_ascii=False, indent=2)


def report_to_artifact(report: PRCheckReport, args: argparse.Namespace, output_path: Path) -> Dict[str, Any]:
    data = asdict(report)
    data["findings"] = [asdict(f) for f in report.findings]
    knowledge_dir = Path(args.knowledge_map_dir).expanduser().resolve()
    return attach_artifact_metadata(
        data,
        schema_version=SCHEMA_VERSION,
        artifact_type="pr_check",
        producer_name="pr_check.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=[
            *(str(knowledge_dir / name) for name in KNOWLEDGE_FILES),
            args.changed_files_file,
            args.diff_file,
            args.test_report_file,
            args.test_execution_report,
            args.patch_edit_manifest,
            args.pr_description_file,
        ],
    )


def render_yaml(report: PRCheckReport) -> str:
    data = asdict(report)
    data["findings"] = [asdict(f) for f in report.findings]
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check Doris PR readiness using knowledge-map YAML files.")
    parser.add_argument("--knowledge-map-dir", default="knowledge-map", help="Directory containing the knowledge-map YAML files.")
    parser.add_argument("--repo-dir", default=None, help="Optional Doris git checkout used to collect git diff.")
    parser.add_argument("--base-ref", default=None, help="Git base ref for diff, e.g. origin/branch-3.1.")
    parser.add_argument("--staged", action="store_true", help="Check staged git changes in --repo-dir.")
    parser.add_argument("--query", default="", help="Natural language description, Issue title/body, or reviewer context.")
    parser.add_argument("--changed-files", nargs="*", default=[], help="Changed file paths, repo-relative.")
    parser.add_argument("--changed-files-file", default=None, help="File containing changed paths, one per line.")
    parser.add_argument("--diff-file", default=None, help="Patch/diff file to parse and inspect.")
    parser.add_argument("--test-report-file", default=None, help="Optional test report text file.")
    parser.add_argument("--test-execution-report", default=None, help="Optional JSON report from run_selected_tests.py.")
    parser.add_argument("--patch-edit-manifest", default=None, help="Optional patch-edit-manifest.json; forwarded to select_tests.py v2.1+ for manifest-priority test selection.")
    parser.add_argument("--pr-description-file", default=None, help="Optional PR description markdown/text file.")
    parser.add_argument("--index-dir", default=".generated/repo-index", help="Repo index directory generated by build_repo_index.py; used by select_tests.py.")
    parser.add_argument("--max-selected-tests", type=int, default=8, help="Max dynamic selected tests per tier.")
    parser.add_argument("--disable-dynamic-test-selection", action="store_true", help="Do not call select_tests.py; fall back to knowledge-map test hints only.")
    parser.add_argument("--format", choices=["markdown", "yaml", "json"], default="markdown", help="Output format.")
    parser.add_argument("--output", default=None, help="Output report path. Defaults to stdout.")
    parser.add_argument("--json-output", default=None, help="Optional structured JSON sidecar with artifact lineage metadata.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero for needs_changes or blocked readiness.")
    parser.add_argument("--print-version", action="store_true", help="Print checker version and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    knowledge_dir = Path(args.knowledge_map_dir).expanduser().resolve()
    km = load_knowledge_map(knowledge_dir)
    changed_files, diff_text = load_changed_files(args)
    test_report_text = read_text(Path(args.test_report_file)) if args.test_report_file else ""
    test_execution_report = read_json_file(Path(args.test_execution_report)) if args.test_execution_report else {}
    pr_description_text = read_text(Path(args.pr_description_file)) if args.pr_description_file else ""

    report = build_pr_report(
        km,
        args.query,
        changed_files,
        diff_text,
        test_report_text,
        pr_description_text,
        index_dir=args.index_dir,
        max_selected_tests=args.max_selected_tests,
        enable_dynamic_test_selection=not args.disable_dynamic_test_selection,
        test_execution_report=test_execution_report,
        patch_edit_manifest=args.patch_edit_manifest,
    )
    json_artifact: Optional[Dict[str, Any]] = None
    if args.format == "json":
        json_path = Path(args.output or args.json_output or "pr-check-report.json").expanduser().resolve()
        json_artifact = report_to_artifact(report, args, json_path)
        rendered = json.dumps(json_artifact, ensure_ascii=False, indent=2)
    elif args.format == "yaml":
        rendered = render_yaml(report)
    else:
        rendered = render_markdown(report)

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if args.format == "json" and json_artifact is not None:
            atomic_write_json(output_path, json_artifact)
        else:
            output_path.write_text(rendered, encoding="utf-8")
        print(f"PR check readiness: {report.readiness}")
        print(f"Report written to: {output_path}")
    else:
        print(rendered)

    if args.json_output:
        json_output = Path(args.json_output).expanduser().resolve()
        if not (args.format == "json" and args.output and Path(args.output).expanduser().resolve() == json_output):
            atomic_write_json(json_output, report_to_artifact(report, args, json_output))
        print(f"JSON report written to: {json_output}")

    if report.readiness == "blocked":
        return 1
    if args.strict and report.readiness in {"needs_changes", "blocked"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
