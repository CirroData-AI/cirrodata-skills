#!/usr/bin/env python3
"""Automatically discover and classify CirroData/Doris workflow failures from logs and reports."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import hashlib
import zipfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore

VERSION = "2026-08-25-v1.5-assertion-first-classification"
SCHEMA_VERSION = "cirrodata.failure-analysis/v1"
DEFAULT_MAX_BYTES = 512 * 1024
TEXT_EXTENSIONS = {".log", ".txt", ".md", ".out", ".err", ".json", ".yaml", ".yml", ".xml", ".csv"}
META_SUFFIXES = (".meta.json", "-meta.json", "_meta.json")
CATEGORY_ORDER = [
    "compile failure",
    "test selector issue",
    "environment issue",
    "validation incomplete",
    "planner exception",
    "runtime crash",
    "real regression failure",
    "selected tests failed",
    "unknown",
]
SEVERITY_ORDER = {"info": 0, "warning": 1, "failure": 2, "blocked": 3}

CATEGORY_ACTIONS = {
    "compile failure": "Fix compilation first, then rerun selected tests and regression evidence.",
    "test selector issue": "Fix the test/regression selector before continuing the patch loop.",
    "environment issue": "Stabilize the local environment or mark the candidate environment_missing; do not infer a source patch from this alone.",
    "validation incomplete": "Selected tests may have passed, but validation is incomplete; add or run targeted regression evidence before treating the patch as fully validated.",
    "planner exception": "Inspect FE planner/analyzer stack traces and map them to allowed patch files before patching.",
    "runtime crash": "Collect the complete crash stack trace and classify FE vs BE before attempting a patch.",
    "real regression failure": "Treat this as failing evidence unless contradicted by environment diagnostics; inspect expected/actual and related rule changes.",
    "selected tests failed": "Open selected-test logs and add a more specific classifier if this pattern recurs.",
    "unknown": "Manual inspection is required before the patch loop continues.",
    "none": "No failure signals were detected in the automatically discovered files.",
}

@dataclass
class Finding:
    category: str
    severity: str
    source: str
    signal: str
    summary: str
    evidence: List[str]
    recommended_next_action: str
    candidate: Optional[str] = None
    source_meta: Optional[Dict[str, Any]] = None

@dataclass
class SourceFile:
    path: str
    kind: str
    bytes_read: int
    truncated: bool
    meta: Optional[Dict[str, Any]] = None


def read_text(path: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> Tuple[str, bool, int]:
    try:
        data = path.read_bytes()
    except OSError:
        return "", False, 0
    truncated = len(data) > max_bytes
    data = data[:max_bytes]
    return data.decode("utf-8", errors="replace"), truncated, len(data)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def load_json(path: Path, max_bytes: int = 5 * 1024 * 1024) -> Optional[Any]:
    text, _, _ = read_text(path, max_bytes)
    try:
        return json.loads(text) if text.strip() else None
    except json.JSONDecodeError:
        return None


def safe_rel(path: Path) -> str:
    try:
        return str(path.resolve())
    except OSError:
        return str(path)


def should_scan_file(path: Path) -> bool:
    if path.name.startswith("."):
        return False
    if is_meta_file(path):
        return False
    if path.suffix.lower() in TEXT_EXTENSIONS:
        return True
    try:
        return path.stat().st_size <= DEFAULT_MAX_BYTES
    except OSError:
        return False


def is_meta_file(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(suffix) for suffix in META_SUFFIXES)


def default_scan_paths(run_dir: str) -> List[str]:
    root = Path(run_dir).expanduser()
    return [
        str(root / "logs"),
        str(root / "test-runs"),
        str(root / "evidence-candidates"),
    ]


def iter_files(paths: Sequence[Optional[str]]) -> Iterable[Path]:
    seen: set[str] = set()
    for raw in paths:
        if not raw:
            continue
        p = Path(raw).expanduser()
        if not p.exists():
            continue
        if p.is_file():
            if should_scan_file(p):
                key = safe_rel(p)
                if key not in seen:
                    seen.add(key)
                    yield p
        elif p.is_dir():
            for child in p.rglob("*"):
                if child.is_file() and should_scan_file(child):
                    key = safe_rel(child)
                    if key not in seen:
                        seen.add(key)
                        yield child


def candidate_meta_paths(path: Path) -> List[Path]:
    paths = [
        path.with_suffix(path.suffix + ".meta.json"),
        path.with_name(path.stem + ".meta.json"),
        path.with_name(path.name + ".meta.json"),
        path.with_name(path.name + "-meta.json"),
        path.with_name(path.stem + "-meta.json"),
        path.with_name(path.stem + "_meta.json"),
    ]
    # stdout/stderr siblings commonly share the same prefix.
    name = path.name
    for suffix in (".stdout.log", ".stderr.log", ".out", ".err", ".log"):
        if name.endswith(suffix):
            prefix = name[: -len(suffix)]
            paths.extend([path.with_name(prefix + ".meta.json"), path.with_name(prefix + "-meta.json"), path.with_name(prefix + "_meta.json")])
    dedup: List[Path] = []
    seen: set[str] = set()
    for item in paths:
        key = str(item)
        if key not in seen:
            seen.add(key)
            dedup.append(item)
    return dedup


def read_sidecar_meta(path: Path) -> Optional[Dict[str, Any]]:
    for meta_path in candidate_meta_paths(path):
        if meta_path.exists() and meta_path.is_file():
            data = load_json(meta_path)
            if isinstance(data, dict):
                data = dict(data)
                data.setdefault("meta_file", str(meta_path))
                return data
    return None


def snippet_lines(text: str, patterns: Sequence[str], max_lines: int = 6) -> List[str]:
    compiled = [re.compile(p, re.I) for p in patterns]
    out: List[str] = []
    for idx, line in enumerate(text.splitlines()):
        if any(p.search(line) for p in compiled):
            clean = line.strip()
            if clean:
                out.append((f"L{idx + 1}: " + clean)[:260])
            if len(out) >= max_lines:
                break
    return out


def meta_signal(meta: Optional[Dict[str, Any]]) -> str:
    if not meta:
        return ""
    parts: List[str] = []
    for key in ("command", "target", "related_target", "cwd", "exit_code", "returncode", "status"):
        if key in meta and meta.get(key) is not None:
            parts.append(f"{key}={meta.get(key)}")
    return "\n".join(parts)


def add_finding(
    findings: List[Finding],
    category: str,
    severity: str,
    source: str,
    signal: str,
    summary: str,
    evidence: List[str],
    action: Optional[str] = None,
    candidate: Optional[str] = None,
    source_meta: Optional[Dict[str, Any]] = None,
) -> None:
    findings.append(Finding(category, severity, source, signal, summary, evidence[:12], action or CATEGORY_ACTIONS.get(category, CATEGORY_ACTIONS["unknown"]), candidate, compact_meta(source_meta)))


def compact_meta(meta: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not meta:
        return None
    keep = {}
    for key in ("command", "cwd", "exit_code", "returncode", "start_time", "end_time", "duration_sec", "artifact_type", "related_target", "target", "meta_file"):
        if key in meta:
            keep[key] = meta[key]
    return keep or None



PASS_STATUSES = {"pass", "passed", "success", "ok", "not_reproduced"}
NON_FAILURE_STATUSES = PASS_STATUSES | {"skipped", "skip", "dry_run", "preflight_only"}
INCOMPLETE_STATUSES = {"no_candidates", "no_tests_executed", "no_candidate_executed"}
ENV_FAILURE_TYPES = {"toolchain_env_error", "environment", "environment_issue", "external_dependency", "timeout"}
COMPILE_FAILURE_TYPES = {"compile_error", "compilation_error", "build_error", "compile_failure"}


def norm_status(value: Any) -> str:
    return str(value or "").strip().lower().replace("-", "_")


def canonical_path(value: Any) -> str:
    if not value:
        return ""
    try:
        return str(Path(str(value)).expanduser().resolve())
    except OSError:
        return str(value)


def is_test_execution_report(data: Any) -> bool:
    return isinstance(data, dict) and isinstance(data.get("summary"), dict) and isinstance(data.get("results"), list) and "selected_tests_file" in data


def is_regression_batch_report(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    keys = set(data.keys())
    return bool({"candidates_executed", "candidates_requested", "evidence_file", "runner_cmd", "decision"}.intersection(keys)) and isinstance(data.get("results", []), list)


def is_structured_workflow_json(path: Path, data: Any) -> bool:
    name = path.name.lower()
    if name in {"test-execution-report.json", "regression-batch-execution-report.json", "failure-analysis.json"}:
        return True
    if is_test_execution_report(data) or is_regression_batch_report(data):
        return True
    if isinstance(data, dict) and any(k in data for k in ("schema_version", "artifact_type", "summary", "results", "status", "comparison", "result_comparison", "returncode")):
        return True
    return False


def collect_test_log_policy(files: Sequence[Path]) -> Tuple[set[str], set[str], set[str]]:
    """Return (logs_to_analyze, logs_to_ignore, report_markdown_to_ignore).

    If a current test-execution-report.json exists, it is the source of truth.
    Logs for passed/skipped tests are ignored. Logs under the same test-runs/logs
    directory that are not referenced by the current report are treated as stale
    and ignored to avoid previous-run false positives.
    """
    logs_to_analyze: set[str] = set()
    logs_to_ignore: set[str] = set()
    markdown_to_ignore: set[str] = set()
    log_dirs_with_report: set[str] = set()

    for path in files:
        if path.name != "test-execution-report.json":
            continue
        data = load_json(path)
        if not is_test_execution_report(data):
            continue
        markdown_to_ignore.add(canonical_path(path.with_suffix(".md")))
        log_dir = path.parent / "logs"
        log_dirs_with_report.add(canonical_path(log_dir))
        for result in data.get("results") or []:
            if not isinstance(result, dict):
                continue
            log_file = canonical_path(result.get("log_file"))
            if not log_file:
                continue
            status = norm_status(result.get("status"))
            if status in NON_FAILURE_STATUSES:
                logs_to_ignore.add(log_file)
            else:
                logs_to_analyze.add(log_file)

    if log_dirs_with_report:
        for path in files:
            cp = canonical_path(path)
            parent = canonical_path(path.parent)
            if parent in log_dirs_with_report and cp not in logs_to_analyze:
                logs_to_ignore.add(cp)
    return logs_to_analyze, logs_to_ignore, markdown_to_ignore


def collect_findings_from_test_execution_report(path: Path, data: Dict[str, Any], source_meta: Optional[Dict[str, Any]] = None) -> List[Finding]:
    findings: List[Finding] = []
    source = str(path)
    summary = data.get("summary") or {}
    status = norm_status(summary.get("status"))
    total_executed = int(summary.get("total_executed") or 0)
    failed = int(summary.get("failed") or 0)
    timeout = int(summary.get("timeout") or 0)
    missing_command = int(summary.get("missing_command") or 0)

    if status in PASS_STATUSES and failed == 0 and timeout == 0 and missing_command == 0:
        return []
    if status in {"dry_run", "preflight_only"}:
        add_finding(findings, "validation incomplete", "warning", source, status, "Selected tests were not executed; this is not a source failure, but validation remains incomplete.", [f"status={status}", f"total_executed={total_executed}"], None, None, source_meta)
        return findings
    if status == "no_tests_executed" or total_executed == 0:
        add_finding(findings, "validation incomplete", "warning", source, status or "no_tests_executed", "No selected tests were executed; validation is incomplete.", [f"status={status}", f"total_executed={total_executed}"], None, None, source_meta)
        return findings

    for result in data.get("results") or []:
        if not isinstance(result, dict):
            continue
        rstatus = norm_status(result.get("status"))
        if rstatus in NON_FAILURE_STATUSES:
            continue
        candidate = str(result.get("path") or result.get("name") or "") or None
        rc = result.get("returncode")
        failure_summary = result.get("failure_summary") or {}
        ftype = norm_status(failure_summary.get("type"))
        top_errors = [str(x) for x in (failure_summary.get("top_errors") or [])[:6]]
        hints = [str(x) for x in (failure_summary.get("hints") or [])[:4]]
        evidence = [f"status={rstatus}", f"returncode={rc}", f"failure_type={ftype or 'unknown'}"] + top_errors + hints
        if rstatus == "missing_command" or ftype == "missing_command":
            add_finding(findings, "test selector issue", "blocked", source, "missing selected-test command", "A selected test had no runnable command.", evidence, None, candidate, source_meta)
        elif ftype in COMPILE_FAILURE_TYPES or "compile" in ftype or "build_error" in ftype:
            add_finding(findings, "compile failure", "blocked", source, ftype or rstatus, "A selected test could not be trusted because its build or compilation failed.", evidence, None, candidate, source_meta)
        elif rstatus == "timeout" or ftype in ENV_FAILURE_TYPES or "env" in ftype or "dependency" in ftype:
            add_finding(findings, "environment issue", "warning", source, ftype or rstatus, "Selected test failure appears related to local toolchain/environment rather than the source patch.", evidence, None, candidate, source_meta)
        elif "assertion" in ftype or ftype in {"result_mismatch", "wrong_result"}:
            add_finding(findings, "real regression failure", "failure", source, ftype, "A selected test assertion failed and represents source-validation evidence.", evidence, None, candidate, source_meta)
        else:
            add_finding(findings, "selected tests failed", "failure", source, ftype or rstatus or "selected test failed", "A selected test failed and must be inspected before continuing the patch loop.", evidence, None, candidate, source_meta)
    return findings


def collect_findings_from_regression_batch_report(path: Path, data: Dict[str, Any], source_meta: Optional[Dict[str, Any]] = None) -> List[Finding]:
    findings: List[Finding] = []
    source = str(path)
    results = data.get("results") or []
    candidates_executed = int(data.get("candidates_executed") or len(results) or 0)
    if candidates_executed == 0:
        add_finding(findings, "validation incomplete", "warning", source, "no regression candidates", "No post-patch regression candidates were available. This is not a source failure, but regression validation is incomplete.", ["candidates_executed=0", f"decision={data.get('decision', '')}"], None, None, source_meta)
        return findings
    return collect_findings_from_regression_items(path, results, source_meta)


def collect_findings_from_regression_items(path: Path, data: Any, source_meta: Optional[Dict[str, Any]] = None) -> List[Finding]:
    findings: List[Finding] = []

    def walk(obj: Any) -> Iterable[Dict[str, Any]]:
        if isinstance(obj, dict):
            if any(k in obj for k in ("status", "comparison", "result_comparison", "suite_name", "suite_path", "returncode", "stdout", "stderr", "log_path", "combined_log")):
                yield obj
            for v in obj.values():
                yield from walk(v)
        elif isinstance(obj, list):
            for item in obj:
                yield from walk(item)

    for item in walk(data):
        candidate = candidate_name_from_obj(item)
        status = norm_status(item.get("status") or item.get("reproduction_status"))
        comparison = norm_status(item.get("comparison") or item.get("result_comparison"))
        rc = item.get("returncode")
        combined = "\n".join(str(item.get(k, "")) for k in ("status", "comparison", "result_comparison", "summary", "error", "stdout", "stderr", "log_excerpt", "tail"))
        source = str(path)
        if status in NON_FAILURE_STATUSES or comparison == "candidate_passed":
            continue
        if status in INCOMPLETE_STATUSES or comparison in {"no_regression_candidates_found", "no_candidate_executed"}:
            add_finding(findings, "validation incomplete", "warning", source, comparison or status, f"Regression validation is incomplete for {candidate or 'this run'}.", [f"status={status}", f"comparison={comparison}", f"returncode={rc}"], None, candidate, source_meta)
        elif status == "environment_missing" or comparison in {"environment_or_external_dependency", "runner_selector_matched_zero_suites", "runner_selector_matched_multiple_suites"}:
            category = "test selector issue" if "selector" in comparison else "environment issue"
            signal = comparison or status
            add_finding(findings, category, "blocked" if category == "test selector issue" else "warning", source, signal, f"Regression candidate {candidate or ''} ended as {status}/{comparison}.", [f"status={status}", f"comparison={comparison}", f"returncode={rc}"], None, candidate, source_meta)
        elif status or comparison or rc not in (None, 0, "0"):
            text_findings = classify_text(source, combined, candidate, source_meta)
            if text_findings:
                findings.extend(text_findings)
            else:
                add_finding(findings, "real regression failure", "failure", source, status or comparison or "nonzero returncode", f"Regression candidate {candidate or ''} failed or returned a non-pass status.", [f"status={status}", f"comparison={comparison}", f"returncode={rc}"], None, candidate, source_meta)
    return findings

def classify_meta(source: str, meta: Optional[Dict[str, Any]]) -> List[Finding]:
    if not meta:
        return []
    findings: List[Finding] = []
    rc = meta.get("exit_code", meta.get("returncode"))
    command = str(meta.get("command", ""))
    target = str(meta.get("target") or meta.get("related_target") or "")
    artifact_type = str(meta.get("artifact_type", ""))
    meta_text = meta_signal(meta)
    try:
        nonzero = rc is not None and int(rc) != 0
    except (TypeError, ValueError):
        nonzero = bool(rc) and str(rc) not in {"0", "success", "pass"}
    if nonzero:
        lower = " ".join([command, target, artifact_type]).lower()
        if any(tok in lower for tok in ("compile", "build", "mvn", "ninja", "cmake")):
            add_finding(findings, "compile failure", "blocked", source, "nonzero compile/build command", "A compile/build command returned a non-zero exit code.", [meta_text], None, None, meta)
        elif any(tok in lower for tok in ("regression", "test", "selected")):
            add_finding(findings, "selected tests failed", "failure", source, "nonzero test command", "A test/regression command returned a non-zero exit code.", [meta_text], None, None, meta)
        else:
            add_finding(findings, "unknown", "failure", source, "nonzero command", "A workflow command returned a non-zero exit code but no specific category matched yet.", [meta_text], None, None, meta)
    return findings


def classify_text(source: str, text: str, candidate: Optional[str] = None, source_meta: Optional[Dict[str, Any]] = None) -> List[Finding]:
    findings: List[Finding] = []
    lower = text.lower()
    if re.search(r"\btest\s+0\s+suites\b|matched\s+zero\s+suites|runner_selector_matched_zero_suites", text, re.I):
        add_finding(findings, "test selector issue", "blocked", source, "runner matched zero suites", "Regression runner selector matched zero suites.", snippet_lines(text, [r"Test\s+0\s+suites", r"runner_selector_matched_zero_suites", r"matched\s+zero\s+suites"]), "Fix the runner selector. Prefer `bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}` and rerun dry-run first.", candidate, source_meta)
    if re.search(r"\btest\s+([2-9]|[1-9][0-9]+)\s+suites\b|runner_selector_matched_multiple_suites|matched\s+multiple\s+suites", text, re.I):
        add_finding(findings, "test selector issue", "blocked", source, "runner matched multiple suites", "Regression runner selector matched more than one suite.", snippet_lines(text, [r"Test\s+\d+\s+suites", r"runner_selector_matched_multiple_suites", r"matched\s+multiple\s+suites"]), "Make the selector unique. Use directory plus suite name, then rerun evidence collection.", candidate, source_meta)
    if re.search(r"\b(compilation failed|compilation error|compile failed|build failed|failed to compile|cannot find symbol|javac.*error|maven.*compilation failure|cmake error|ninja: build stopped|make: \*\*\*)", text, re.I):
        add_finding(findings, "compile failure", "blocked", source, "compile/build failure", "Build or compilation failed before tests could be trusted.", snippet_lines(text, [r"compilation failed", r"compilation error", r"compile failed", r"build failed", r"cannot find symbol", r"javac.*error", r"cmake error", r"ninja: build stopped", r"make: \*\*\*"]), None, candidate, source_meta)
    if re.search(r"\b(environment_missing|environment_or_external_dependency|connection refused|failed to connect|no alive backends|table .* doesn't exist|unknown database|database .* doesn't exist|permission denied|access denied|timeout|timed out|port .* already in use|no such file or directory)\b", text, re.I):
        add_finding(findings, "environment issue", "warning", source, "environment or external dependency", "Failure appears related to environment, setup, connectivity, missing dependency, or timeout.", snippet_lines(text, [r"environment_missing", r"environment_or_external_dependency", r"connection refused", r"failed to connect", r"no alive backends", r"doesn't exist", r"permission denied", r"timed out", r"port .* already in use", r"no such file"]), None, candidate, source_meta)
    if re.search(r"\b(planner exception|analysisexception|analysis exception|nereids.*exception|cascades.*exception|memo.*exception|rule .* exception|java\.lang\.illegalstateexception|java\.lang\.nullpointerexception|nullpointerexception)\b", text, re.I):
        add_finding(findings, "planner exception", "failure", source, "planner/analysis exception", "Planner, analyzer, or Nereids rule threw an exception.", snippet_lines(text, [r"planner exception", r"AnalysisException", r"Nereids.*Exception", r"Cascades.*Exception", r"NullPointerException", r"IllegalStateException"]), None, candidate, source_meta)
    if re.search(r"\b(segmentation fault|sigsegv|sigabrt|core dumped|be crash|backend crash|fatal signal|crash)\b|ERROR:\s*AddressSanitizer|SUMMARY:\s*AddressSanitizer|AddressSanitizer:DEADLYSIGNAL", text, re.I):
        add_finding(findings, "runtime crash", "failure", source, "runtime crash", "Runtime appears to have crashed or emitted a fatal signal/ASAN report.", snippet_lines(text, [r"segmentation fault", r"SIGSEGV", r"SIGABRT", r"core dumped", r"BE crash", r"fatal signal", r"AddressSanitizer", r"crash"]), None, candidate, source_meta)
    if re.search(r"\b(assertion failed|assertionfailederror|result mismatch|qt .* failed|query result.*different|expected.*actual|expected:.*but was:|wrong result|failed\s+[1-9]\d*\s+suites)\b", text, re.I):
        add_finding(findings, "real regression failure", "failure", source, "regression/test assertion failure", "A regression or query assertion failure was detected.", snippet_lines(text, [r"assertion failed", r"AssertionFailedError", r"result mismatch", r"qt .* failed", r"expected.*actual", r"expected:.*but was:", r"wrong result", r"failed\s+[1-9]\d*\s+suites"]), None, candidate, source_meta)
    if re.search(r"\b(selected tests failed|test execution failed|\bfailed\b|\berror\b)", text, re.I) and not findings and "all suites success" not in lower:
        add_finding(findings, "selected tests failed", "failure", source, "generic test failure", "A selected test failure was detected, but no more specific category matched.", snippet_lines(text, [r"selected tests failed", r"test execution failed", r"failed", r"error"]), None, candidate, source_meta)
    return findings


def candidate_name_from_obj(obj: Dict[str, Any]) -> Optional[str]:
    for key in ("suite_name", "candidate", "name", "suite", "path", "suite_path"):
        if obj.get(key):
            return str(obj[key])
    return None


def collect_findings_from_regression_json(path: Path, source_meta: Optional[Dict[str, Any]] = None) -> List[Finding]:
    data = load_json(path)
    if data is None:
        return []
    if is_test_execution_report(data):
        return collect_findings_from_test_execution_report(path, data, source_meta)
    if is_regression_batch_report(data):
        return collect_findings_from_regression_batch_report(path, data, source_meta)
    return collect_findings_from_regression_items(path, data, source_meta)


def collect_findings_from_files(files: Sequence[Path], max_bytes: int) -> Tuple[List[Finding], List[SourceFile]]:
    findings: List[Finding] = []
    sources: List[SourceFile] = []
    seen: set[str] = set()
    files = list(files)
    test_logs_to_analyze, test_logs_to_ignore, markdown_to_ignore = collect_test_log_policy(files)

    for path in files:
        key = safe_rel(path)
        if key in seen:
            continue
        seen.add(key)
        canonical = canonical_path(path)
        if canonical in markdown_to_ignore:
            sources.append(SourceFile(str(path), "structured_report_markdown_ignored", 0, False, None))
            continue
        if canonical in test_logs_to_ignore and canonical not in test_logs_to_analyze:
            kind = "passed_or_stale_test_log_ignored"
            sources.append(SourceFile(str(path), kind, 0, False, None))
            continue

        text, truncated, bytes_read = read_text(path, max_bytes)
        if not text:
            continue
        kind = "json_report" if path.suffix.lower() == ".json" else "log"
        meta = read_sidecar_meta(path)
        sources.append(SourceFile(str(path), kind, bytes_read, truncated, compact_meta(meta)))
        findings.extend(classify_meta(str(path), meta))

        if path.suffix.lower() == ".json":
            data = load_json(path)
            findings.extend(collect_findings_from_regression_json(path, meta))
            if is_structured_workflow_json(path, data):
                continue
        findings.extend(classify_text(str(path), text, None, meta))
    return findings, sources


def dedupe_findings(findings: Sequence[Finding]) -> List[Finding]:
    seen = set()
    out: List[Finding] = []
    for f in findings:
        key = (f.category, f.source, f.signal, f.candidate, tuple(f.evidence[:3]))
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def choose_dominant_category(findings: Sequence[Finding]) -> str:
    if not findings:
        return "none"
    def score(f: Finding) -> Tuple[int, int]:
        category_rank = CATEGORY_ORDER.index(f.category) if f.category in CATEGORY_ORDER else 99
        severity_rank = -SEVERITY_ORDER.get(f.severity, 0)
        return (category_rank, severity_rank)
    return sorted(findings, key=score)[0].category


def summarize(findings: Sequence[Finding]) -> Dict[str, Any]:
    by_category = {cat: 0 for cat in CATEGORY_ORDER}
    by_severity: Dict[str, int] = {}
    for f in findings:
        by_category[f.category] = by_category.get(f.category, 0) + 1
        by_severity[f.severity] = by_severity.get(f.severity, 0) + 1
    dominant = choose_dominant_category(findings)
    if not findings:
        return {
            "overall_status": "pass",
            "status": "pass",
            "dominant_category": "none",
            "primary_category": "none",
            "recommended_next_action": CATEGORY_ACTIONS["none"],
            "by_category": by_category,
            "by_severity": by_severity,
            "decision": "No failure signals were detected in the automatically discovered files.",
        }
    max_sev = max(SEVERITY_ORDER.get(f.severity, 0) for f in findings)
    status = "blocked" if max_sev >= 3 else "failure" if max_sev >= 2 else "warning"
    if dominant in {"compile failure", "test selector issue", "environment issue"}:
        decision = "Do not continue patch loop until this pre-patch or infrastructure blocker is resolved."
    elif dominant == "validation incomplete":
        decision = "Selected tests may have passed, but regression validation is incomplete; do not mark the patch fully validated yet."
    elif dominant in {"planner exception", "runtime crash", "real regression failure", "selected tests failed"}:
        decision = "Patch loop may continue only if patch permission is allowed and the failure maps to allowed files."
    else:
        decision = "Manual inspection required before patch loop continues."
    return {
        "overall_status": status,
        "status": status,
        "dominant_category": dominant,
        "primary_category": dominant,
        "recommended_next_action": CATEGORY_ACTIONS.get(dominant, CATEGORY_ACTIONS["unknown"]),
        "by_category": by_category,
        "by_severity": by_severity,
        "decision": decision,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# CirroData Failure Analysis",
        "",
        f"- Analyzer version: `{report['analyzer']['version']}`",
        f"- Generated at: `{report['analyzer']['generated_at']}`",
        f"- Overall status: `{s['overall_status']}`",
        f"- Dominant category: `{s['dominant_category']}`",
        f"- Recommended next action: {s['recommended_next_action']}",
        f"- Decision: {s['decision']}",
        "",
        "## Counts",
        "",
    ]
    if any(s["by_category"].values()):
        lines.extend([f"- {k}: `{v}`" for k, v in s["by_category"].items() if v])
    else:
        lines.append("- No failure categories detected")
    lines += ["", "## Findings", ""]
    if not report.get("findings"):
        lines.append("No findings.")
    else:
        for idx, f in enumerate(report["findings"], 1):
            lines += [
                f"### {idx}. {f['category']}",
                "",
                f"- Severity: `{f['severity']}`",
                f"- Signal: `{f['signal']}`",
                f"- Source: `{f['source']}`",
            ]
            if f.get("candidate"):
                lines.append(f"- Candidate: `{f['candidate']}`")
            if f.get("source_meta"):
                lines.append("- Source meta:")
                for mk, mv in f["source_meta"].items():
                    lines.append(f"  - {mk}: `{mv}`")
            lines += [
                f"- Summary: {f['summary']}",
                f"- Recommended next action: {f['recommended_next_action']}",
                "",
                "Evidence:",
            ]
            lines.extend([f"- `{e}`" for e in (f.get("evidence") or [])] or ["- None captured"])
            lines.append("")
    lines += ["## Scanned sources", ""]
    if report.get("sources"):
        for source in report["sources"]:
            suffix = " truncated" if source.get("truncated") else ""
            meta = " + meta" if source.get("meta") else ""
            lines.append(f"- `{source['path']}` ({source['kind']}, {source['bytes_read']} bytes{suffix}{meta})")
    else:
        lines.append("- No existing input files were found.")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Automatically discover and classify CirroData/Doris workflow failures from logs and reports.")
    p.add_argument("--print-version", action="store_true")
    p.add_argument("--run-dir", default=".skill-runs", help="Root run directory used for automatic discovery.")
    p.add_argument("--logs-dir", default=None, help="Defaults to <run-dir>/logs.")
    p.add_argument("--test-runs-dir", default=None, help="Defaults to <run-dir>/test-runs.")
    p.add_argument("--evidence-dir", default=None, help="Defaults to <run-dir>/evidence-candidates.")
    p.add_argument("--compile-log", action="append", default=[], help="Optional fallback/debug compile logs; normal workflow should write under .skill-runs/logs.")
    p.add_argument("--regression-log", action="append", default=[], help="Optional fallback/debug regression logs.")
    p.add_argument("--extra-log", action="append", default=[], help="Optional external CI logs or additional log directories.")
    p.add_argument("--output-json", default=".skill-runs/failure-analysis.json")
    p.add_argument("--output-md", default=".skill-runs/failure-analysis.md")
    p.add_argument("--max-bytes-per-file", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--strict", action="store_true", help="Return non-zero when failure/blocker findings are detected.")
    return p.parse_args(argv)


def build_input_paths(args: argparse.Namespace) -> List[Optional[str]]:
    root = Path(args.run_dir).expanduser()
    inputs: List[Optional[str]] = [
        args.logs_dir or str(root / "logs"),
        args.test_runs_dir or str(root / "test-runs"),
        args.evidence_dir or str(root / "evidence-candidates"),
    ]
    inputs.extend(args.compile_log or [])
    inputs.extend(args.regression_log or [])
    inputs.extend(args.extra_log or [])
    return inputs


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    inputs = build_input_paths(args)
    output_json = Path(args.output_json).expanduser().resolve()
    output_md = Path(args.output_md).expanduser().resolve()
    files = [path for path in iter_files(inputs) if path.resolve() not in {output_json, output_md}]
    findings, sources = collect_findings_from_files(files, args.max_bytes_per_file)
    findings = dedupe_findings(findings)
    summary = summarize(findings)
    report = {
        "artifact_type": "cirrodata_failure_analysis",
        "analyzer": {
            "name": "failure_log_analyzer.py",
            "version": VERSION,
            "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        },
        "inputs": {
            "run_dir": args.run_dir,
            "auto_discovery_dirs": inputs[:3],
            "compile_log": args.compile_log,
            "regression_log": args.regression_log,
            "extra_log": args.extra_log,
            "files_discovered": len(files),
        },
        "summary": summary,
        "overall_status": summary["overall_status"],
        "dominant_category": summary["dominant_category"],
        "recommended_next_action": summary["recommended_next_action"],
        "findings": [asdict(f) for f in findings],
        "sources": [asdict(s) for s in sources],
        "log_sources_scanned": [s.path for s in sources],
    }
    report = attach_artifact_metadata(
        report,
        schema_version=SCHEMA_VERSION,
        artifact_type="failure_analysis",
        producer_name="failure_log_analyzer.py",
        producer_version=VERSION,
        output_path=output_json,
        parent_paths=[source.path for source in sources],
    )
    atomic_write_json(output_json, report)
    write_text(Path(args.output_md).expanduser(), render_markdown(report))
    print(f"Failure analyzer version: {VERSION}")
    print(f"Overall status: {summary['overall_status']}")
    print(f"Dominant category: {summary['dominant_category']}")
    print(f"Recommended next action: {summary['recommended_next_action']}")
    print(f"Findings: {len(findings)}")
    print(f"Sources scanned: {len(sources)}")
    print(f"JSON report written to: {Path(args.output_json).expanduser().resolve()}")
    print(f"Markdown report written to: {Path(args.output_md).expanduser().resolve()}")
    return 1 if args.strict and summary["overall_status"] in {"blocked", "failure"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
