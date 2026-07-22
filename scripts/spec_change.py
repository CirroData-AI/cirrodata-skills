#!/usr/bin/env python3
"""
Generate a lightweight OpenSpec-style change package from CirroData Agent artifacts.

The output is intentionally reviewer-readable and machine-checkable:
- proposal.md
- requirements.md
- design.md
- validation.md
- spec-change.json

This script does not modify source code.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SCRIPT_VERSION = "2026-07-22-v1.2-task-bound-requirements"
SCHEMA_VERSION = "cirrodata.spec-change/v1"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text[:80] or "change"


def read_json(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    p = Path(path).expanduser()
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"JSON parse failed for {p}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def read_yaml(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    p = Path(path).expanduser()
    if not p.exists():
        return {}
    if yaml is None:
        raise RuntimeError("PyYAML is required. Install with: pip install pyyaml")
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def maybe_read_text(path: Optional[str]) -> str:
    if not path:
        return ""
    p = Path(path).expanduser()
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""


def get_patch_permission(patch_plan: Dict[str, Any]) -> Dict[str, Any]:
    pp = patch_plan.get("patch_permission")
    return pp if isinstance(pp, dict) else {}


def get_evidence_state(evidence: Dict[str, Any]) -> Dict[str, Any]:
    ev = evidence.get("evidence") if isinstance(evidence.get("evidence"), dict) else evidence
    rep = ev.get("reproduction") if isinstance(ev, dict) and isinstance(ev.get("reproduction"), dict) else {}
    return {
        "status": rep.get("status") or "unknown",
        "source": rep.get("source") or "unknown",
        "confidence": rep.get("confidence") or "unknown",
        "human_review_required": rep.get("human_review_required", True),
    }


def collect_candidate_files(patch_plan: Dict[str, Any], context_pack: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    def add(v: Any) -> None:
        if isinstance(v, str) and v and v not in out:
            out.append(v)
    for key in ("candidate_files", "files", "selected_files", "production_files"):
        val = patch_plan.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    add(item)
                elif isinstance(item, dict):
                    add(item.get("path") or item.get("file"))
    for section in ("context", "selected_context", "reading_order", "files"):
        val = context_pack.get(section)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    add(item)
                elif isinstance(item, dict):
                    add(item.get("path") or item.get("file"))
    return out[:30]


def collect_tests(patch_plan: Dict[str, Any], context_pack: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    def add(v: Any) -> None:
        if isinstance(v, str) and v and v not in out:
            out.append(v)
    for obj in (patch_plan, context_pack):
        for key in ("tests", "selected_tests", "required_tests", "candidate_tests", "regression_tests"):
            val = obj.get(key)
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, str):
                        add(item)
                    elif isinstance(item, dict):
                        add(item.get("path") or item.get("suite") or item.get("name"))
    return out[:50]


def infer_change_type(query: str, patch_plan: Dict[str, Any]) -> str:
    task = patch_plan.get("task") if isinstance(patch_plan.get("task"), dict) else {}
    task_type = str(task.get("task_type") or "").lower()
    modules = set(task.get("inferred_modules") or [])
    if "BackupRestore" in modules:
        return "bugfix_backup_restore"
    if task_type == "wrong_result_bugfix":
        return "bugfix_wrong_result"
    if task_type == "crash_or_memory_bugfix":
        return "bugfix_crash"
    if task_type == "performance_regression":
        return "performance"
    if task_type == "feature_development":
        return "feature"
    if task_type == "bugfix":
        return "bugfix"
    text = query.lower()
    if any(k in text for k in ["wrong result", "错误结果", "结果错误", "count distinct", "semantic", "语义"]):
        return "bugfix_wrong_result"
    if any(k in text for k in ["crash", "npe", "exception", "崩溃"]):
        return "bugfix_crash"
    if any(k in text for k in ["feature", "support", "新增", "功能", "syntax"]):
        return "feature"
    if any(k in text for k in ["performance", "性能", "slow", "慢"]):
        return "performance"
    return "investigation"


def requirement_lines(change_type: str, query: str, evidence_state: Dict[str, Any]) -> List[str]:
    lines = [
        "- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.",
        "- The change SHALL include regression validation or a documented reason why local validation is not possible.",
        "- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.",
    ]
    if change_type == "bugfix_wrong_result":
        lines.insert(0, "- The planner and execution result SHALL match the documented expected result for the minimal reproduction case.")
        lines.insert(1, "- Optimizer rewrites SHALL preserve SQL semantics across Nereids and legacy/planner-off comparison paths.")
    elif change_type == "bugfix_backup_restore":
        lines.insert(0, "- Restore with `reserve_replica = true` SHALL preserve the source replica allocation.")
        lines.insert(1, "- Restore-job properties SHALL survive FE serialization, restart, and metadata replay.")
        lines.insert(2, "- Validation SHALL cover replica reconstruction and persisted restore-job state as separate behaviors.")
    elif change_type == "feature":
        lines.insert(0, "- The feature SHALL define user-visible syntax, semantics, error behavior, and compatibility constraints before code changes.")
    if evidence_state.get("status") == "imported_from_issue":
        lines.append("- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.")
    return lines


def render_proposal(ctx: Dict[str, Any]) -> str:
    return "\n".join([
        f"# Change Proposal: {ctx['title']}",
        "",
        f"Change ID: `{ctx['change_id']}`",
        f"Generated at: `{ctx['generated_at']}`",
        f"Script version: `{SCRIPT_VERSION}`",
        "",
        "## Summary",
        "",
        ctx["query"] or "No query was provided.",
        "",
        "## Change Type",
        "",
        f"`{ctx['change_type']}`",
        "",
        "## Patch Permission",
        "",
        f"- Status: `{ctx['patch_permission'].get('status', 'unknown')}`",
        f"- Reason: {ctx['patch_permission'].get('reason', 'not provided')}",
        "",
        "## Evidence State",
        "",
        f"- Reproduction status: `{ctx['evidence_state'].get('status')}`",
        f"- Source: `{ctx['evidence_state'].get('source')}`",
        f"- Confidence: `{ctx['evidence_state'].get('confidence')}`",
        f"- Human review required: `{ctx['evidence_state'].get('human_review_required')}`",
        "",
        "## Non-goals",
        "",
        "- Do not expand the patch outside the allowed files produced by the patch plan.",
        "- Do not rewrite unrelated planner/runtime behavior while fixing a narrow issue.",
        "- Do not treat `not_reproduced` local evidence as proof that a wrong-result issue is safe to patch.",
        "",
    ])


def render_requirements(ctx: Dict[str, Any]) -> str:
    return "\n".join([
        f"# Requirements: {ctx['title']}",
        "",
        "## Requirements",
        "",
        *ctx["requirements"],
        "",
        "## Evidence Gate",
        "",
        "- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.",
        "- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.",
        "",
    ])


def render_design(ctx: Dict[str, Any]) -> str:
    files = ctx["candidate_files"] or ["No candidate files found in artifacts."]
    implementation_rules = [
        "- Start from the selected context pack reading order.",
        "- Prefer tightening preconditions or localized behavior fixes over broad rewrites.",
    ]
    if ctx["change_type"] == "bugfix_backup_restore":
        implementation_rules.extend([
            "- Trace restore properties from statement parsing through job construction and metadata replay.",
            "- Treat replica allocation reconstruction and persisted restore-job state as separate correctness paths.",
        ])
    else:
        implementation_rules.extend([
            "- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.",
            "- For BE/runtime changes, require explicit evidence before reading or modifying BE code.",
        ])
    return "\n".join([
        f"# Design Notes: {ctx['title']}",
        "",
        "## Candidate Files / Reading Scope",
        "",
        *[f"- `{f}`" for f in files],
        "",
        "## Implementation Rules",
        "",
        *implementation_rules,
        "",
    ])


def render_validation(ctx: Dict[str, Any]) -> str:
    tests = ctx["tests"] or ["No tests found in artifacts; test selection must be run before patch merge."]
    return "\n".join([
        f"# Validation Plan: {ctx['title']}",
        "",
        "## Required / Candidate Tests",
        "",
        *[f"- `{t}`" for t in tests],
        "",
        "## Required Checks",
        "",
        "- Run regression evidence collection for top candidate Groovy suites.",
        "- Run selected tests from diff after patching.",
        "- Re-run patch planner after evidence changes to refresh patch gate.",
        "- Generate a case card after investigation or patch validation.",
        "",
    ])


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate OpenSpec-style change artifacts from CirroData Agent outputs.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--query", default="", help="Original task / issue query.")
    parser.add_argument("--change-id", help="Stable change id. Defaults to slugified query plus timestamp.")
    parser.add_argument("--title", help="Human-readable title. Defaults to query.")
    parser.add_argument("--patch-plan", default=".skill-runs/patch-plan.json")
    parser.add_argument("--context-pack", default=".skill-runs/context-pack/context-pack.json")
    parser.add_argument("--evidence", default=".skill-runs/evidence.yaml")
    parser.add_argument("--regression-report-json", default=".skill-runs/evidence-candidates/regression-batch-execution-report.json")
    parser.add_argument("--output-dir", default=".skill-runs/spec-change")
    parser.add_argument("--force", action="store_true", help="Overwrite output directory files.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(SCRIPT_VERSION)
        return 0

    patch_plan = read_json(args.patch_plan)
    context_pack = read_json(args.context_pack)
    evidence = read_yaml(args.evidence)
    regression = read_json(args.regression_report_json)

    title = args.title or args.query or "CirroData change"
    generated_at = utc_now_iso()
    change_id = args.change_id or f"{generated_at[:10]}-{slugify(title)}"
    evidence_state = get_evidence_state(evidence)
    change_type = infer_change_type(args.query, patch_plan)
    patch_permission = get_patch_permission(patch_plan)

    ctx: Dict[str, Any] = {
        "script_version": SCRIPT_VERSION,
        "change_id": change_id,
        "title": title,
        "query": args.query,
        "generated_at": generated_at,
        "change_type": change_type,
        "patch_permission": patch_permission,
        "evidence_state": evidence_state,
        "candidate_files": collect_candidate_files(patch_plan, context_pack),
        "tests": collect_tests(patch_plan, context_pack),
        "requirements": requirement_lines(change_type, args.query, evidence_state),
        "inputs": {
            "patch_plan": args.patch_plan,
            "context_pack": args.context_pack,
            "evidence": args.evidence,
            "regression_report_json": args.regression_report_json,
        },
        "regression_summary": regression.get("summary") or regression.get("decision") or {},
    }

    out = Path(args.output_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "spec-change.json"
    ctx = attach_artifact_metadata(
        ctx,
        schema_version=SCHEMA_VERSION,
        artifact_type="spec_change",
        producer_name="spec_change.py",
        producer_version=SCRIPT_VERSION,
        output_path=json_path,
        parent_paths=[args.patch_plan, args.context_pack, args.evidence, args.regression_report_json],
    )
    files = {
        "proposal.md": render_proposal(ctx),
        "requirements.md": render_requirements(ctx),
        "design.md": render_design(ctx),
        "validation.md": render_validation(ctx),
    }
    if not args.force:
        existing = [out / name for name in (*files.keys(), "spec-change.json") if (out / name).exists()]
        if existing:
            print(f"ERROR: output exists, pass --force to overwrite: {existing[0]}", file=sys.stderr)
            return 2
    for name, text in files.items():
        path = out / name
        path.write_text(text, encoding="utf-8")
    atomic_write_json(json_path, ctx)

    print(f"Spec change written to: {out}")
    print(f"Change ID: {change_id}")
    print(f"Patch permission: {patch_permission.get('status', 'unknown')}")
    print(f"Evidence status: {evidence_state.get('status')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
