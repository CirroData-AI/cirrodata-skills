#!/usr/bin/env python3
"""
Collect reproduction evidence by running Doris regression Groovy tests directly.

This is the regression-runner companion to collect_sql_evidence.py.  It does not
try to re-implement the Doris regression DSL.  Instead, it selects top-N Groovy
cases from a context pack, invokes the Doris regression framework, classifies the
result, and writes an evidence.yaml plus batch reports.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import textwrap
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text  # type: ignore

VERSION = "2026-07-15-v1.1-artifact-lineage"
EVIDENCE_SCHEMA_VERSION = "cirrodata.evidence/v1"
REPORT_SCHEMA_VERSION = "cirrodata.regression-evidence-report/v1"

STATUS_REPRODUCED = "reproduced"
STATUS_NOT_REPRODUCED = "not_reproduced"
STATUS_ENV_MISSING = "environment_missing"
STATUS_CANDIDATE_FAILURE = "reproduced_candidate_failure"
STATUS_TIMEOUT = "environment_missing"
STATUS_SKIPPED = "skipped"
STATUS_NO_CANDIDATES = "no_candidates"

RESULT_MISMATCH_PATTERNS = [
    r"result\s*(?:mismatch|different|diff)",
    r"expected\s*[:=].*actual\s*[:=]",
    r"actual\s*[:=].*expected\s*[:=]",
    r"qt[_\w-]*.*(?:failed|mismatch)",
    r"order_qt[_\w-]*.*(?:failed|mismatch)",
    r"wrong\s+result",
    r"different\s+result",
    r"check\s+failed",
    r"AssertionError.*expected",
    r"junit.*comparisonfailure",
]

ENV_MISSING_PATTERNS = [
    r"connection\s+refused",
    r"could\s+not\s+connect",
    r"no\s+alive\s+backends",
    r"failed\s+to\s+connect",
    r"unknown\s+host",
    r"access\s+denied",
    r"no\s+database\s+selected",
    r"database\s+.*\s+does\s+not\s+exist",
    r"table\s+.*\s+does\s+not\s+exist",
    r"unknown\s+table",
    r"unknown\s+database",
    r"stream\s*load.*(?:failed|error)",
    r"broker.*(?:not\s+found|failed|error)",
    r"hdfs|s3|cos|oss",
    r"timeout",
    r"timed\s+out",
    r"fe\s+is\s+not\s+ready",
]


ZERO_SUITES_PATTERNS = [
    r"Test\s+0\s+suites",
    r"0\s+suites,\s+failed\s+0\s+suites",
]

PLANNER_RUNTIME_FAILURE_PATTERNS = [
    r"NullPointerException",
    r"ClassCastException",
    r"IllegalStateException",
    r"AnalysisException",
    r"PlannerException",
    r"SemanticException",
    r"nereids",
    r"stacktrace",
    r"java\.lang\.",
]


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def safe_rel(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def slugify_path(path: str) -> str:
    s = Path(path).stem
    s = re.sub(r"[^A-Za-z0-9_.-]+", "_", s).strip("_")
    return s or "candidate"


def iter_strings(obj: Any) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                yield k
            yield from iter_strings(v)
    elif isinstance(obj, list):
        for x in obj:
            yield from iter_strings(x)


def extract_groovy_paths_from_context(context: Any) -> List[str]:
    """Find regression-test .groovy paths from arbitrary context-pack JSON."""
    counts: "OrderedDict[str, int]" = OrderedDict()
    pat = re.compile(r"(?:^|[\s'\"`(])((?:regression-test/)?suites/[^\s'\"`:)]+?\.groovy|regression-test/suites/[^\s'\"`:)]+?\.groovy)")
    for s in iter_strings(context):
        for m in pat.finditer(s):
            p = safe_rel(m.group(1))
            if p.startswith("suites/"):
                p = "regression-test/" + p
            if p.startswith("regression-test/suites/") and p.endswith(".groovy"):
                counts[p] = counts.get(p, 0) + 1
    # Preserve first-seen ordering but prefer paths with higher repeat counts.
    indexed = [(i, p, c) for i, (p, c) in enumerate(counts.items())]
    indexed.sort(key=lambda x: (-x[2], x[0]))
    return [p for _, p, _ in indexed]


def load_manual_candidates(path: Optional[Path]) -> List[str]:
    if not path:
        return []
    out: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("suites/"):
            line = "regression-test/" + line
        out.append(safe_rel(line))
    return out


def merge_candidates(*lists: List[str]) -> List[str]:
    seen = set()
    out = []
    for lst in lists:
        for p in lst:
            p = safe_rel(p)
            if p.startswith("suites/"):
                p = "regression-test/" + p
            if not p.endswith(".groovy"):
                continue
            if p not in seen:
                seen.add(p)
                out.append(p)
    return out


def suite_name_from_path(path: str) -> str:
    return Path(path).stem


def suite_selector(path: str, style: str) -> str:
    """Return selector for runner command.

    Doris regression runners vary by branch/setup:
    - some accept only suite name: push_down_count_distinct_through_join_one_side
    - some accept path under suites: nereids_rules_p0/eager_aggregate/foo
    - some accept suites-prefixed path: suites/nereids_rules_p0/eager_aggregate/foo
    We expose all forms as placeholders so callers can choose the selector that
    really matches exactly one suite in their environment.
    """
    rel = safe_rel(path)
    if style == "file":
        return rel
    if style == "suite_path":
        # suites-prefixed path without .groovy
        if rel.startswith("regression-test/suites/"):
            rel = rel[len("regression-test/"):]
        if rel.endswith(".groovy"):
            rel = rel[:-len(".groovy")]
        return rel
    if style == "suite_rel":
        # path below suites/ without .groovy
        if rel.startswith("regression-test/suites/"):
            rel = rel[len("regression-test/suites/"):]
        elif rel.startswith("suites/"):
            rel = rel[len("suites/"):]
        if rel.endswith(".groovy"):
            rel = rel[:-len(".groovy")]
        return rel
    if style == "suite_name":
        return suite_name_from_path(rel)
    return rel




def suite_dir_from_path(path: str, style: str = "repo") -> str:
    """Return the directory containing a .groovy suite.

    - style=repo: regression-test/suites/foo/bar
    - style=rel:  foo/bar
    Doris run-regression-test.sh documents `-d regression-test/suites/demo`
    as a repo-root relative directory selector, so {suite_dir} uses style=repo.
    """
    rel = safe_rel(path)
    d = str(Path(rel).parent).replace("\\", "/")
    if style == "rel":
        if d.startswith("regression-test/suites/"):
            return d[len("regression-test/suites/"):]
        if d.startswith("suites/"):
            return d[len("suites/"):]
    return d

def find_default_runner(repo_dir: Path) -> Tuple[Optional[str], str]:
    """Return a conservative default runner template and cwd mode.

    The user can override with --runner-cmd.  We prefer commands that are common in
    Doris checkouts, but keep this explicit and inspectable through --dry-run.
    """
    candidates = [
        (repo_dir / "regression-test" / "run-regression-test.sh", "bash regression-test/run-regression-test.sh --run {suite_name}", "repo"),
        (repo_dir / "run-regression-test.sh", "bash run-regression-test.sh --run {suite_name}", "repo"),
        (repo_dir / "regression-test" / "run.sh", "bash regression-test/run.sh --run {suite_name}", "repo"),
    ]
    for script, tmpl, cwd in candidates:
        if script.exists():
            return tmpl, cwd
    return None, "repo"


def build_command(template: str, candidate: str, repo_dir: Path, output_dir: Path) -> List[str]:
    values = {
        "candidate": safe_rel(candidate),
        "candidate_abs": str((repo_dir / candidate).resolve()),
        "suite": suite_name_from_path(candidate),
        "suite_name": suite_name_from_path(candidate),
        "suite_path": suite_selector(candidate, "suite_path"),
        "suite_rel": suite_selector(candidate, "suite_rel"),
        "suite_dir": suite_dir_from_path(candidate, "repo"),
        "suite_dir_rel": suite_dir_from_path(candidate, "rel"),
        "file": safe_rel(candidate),
        "file_abs": str((repo_dir / candidate).resolve()),
        "repo_dir": str(repo_dir.resolve()),
        "output_dir": str(output_dir.resolve()),
    }
    try:
        rendered = template.format(**values)
    except KeyError as e:
        raise SystemExit(f"ERROR: unknown placeholder in --runner-cmd: {e}")
    return shlex.split(rendered)


def parse_test_summary(text: str) -> Optional[Tuple[int, int, int, int]]:
    """Return (total, failed, fatal, skipped) parsed from Doris regression log."""
    m = re.search(
        r"Test\s+(\d+)\s+suites,\s+failed\s+(\d+)\s+suites,\s+fatal\s+(\d+)\s+scripts,\s+skipped\s+(\d+)\s+scripts",
        text,
        flags=re.IGNORECASE,
    )
    if not m:
        return None
    return tuple(int(x) for x in m.groups())  # type: ignore[return-value]


def classify_output(returncode: int, timed_out: bool, text: str) -> Tuple[str, str, List[str]]:
    lower_text = text.lower()
    matches: List[str] = []
    if timed_out:
        return STATUS_ENV_MISSING, "timeout", ["timeout"]

    summary = parse_test_summary(text)
    if summary is not None:
        total, failed, fatal, skipped = summary
        if total == 0:
            return STATUS_ENV_MISSING, "runner_selector_matched_zero_suites", ["Test 0 suites"]
        if total > 1:
            # A suite_name selector may match multiple files with the same suite name in different directories.
            # Treat this as selector ambiguity rather than valid evidence for a single candidate.
            return STATUS_ENV_MISSING, "runner_selector_matched_multiple_suites", [f"Test {total} suites"]
        # Exactly one suite ran. Use the actual result below.
        if failed == 0 and fatal == 0 and returncode == 0:
            return STATUS_NOT_REPRODUCED, "candidate_passed", []

    zero_suite_matches = []
    for p in ZERO_SUITES_PATTERNS:
        if re.search(p, text, flags=re.IGNORECASE | re.DOTALL):
            zero_suite_matches.append(p)
    if zero_suite_matches:
        return STATUS_ENV_MISSING, "runner_selector_matched_zero_suites", zero_suite_matches[:5]

    if returncode == 0:
        return STATUS_NOT_REPRODUCED, "candidate_passed", []

    for p in RESULT_MISMATCH_PATTERNS:
        if re.search(p, text, flags=re.IGNORECASE | re.DOTALL):
            matches.append(p)
    if matches:
        return STATUS_REPRODUCED, "result_mismatch", matches[:5]

    env_matches = []
    for p in ENV_MISSING_PATTERNS:
        if re.search(p, lower_text, flags=re.IGNORECASE | re.DOTALL):
            env_matches.append(p)
    if env_matches:
        return STATUS_ENV_MISSING, "environment_or_external_dependency", env_matches[:5]

    planner_matches = []
    for p in PLANNER_RUNTIME_FAILURE_PATTERNS:
        if re.search(p, text, flags=re.IGNORECASE | re.DOTALL):
            planner_matches.append(p)
    if planner_matches:
        return STATUS_CANDIDATE_FAILURE, "planner_or_runtime_exception", planner_matches[:5]

    return STATUS_ENV_MISSING, "unknown_failure", []


def tail_text(text: str, limit: int = 4000) -> str:
    if len(text) <= limit:
        return text
    return text[-limit:]


def run_one(cmd: List[str], cwd: Path, timeout: int, env_extra: Dict[str, str], log_dir: Path) -> Dict[str, Any]:
    log_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = log_dir / "stdout.log"
    stderr_path = log_dir / "stderr.log"
    combined_path = log_dir / "combined.log"
    env = os.environ.copy()
    env.update(env_extra)
    started = now_iso()
    timed_out = False
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        returncode = proc.returncode
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
    except subprocess.TimeoutExpired as e:
        timed_out = True
        returncode = 124
        stdout = (e.stdout or "") if isinstance(e.stdout, str) else ((e.stdout or b"").decode("utf-8", errors="replace"))
        stderr = (e.stderr or "") if isinstance(e.stderr, str) else ((e.stderr or b"").decode("utf-8", errors="replace"))
        stderr += f"\nTIMEOUT after {timeout} seconds\n"
    ended = now_iso()
    combined = stdout + "\n" + stderr
    stdout_path.write_text(stdout, encoding="utf-8", errors="replace")
    stderr_path.write_text(stderr, encoding="utf-8", errors="replace")
    combined_path.write_text(combined, encoding="utf-8", errors="replace")
    status, comparison, patterns = classify_output(returncode, timed_out, combined)
    return {
        "started_at": started,
        "ended_at": ended,
        "command": cmd,
        "cwd": str(cwd),
        "returncode": returncode,
        "timed_out": timed_out,
        "status": status,
        "comparison": comparison,
        "matched_patterns": patterns,
        "stdout": str(stdout_path),
        "stderr": str(stderr_path),
        "combined_log": str(combined_path),
        "tail": tail_text(combined),
    }


def yaml_quote(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def yaml_block(s: str, indent: int = 4) -> str:
    pad = " " * indent
    if not s:
        return pad + "''"
    return "|\n" + "\n".join(pad + line for line in s.splitlines())


def write_evidence_yaml(
    path: Path,
    selected: Optional[Dict[str, Any]],
    all_results: List[Dict[str, Any]],
    query: str,
    parent_paths: Iterable[Optional[str]] = (),
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if selected is None:
        status = STATUS_NO_CANDIDATES
        comparison = "no_regression_candidates_found"
        source = "regression_runner"
        source_test = ""
        reason = "No regression .groovy candidate was found in the context pack or candidates file."
        tail = ""
        cmd = []
        log = ""
    else:
        status = selected.get("status", STATUS_ENV_MISSING)
        comparison = selected.get("comparison", "unknown")
        source = "regression_runner"
        source_test = selected.get("source_test", "")
        reason = selected.get("decision_reason", selected.get("comparison", ""))
        tail = selected.get("tail", "")
        cmd = selected.get("command", [])
        log = selected.get("combined_log", "")

    reproduction: Dict[str, Any] = {
        "status": status,
        "source": source,
        "result_comparison": comparison,
        "source_test": source_test,
        "reason": reason,
        "collected_at": now_iso(),
    }
    if query:
        reproduction["task_query"] = query
    if cmd:
        reproduction["command"] = " ".join(shlex.quote(x) for x in cmd)
    if log:
        reproduction["log"] = log
    payload: Dict[str, Any] = {
        "evidence": {
            "reproduction": reproduction,
            "regression_candidates": [
                {
                    "source_test": r.get("source_test", ""),
                    "status": r.get("status", ""),
                    "comparison": r.get("comparison", ""),
                    "returncode": r.get("returncode", ""),
                    "log": r.get("combined_log", ""),
                }
                for r in all_results
            ],
            "regression_runner_log_tail": tail,
        }
    }
    payload = attach_artifact_metadata(
        payload,
        schema_version=EVIDENCE_SCHEMA_VERSION,
        artifact_type="evidence",
        producer_name="collect_regression_evidence.py",
        producer_version=VERSION,
        output_path=path,
        parent_paths=parent_paths,
    )
    atomic_write_text(path, yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, width=120))


def choose_selected_result(results: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not results:
        return None
    # Hard evidence first.
    for status in [STATUS_REPRODUCED, STATUS_CANDIDATE_FAILURE, STATUS_NOT_REPRODUCED, STATUS_ENV_MISSING]:
        for r in results:
            if r.get("status") == status:
                return r
    return results[0]


def write_reports(
    output_dir: Path,
    results: List[Dict[str, Any]],
    evidence_file: Path,
    candidates: List[str],
    args: argparse.Namespace,
    evidence_written: bool,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_json = output_dir / "regression-batch-execution-report.json"
    report_md = output_dir / "regression-batch-execution-report.md"
    payload = {
        "version": VERSION,
        "created_at": now_iso(),
        "repo_dir": str(Path(args.repo_dir).resolve()),
        "context_pack": str(Path(args.context_pack).resolve()) if args.context_pack else "",
        "candidates_requested": candidates,
        "candidates_executed": len(results),
        "evidence_file": str(evidence_file),
        "runner_cmd": args.runner_cmd,
        "dry_run": args.dry_run,
        "results": results,
        "decision": decision_text(results),
    }
    payload = attach_artifact_metadata(
        payload,
        schema_version=REPORT_SCHEMA_VERSION,
        artifact_type="regression_evidence_report",
        producer_name="collect_regression_evidence.py",
        producer_version=VERSION,
        output_path=report_json,
        parent_paths=[args.context_pack, args.candidates_file, str(evidence_file) if evidence_written else None],
    )
    atomic_write_json(report_json, payload)

    lines: List[str] = []
    lines.append("# Regression Evidence Batch Execution Report")
    lines.append("")
    lines.append(f"- Version: `{VERSION}`")
    lines.append(f"- Candidates executed: {len(results)}")
    lines.append(f"- Evidence file: `{evidence_file}`")
    if args.dry_run:
        lines.append("- Mode: `dry_run`")
    lines.append("")
    lines.append("## Reproduction matrix")
    lines.append("")
    lines.append("| # | status | comparison | returncode | source test |")
    lines.append("|---:|---|---|---:|---|")
    for i, r in enumerate(results, 1):
        lines.append(f"| {i} | `{r.get('status')}` | `{r.get('comparison')}` | `{r.get('returncode')}` | `{r.get('source_test')}` |")
    lines.append("")
    lines.append("## Decision")
    lines.append("")
    lines.append(decision_text(results))
    lines.append("")
    lines.append("## Executed candidates")
    lines.append("")
    for i, r in enumerate(results, 1):
        lines.append(f"### {i}. `{r.get('source_test')}`")
        lines.append(f"- Suite: `{r.get('suite')}`")
        lines.append(f"- Status: `{r.get('status')}`")
        lines.append(f"- Result comparison: `{r.get('comparison')}`")
        lines.append(f"- Return code: `{r.get('returncode')}`")
        lines.append(f"- Candidate dir: `{r.get('candidate_dir')}`")
        lines.append(f"- Command: `{' '.join(shlex.quote(x) for x in r.get('command', []))}`")
        lines.append(f"- Log: `{r.get('combined_log')}`")
        if r.get("matched_patterns"):
            lines.append(f"- Matched patterns: `{', '.join(r.get('matched_patterns', []))}`")
        tail = r.get("tail", "").strip()
        if tail:
            lines.append("- Log tail:")
            lines.append("")
            lines.append("```text")
            lines.append(tail[-1600:])
            lines.append("```")
        lines.append("")
    report_md.write_text("\n".join(lines), encoding="utf-8")


def decision_text(results: List[Dict[str, Any]]) -> str:
    if not results:
        return "No regression .groovy candidate was found. Post-patch validation should continue with selected tests, PR checks, and failure analysis; do not treat this as reproduced evidence."
    if all(r.get("status") == STATUS_SKIPPED and r.get("comparison") == "dry_run" for r in results):
        return "Dry run only: regression candidates were selected and commands were generated, but no tests were executed and evidence.yaml was not updated unless --write-dry-run-evidence was set."
    if any(r.get("status") == STATUS_REPRODUCED for r in results):
        return "At least one regression candidate failed with result mismatch. Evidence YAML records `reproduced`; patch may proceed with human review."
    if any(r.get("status") == STATUS_CANDIDATE_FAILURE for r in results):
        return "At least one regression candidate failed with planner/runtime exception. Treat as candidate failure and investigate before patching."
    if any(r.get("status") == STATUS_NOT_REPRODUCED for r in results):
        return "No candidate reproduced the wrong result. At least one candidate passed; Evidence YAML records `not_reproduced`. Import issue/CI evidence before patching."
    return "All executed candidates failed due to environment or unknown setup problems. Keep patching blocked and fix the regression environment first."


def parse_env(items: List[str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for item in items or []:
        if "=" not in item:
            raise SystemExit(f"ERROR: --env must be KEY=VALUE, got: {item}")
        k, v = item.split("=", 1)
        out[k] = os.path.expandvars(v)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Run top-N Doris regression Groovy tests and collect reproduction evidence.")
    ap.add_argument("--print-version", action="store_true")
    ap.add_argument("--repo-dir", default=".", help="Doris repository root")
    ap.add_argument("--context-pack", default=".skill-runs/context-pack/context-pack.json")
    ap.add_argument("--candidates-file", help="Optional newline-separated .groovy candidate list; prepended before context-pack candidates")
    ap.add_argument("--max-candidates", type=int, default=5)
    ap.add_argument("--output-dir", default=".skill-runs/evidence-candidates")
    ap.add_argument("--output-evidence", default=".skill-runs/evidence.yaml")
    ap.add_argument("--query", default="")
    ap.add_argument("--runner-cmd", default="", help="Command template. Placeholders: {suite_name}, {suite_path}, {suite_rel}, {suite_dir}, {suite_dir_rel}, {candidate}, {file_abs}, {repo_dir}, {output_dir}. For Doris run-regression-test.sh, prefer: --run -d {suite_dir} -s {suite_name}.")
    ap.add_argument("--cwd", choices=["repo", "regression-test"], default="repo")
    ap.add_argument("--timeout-sec", type=int, default=1800)
    ap.add_argument("--fail-fast", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--write-dry-run-evidence", action="store_true", help="Also write output evidence.yaml during --dry-run. Default is to leave existing evidence untouched.")
    ap.add_argument("--allow-no-candidates", action="store_true", help="Do not fail when no regression .groovy candidates are found. Write no_candidates evidence and an empty batch report instead. Intended for post-patch validation flows.")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    if args.print_version:
        print(VERSION)
        return 0

    repo_dir = Path(args.repo_dir).resolve()
    if not repo_dir.exists():
        raise SystemExit(f"ERROR: repo dir does not exist: {repo_dir}")
    context_path = Path(args.context_pack)
    if not context_path.is_absolute():
        context_path = Path.cwd() / context_path
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = Path.cwd() / output_dir
    evidence_file = Path(args.output_evidence)
    if not evidence_file.is_absolute():
        evidence_file = Path.cwd() / evidence_file

    manual = load_manual_candidates(Path(args.candidates_file).resolve() if args.candidates_file else None)
    context_candidates: List[str] = []
    if context_path.exists():
        context_candidates = extract_groovy_paths_from_context(read_json(context_path))
    elif not manual:
        raise SystemExit(f"ERROR: context pack not found and no --candidates-file provided: {context_path}")

    candidates = merge_candidates(manual, context_candidates)[: max(0, args.max_candidates)]
    if not candidates:
        if not args.allow_no_candidates:
            raise SystemExit("ERROR: no regression .groovy candidates found")
        output_dir.mkdir(parents=True, exist_ok=True)
        evidence_written = (not args.dry_run) or args.write_dry_run_evidence
        if evidence_written:
            write_evidence_yaml(evidence_file, None, [], args.query, [str(context_path), args.candidates_file])
        # Preserve args.runner_cmd in reports even though no command is run.
        if not args.runner_cmd.strip():
            args.runner_cmd = ""
        write_reports(output_dir, [], evidence_file, [], args, evidence_written=evidence_written)
        print(f"Wrote {output_dir / 'regression-batch-execution-report.md'}")
        print(f"Wrote {output_dir / 'regression-batch-execution-report.json'}")
        if evidence_written:
            print(f"Wrote {evidence_file}")
        else:
            print(f"Dry run: did not write {evidence_file}")
        print("Selected evidence: no_candidates")
        return 0

    runner_cmd = args.runner_cmd.strip()
    cwd_mode = args.cwd
    if not runner_cmd:
        found, found_cwd = find_default_runner(repo_dir)
        if not found:
            raise SystemExit(
                "ERROR: no default Doris regression runner found. Pass --runner-cmd, for example:\n"
                "  --runner-cmd 'bash regression-test/run-regression-test.sh --run {suite_name}'"
            )
        runner_cmd = found
        cwd_mode = found_cwd
    args.runner_cmd = runner_cmd

    cwd = repo_dir if cwd_mode == "repo" else repo_dir / "regression-test"
    env_extra = parse_env(args.env)
    results: List[Dict[str, Any]] = []

    for idx, candidate in enumerate(candidates, 1):
        cdir = output_dir / "regression-candidates" / f"{idx:02d}_{slugify_path(candidate)}"
        cdir.mkdir(parents=True, exist_ok=True)
        cmd = build_command(runner_cmd, candidate, repo_dir, cdir)
        if args.dry_run:
            result = {
                "source_test": candidate,
                "suite": suite_name_from_path(candidate),
                "candidate_dir": str(cdir),
                "command": cmd,
                "cwd": str(cwd),
                "returncode": 0,
                "timed_out": False,
                "status": STATUS_SKIPPED,
                "comparison": "dry_run",
                "matched_patterns": [],
                "stdout": "",
                "stderr": "",
                "combined_log": "",
                "tail": "",
                "decision_reason": "dry_run",
            }
        else:
            result = run_one(cmd, cwd, args.timeout_sec, env_extra, cdir / "logs")
            result.update({
                "source_test": candidate,
                "suite": suite_name_from_path(candidate),
                "candidate_dir": str(cdir),
                "decision_reason": result.get("comparison", ""),
            })
        (cdir / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        results.append(result)
        if args.fail_fast and result.get("status") in {STATUS_REPRODUCED, STATUS_CANDIDATE_FAILURE}:
            break

    selected = choose_selected_result(results)
    evidence_written = False
    if (not args.dry_run) or args.write_dry_run_evidence:
        write_evidence_yaml(
            evidence_file,
            selected,
            results,
            args.query,
            [str(context_path), args.candidates_file, *(r.get("combined_log") for r in results)],
        )
        evidence_written = True
    write_reports(output_dir, results, evidence_file, candidates, args, evidence_written=evidence_written)

    print(f"Wrote {output_dir / 'regression-batch-execution-report.md'}")
    print(f"Wrote {output_dir / 'regression-batch-execution-report.json'}")
    if evidence_written:
        print(f"Wrote {evidence_file}")
        if selected:
            print(f"Selected evidence: {selected.get('status')} from {selected.get('source_test')}")
    else:
        print(f"Dry run: did not write {evidence_file}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
