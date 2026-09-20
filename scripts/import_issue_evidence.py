#!/usr/bin/env python3
"""
Import external issue / CI / human-provided evidence into the standard CirroData Agent evidence.yaml format.

This script is intentionally conservative:
- it does not execute SQL;
- it does not decide root cause;
- it marks imported evidence as human-review required;
- it preserves source files and metadata for later audit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_text
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_text  # type: ignore

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SCRIPT_VERSION = "2026-09-19-v1.3-sql-null-scalar"
SCHEMA_VERSION = "cirrodata.evidence/v1"

SECTION_PATTERNS = {
    "minimal_reproduction_sql": [
        r"(?is)(?:^|\n)#{1,6}\s*(?:minimal\s+)?(?:repro(?:duction)?|复现|最小复现).*?(?:sql)?\s*\n(?P<body>.*?)(?=\n#{1,6}\s|\Z)",
        r"(?is)```sql\s*(?P<body>.*?)(?:```)",
    ],
    "expected_result": [
        r"(?is)(?:^|\n)#{1,6}\s*(?:expected|期望|预期).*?\n(?P<body>.*?)(?=\n#{1,6}\s|\Z)",
    ],
    "actual_result": [
        r"(?is)(?:^|\n)#{1,6}\s*(?:actual|实际|错误结果|wrong result).*?\n(?P<body>.*?)(?=\n#{1,6}\s|\Z)",
    ],
    "explain_nereids_on": [
        r"(?is)(?:^|\n)#{1,6}\s*(?:explain).*?(?:nereids\s*on|on).*?\n(?P<body>.*?)(?=\n#{1,6}\s|\Z)",
    ],
    "explain_nereids_off": [
        r"(?is)(?:^|\n)#{1,6}\s*(?:explain).*?(?:nereids\s*off|off).*?\n(?P<body>.*?)(?=\n#{1,6}\s|\Z)",
    ],
}

CODE_FENCE_RE = re.compile(r"(?is)^\s*```(?:[a-zA-Z0-9_+-]+)?\s*\n(?P<body>.*?)(?:\n)?```\s*$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_text(path: Optional[str]) -> Optional[str]:
    if not path:
        return None
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"Input file does not exist: {p}")
    return p.read_text(encoding="utf-8", errors="replace")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def strip_fence(text: str) -> str:
    m = CODE_FENCE_RE.match(text.strip())
    return m.group("body").strip() if m else text.strip()


def extract_first(text: str, key: str) -> Optional[str]:
    for pattern in SECTION_PATTERNS.get(key, []):
        m = re.search(pattern, text)
        if m:
            body = strip_fence(m.group("body"))
            if body:
                return body
    return None


def extract_localization_input(text: Optional[str]) -> Dict[str, str]:
    """Map a structured localization input to the standard evidence fields."""
    if not text or yaml is None:
        return {}
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        return {}
    if not isinstance(data, dict) or data.get("schema_version") != "cirrodata.localization-input/v1":
        return {}
    reproduction = data.get("reproduction")
    if not isinstance(reproduction, dict):
        return {}
    field_map = {
        "sql": "minimal_reproduction_sql",
        "expected": "expected_result",
        "actual": "actual_result",
    }
    imported: Dict[str, str] = {}
    for source_key, target_key in field_map.items():
        if source_key not in reproduction:
            continue
        value = reproduction.get(source_key)
        if value is None:
            imported[target_key] = "NULL"
            continue
        if isinstance(value, str) and value.strip():
            imported[target_key] = strip_fence(value)
        elif not isinstance(value, (dict, list)):
            rendered = value.isoformat() if hasattr(value, "isoformat") else str(value)
            if rendered.strip():
                imported[target_key] = rendered.strip()
    return imported


def confidence_from_inputs(args: argparse.Namespace, imported: Dict[str, Any]) -> str:
    if args.confidence:
        return args.confidence
    has_core = bool(imported.get("minimal_reproduction_sql")) and bool(imported.get("expected_result")) and bool(imported.get("actual_result"))
    has_explain = bool(imported.get("explain", {}).get("nereids_on") or imported.get("explain", {}).get("nereids_off"))
    if has_core and has_explain:
        return "medium"
    if has_core:
        return "medium"
    return "low"


def load_existing_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    if yaml is None:
        raise RuntimeError("PyYAML is required to merge existing evidence.yaml. Install with: pip install pyyaml")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def yaml_dump(data: Dict[str, Any]) -> str:
    if yaml is None:
        raise RuntimeError("PyYAML is required. Install with: pip install pyyaml")
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120)


def build_source_record(label: str, path: Optional[str], text: Optional[str]) -> Optional[Dict[str, Any]]:
    if not path or text is None:
        return None
    p = Path(path).expanduser()
    return {
        "label": label,
        "path": str(p),
        "sha256": sha256_text(text),
        "bytes": len(text.encode("utf-8", errors="replace")),
    }


def build_import(args: argparse.Namespace) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    sources: List[Dict[str, Any]] = []

    issue_text = read_text(args.issue_file)
    ci_text = read_text(args.ci_log_file)
    sql_text = read_text(args.sql_file)
    expected_text = read_text(args.expected_file)
    actual_text = read_text(args.actual_file)
    explain_on_text = read_text(args.explain_on_file)
    explain_off_text = read_text(args.explain_off_file)

    for label, path, text in [
        ("issue_file", args.issue_file, issue_text),
        ("ci_log_file", args.ci_log_file, ci_text),
        ("sql_file", args.sql_file, sql_text),
        ("expected_file", args.expected_file, expected_text),
        ("actual_file", args.actual_file, actual_text),
        ("explain_on_file", args.explain_on_file, explain_on_text),
        ("explain_off_file", args.explain_off_file, explain_off_text),
    ]:
        rec = build_source_record(label, path, text)
        if rec:
            sources.append(rec)

    combined = "\n\n".join(t for t in [issue_text, ci_text] if t)

    structured_issue = extract_localization_input(issue_text)

    minimal_sql = (strip_fence(sql_text) if sql_text else structured_issue.get("minimal_reproduction_sql")
                   or (extract_first(combined, "minimal_reproduction_sql") if combined else None))
    expected = (strip_fence(expected_text) if expected_text else structured_issue.get("expected_result")
                or (extract_first(combined, "expected_result") if combined else None))
    actual = (strip_fence(actual_text) if actual_text else structured_issue.get("actual_result")
              or (extract_first(combined, "actual_result") if combined else None))
    explain_on = strip_fence(explain_on_text) if explain_on_text else (extract_first(combined, "explain_nereids_on") if combined else None)
    explain_off = strip_fence(explain_off_text) if explain_off_text else (extract_first(combined, "explain_nereids_off") if combined else None)

    if not minimal_sql:
        warnings.append("minimal_reproduction_sql is missing; patch planner should keep human review required")
    if not expected:
        warnings.append("expected_result is missing")
    if not actual:
        warnings.append("actual_result is missing")

    imported: Dict[str, Any] = {
        "reproduction": {
            "status": "imported_from_issue",
            "source": args.source,
            "confidence": "low",  # overwritten below
            "human_review_required": True,
            "imported_at": utc_now_iso(),
            "imported_by": "import_issue_evidence.py",
            "script_version": SCRIPT_VERSION,
        },
        "source_artifacts": sources,
    }
    if args.issue_url:
        imported["reproduction"]["issue_url"] = args.issue_url
    if args.ci_url:
        imported["reproduction"]["ci_url"] = args.ci_url
    if args.note:
        imported["reproduction"]["note"] = args.note
    if minimal_sql:
        imported["minimal_reproduction_sql"] = minimal_sql
    if expected:
        imported["expected_result"] = expected
    if actual:
        imported["actual_result"] = actual
    explain: Dict[str, str] = {}
    if explain_on:
        explain["nereids_on"] = explain_on
    if explain_off:
        explain["nereids_off"] = explain_off
    if explain:
        imported["explain"] = explain
    imported["reproduction"]["confidence"] = confidence_from_inputs(args, imported)
    if warnings:
        imported["warnings"] = warnings
    return imported, sources, warnings


def write_report(path: Path, imported: Dict[str, Any], output_evidence: Path) -> None:
    rep = imported.get("reproduction", {})
    lines = [
        "# Imported Issue Evidence Report",
        "",
        f"Script version: `{SCRIPT_VERSION}`",
        f"Imported at: `{rep.get('imported_at', '')}`",
        f"Status: `{rep.get('status', '')}`",
        f"Source: `{rep.get('source', '')}`",
        f"Confidence: `{rep.get('confidence', '')}`",
        f"Human review required: `{rep.get('human_review_required', True)}`",
        f"Output evidence: `{output_evidence}`",
        "",
        "## Imported Fields",
        "",
        f"- minimal_reproduction_sql: {'yes' if imported.get('minimal_reproduction_sql') else 'no'}",
        f"- expected_result: {'yes' if imported.get('expected_result') else 'no'}",
        f"- actual_result: {'yes' if imported.get('actual_result') else 'no'}",
        f"- explain.nereids_on: {'yes' if imported.get('explain', {}).get('nereids_on') else 'no'}",
        f"- explain.nereids_off: {'yes' if imported.get('explain', {}).get('nereids_off') else 'no'}",
        "",
    ]
    warnings = imported.get("warnings") or []
    if warnings:
        lines += ["## Warnings", ""]
        lines += [f"- {w}" for w in warnings]
        lines.append("")
    if imported.get("source_artifacts"):
        lines += ["## Source Artifacts", ""]
        for src in imported["source_artifacts"]:
            lines.append(f"- `{src.get('label')}`: `{src.get('path')}` sha256=`{src.get('sha256')}`")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import external issue / CI evidence into .skill-runs/evidence.yaml")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--issue-file", help="Markdown/text issue evidence file.")
    parser.add_argument("--ci-log-file", help="CI log file containing failure evidence.")
    parser.add_argument("--sql-file", help="Standalone minimal reproduction SQL file.")
    parser.add_argument("--expected-file", help="Expected result text file.")
    parser.add_argument("--actual-file", help="Actual result text file.")
    parser.add_argument("--explain-on-file", help="EXPLAIN output with Nereids enabled.")
    parser.add_argument("--explain-off-file", help="EXPLAIN output with Nereids disabled.")
    parser.add_argument("--issue-url", help="Issue URL for audit metadata.")
    parser.add_argument("--ci-url", help="CI URL for audit metadata.")
    parser.add_argument("--source", default="issue_or_ci", choices=["issue", "ci", "issue_or_ci", "human", "external"], help="Evidence source label.")
    parser.add_argument("--confidence", choices=["low", "medium", "high"], help="Override imported evidence confidence.")
    parser.add_argument("--note", help="Optional reviewer note to preserve in evidence metadata.")
    parser.add_argument("--output-evidence", default=".skill-runs/evidence.yaml", help="Output evidence.yaml path.")
    parser.add_argument("--report", default=".skill-runs/imported-issue-evidence.md", help="Markdown import report path.")
    parser.add_argument("--merge", action="store_true", help="Merge into an existing evidence.yaml instead of replacing the evidence section.")
    parser.add_argument("--force", action="store_true", help="Overwrite output evidence/report if they exist.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(SCRIPT_VERSION)
        return 0

    if not any([args.issue_file, args.ci_log_file, args.sql_file, args.expected_file, args.actual_file, args.explain_on_file, args.explain_off_file]):
        print("ERROR: provide at least one input file, e.g. --issue-file or --sql-file", file=sys.stderr)
        return 2

    output_evidence = Path(args.output_evidence).expanduser()
    report_path = Path(args.report).expanduser()
    if not args.force:
        for p in (output_evidence, report_path):
            if p.exists():
                print(f"ERROR: output exists, pass --force to overwrite: {p}", file=sys.stderr)
                return 2

    imported, _sources, warnings = build_import(args)
    base: Dict[str, Any] = load_existing_yaml(output_evidence) if args.merge and output_evidence.exists() else {}
    base["evidence"] = imported
    base.setdefault("metadata", {})
    base["metadata"].update({
        "updated_at": utc_now_iso(),
        "updated_by": "import_issue_evidence.py",
        "script_version": SCRIPT_VERSION,
    })
    base = attach_artifact_metadata(
        base,
        schema_version=SCHEMA_VERSION,
        artifact_type="evidence",
        producer_name="import_issue_evidence.py",
        producer_version=SCRIPT_VERSION,
        output_path=output_evidence,
        parent_paths=[
            args.issue_file,
            args.ci_log_file,
            args.sql_file,
            args.expected_file,
            args.actual_file,
            args.explain_on_file,
            args.explain_off_file,
        ],
    )

    output_evidence.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(output_evidence, yaml_dump(base))
    write_report(report_path, imported, output_evidence)

    print(f"Imported evidence status: {imported['reproduction']['status']}")
    print(f"Confidence: {imported['reproduction']['confidence']}")
    print(f"Human review required: {imported['reproduction']['human_review_required']}")
    print(f"Evidence written to: {output_evidence}")
    print(f"Report written to: {report_path}")
    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"- {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
