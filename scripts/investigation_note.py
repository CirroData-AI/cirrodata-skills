#!/usr/bin/env python3
"""
Generate an investigation note and evidence todo template from patch-plan.json and context-pack.json.

This script does not modify source code. It is the evidence-gap resolver used when
patch_planner.py returns investigation_only / blocked / human_required.

Inputs:
- patch-plan.json
- context-pack.json from context_pack.py

Outputs:
- investigation-note.md
- investigation-plan.json
- evidence.todo.yaml
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "2026-07-02-v1.1-investigation-note-autofill"
DEFAULT_PATCH_PLAN = ".skill-runs/patch-plan.json"
DEFAULT_CONTEXT_PACK = ".skill-runs/context-pack/context-pack.json"
DEFAULT_OUTPUT_DIR = ".skill-runs"


@dataclass
class EvidenceItem:
    id: str
    status: str = "missing"
    detail: str = ""
    why_needed: str = ""
    how_to_collect: List[str] = field(default_factory=list)
    template_path: str = ""


@dataclass
class InvestigationPlan:
    version: str
    task: Dict[str, Any]
    patch_permission: Dict[str, Any]
    status: str
    can_patch_now: bool
    blocking_evidence: List[EvidenceItem]
    reading_order: List[Dict[str, str]]
    hypotheses: List[Dict[str, Any]]
    collection_steps: List[Dict[str, Any]]
    decision_matrix: List[Dict[str, Any]]
    evidence_template: Dict[str, Any]
    rerun_context: Dict[str, Any] = field(default_factory=dict)


def read_json(path: Path, required: bool = True) -> Dict[str, Any]:
    if not path.exists():
        if required:
            raise FileNotFoundError(str(path))
        return {}
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return data


def write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def unique(items: Iterable[Any]) -> List[Any]:
    seen = set()
    out = []
    for item in items:
        if item is None:
            continue
        key = json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def norm(s: Any) -> str:
    return str(s or "").strip()


def task_type(plan: Dict[str, Any], context: Dict[str, Any]) -> str:
    return norm((plan.get("task") or {}).get("task_type") or (context.get("task") or {}).get("task_type") or "unknown")


def task_query(plan: Dict[str, Any], context: Dict[str, Any]) -> str:
    return norm((plan.get("task") or {}).get("query") or (context.get("task") or {}).get("query") or "")


def patch_status(plan: Dict[str, Any], context: Dict[str, Any]) -> str:
    return norm((plan.get("patch_permission") or {}).get("status") or (context.get("patch_permission") or {}).get("status") or "unknown")


def evidence_missing(plan: Dict[str, Any], context: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for source in (plan, context):
        ev = source.get("evidence") or {}
        for item in ev.get("missing") or []:
            if isinstance(item, dict):
                out.append(item)
        for item in source.get("evidence_gaps") or []:
            if isinstance(item, dict):
                out.append(item)
    # Normalize with id/status/detail.
    normalized = []
    for item in out:
        eid = norm(item.get("id") or item.get("name"))
        if not eid:
            continue
        normalized.append({
            "id": eid,
            "status": norm(item.get("status") or "missing"),
            "detail": norm(item.get("detail") or item.get("reason") or ""),
        })
    return unique(normalized)


def context_reading_order(context: Dict[str, Any]) -> List[Dict[str, str]]:
    expansion = context.get("production_expansion") or {}
    reading = expansion.get("recommended_reading_order") or []
    out = []
    for item in reading:
        if isinstance(item, dict) and item.get("path"):
            out.append({"path": norm(item.get("path")), "why": norm(item.get("why"))})
    if out:
        return out
    # Fallback from context_files sorted as already rendered.
    for cf in context.get("context_files") or []:
        if isinstance(cf, dict) and cf.get("path"):
            out.append({"path": norm(cf.get("path")), "why": norm(cf.get("reason"))})
            if len(out) >= 8:
                break
    return out


def context_files_by_path(context: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for cf in context.get("context_files") or []:
        if isinstance(cf, dict) and cf.get("path"):
            out[norm(cf.get("path"))] = cf
    return out


def hypotheses(plan: Dict[str, Any], context: Dict[str, Any]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for rc in plan.get("candidate_root_causes") or []:
        if isinstance(rc, dict):
            out.append(rc)
    expansion = context.get("production_expansion") or {}
    layers = expansion.get("candidate_layers") or {}
    direct = layers.get("direct_hint_match") or []
    for item in direct[:3]:
        if isinstance(item, dict):
            out.append({
                "id": "direct_hint_match",
                "confidence": "high",
                "layer": "optimizer_planning",
                "reason": f"Direct SQL/CBO hint maps to {item.get('path')}",
                "file": item.get("path"),
            })
    return unique(out)


def infer_task_family(ttype: str, query: str) -> str:
    t = f"{ttype} {query}".lower()
    if any(x in t for x in ["wrong_result", "wrong result", "incorrect", "结果错误", "sql", "query"]):
        return "wrong_result_bugfix"
    if any(x in t for x in ["crash", "segfault", "asan", "tsan", "core", "memory"]):
        return "crash_or_memory_bugfix"
    if any(x in t for x in ["performance", "perf", "slow", "latency", "profile", "benchmark"]):
        return "performance_regression"
    if any(x in t for x in ["feature", "support", "实现", "新增"]):
        return "feature_development"
    return "localized_bugfix"


def evidence_guidance(eid: str, family: str, query: str, reading_order: List[Dict[str, str]]) -> EvidenceItem:
    eid_l = eid.lower()
    item = EvidenceItem(id=eid, status="missing")
    if eid_l == "changed_files":
        item.why_needed = "Changed files help bound the investigation and prevent the Agent from treating the whole repository as editable."
        item.how_to_collect = [
            "If a patch already exists, run: git diff --name-only <base-ref>...HEAD",
            "Save the result to .skill-runs/changed-files.txt or pass --changed-files-file to downstream tools.",
        ]
        item.template_path = "changed_files"
        return item

    if family == "wrong_result_bugfix":
        table = {
            "minimal_reproduction_sql": (
                "A minimal SQL reproduction is required before choosing a patch location for a database correctness bug.",
                [
                    "Start from the first direct regression in the reading order, then remove unrelated tables, joins, columns, and predicates.",
                    "Keep only the schema, inserts, session variables, and query needed to reproduce the wrong result.",
                    "Prefer a single .groovy regression snippet or SQL block that can be pasted into evidence.yaml.",
                ],
                "evidence.minimal_reproduction_sql",
            ),
            "expected_result": (
                "The expected result defines the correctness target and prevents overfitting a patch to the current wrong output.",
                [
                    "Run the minimal SQL on a known-good path, old planner, reference DB, or reason from SQL semantics.",
                    "Record exact rows, ordering assumptions, NULL behavior, and aggregate semantics.",
                ],
                "evidence.expected_result",
            ),
            "actual_result": (
                "The actual wrong result confirms the bug and is needed to prove the patch fixes the observed failure.",
                [
                    "Run the minimal SQL on the failing path and paste the exact result.",
                    "Record session variables such as enable_nereids_planner and enable_fallback_to_original_planner.",
                ],
                "evidence.actual_result",
            ),
            "explain_nereids_on": (
                "EXPLAIN with Nereids enabled shows whether the suspected optimizer rule or plan shape is involved.",
                [
                    "Run EXPLAIN with enable_nereids_planner=true and fallback disabled when possible.",
                    "Look for aggregate pushdown, join side, group by keys, distinct removal, and rule-specific shape.",
                ],
                "evidence.explain.nereids_on",
            ),
            "explain_nereids_off": (
                "The Nereids-off comparison separates FE planner/rewrite bugs from BE execution or shared semantics bugs.",
                [
                    "Run the same SQL with Nereids disabled or original planner fallback path.",
                    "Record both result and EXPLAIN if available.",
                ],
                "evidence.explain.nereids_off",
            ),
        }
        if eid_l in table:
            why, how, path = table[eid_l]
            item.why_needed = why
            item.how_to_collect = how
            item.template_path = path
            return item

    if family == "crash_or_memory_bugfix":
        item.why_needed = "Crash or memory bugs require runtime evidence before patching because stack location, ownership, and lifetime matter."
        item.how_to_collect = [
            "Collect sanitizer log or core stack with the top user frame.",
            "Record repro command, input data, build type, and whether ASAN/TSAN/UBSAN was enabled.",
        ]
        item.template_path = f"evidence.crash.{eid}"
        return item

    if family == "performance_regression":
        item.why_needed = "Performance patches need baseline/current measurements to avoid optimizing the wrong path."
        item.how_to_collect = [
            "Record baseline and current runtime with the same data and cluster shape.",
            "Attach profile, query plan, benchmark command, and variance if available.",
        ]
        item.template_path = f"evidence.performance.{eid}"
        return item

    item.why_needed = "This evidence is required by patch_planner.py before patching is allowed."
    item.how_to_collect = ["Collect the missing fact and add it to evidence.yaml under the matching key."]
    item.template_path = f"evidence.{eid}"
    return item


def build_collection_steps(family: str, missing: List[EvidenceItem], reading_order: List[Dict[str, str]], hyps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    steps: List[Dict[str, Any]] = []
    first_test = next((x for x in reading_order if x.get("path", "").endswith(".groovy") or "regression-test/" in x.get("path", "")), None)
    first_code = next((x for x in reading_order if x.get("path", "").endswith((".java", ".cpp", ".h", ".hpp", ".cc"))), None)
    if family == "wrong_result_bugfix":
        steps.append({
            "id": "read_direct_regression",
            "title": "Read the closest direct regression case",
            "source": first_test.get("path") if first_test else "context-pack recommended reading order",
            "action": "Extract the smallest schema, inserts, session variables, and query shape that still represents the issue.",
        })
        steps.append({
            "id": "produce_minimal_reproduction",
            "title": "Create minimal reproduction SQL",
            "action": "Run and shrink the SQL until the wrong result still reproduces; paste it into evidence.minimal_reproduction_sql.",
        })
        steps.append({
            "id": "compare_nereids_on_off",
            "title": "Compare Nereids enabled vs disabled",
            "action": "Capture actual_result, expected_result, explain.nereids_on, and explain.nereids_off.",
        })
        steps.append({
            "id": "classify_fe_vs_be",
            "title": "Classify FE planning vs BE execution",
            "action": "If only Nereids-on is wrong and EXPLAIN differs, continue on FE rewrite/planner. If both paths are wrong, defer to BE execution/aggregate evidence.",
        })
        if first_code:
            steps.append({
                "id": "inspect_direct_rule",
                "title": "Inspect direct production rule only after reproducing",
                "source": first_code.get("path"),
                "action": "Check whether the EXPLAIN shape proves this rule is involved before proposing code changes.",
            })
    elif family == "crash_or_memory_bugfix":
        steps.extend([
            {"id": "collect_stack", "title": "Collect stack/sanitizer evidence", "action": "Capture top user frame, full stack, sanitizer type, and repro command."},
            {"id": "map_frame_to_context", "title": "Map top frame to context files", "action": "Match stack frames to context pack files and source snippets."},
        ])
    elif family == "performance_regression":
        steps.extend([
            {"id": "collect_baseline", "title": "Collect baseline/current measurements", "action": "Record benchmark command, data scale, baseline, current, and variance."},
            {"id": "collect_profile", "title": "Collect profile and plan", "action": "Attach runtime profile and EXPLAIN/plan comparison."},
        ])
    else:
        steps.extend([
            {"id": "confirm_behavior", "title": "Confirm expected behavior", "action": "Write the expected behavior and failing behavior in evidence.yaml."},
            {"id": "find_failing_test", "title": "Find or create failing test", "action": "Identify the minimal failing test before patching."},
        ])
    return steps


def build_decision_matrix(family: str) -> List[Dict[str, Any]]:
    if family == "wrong_result_bugfix":
        return [
            {
                "condition": "Nereids on is wrong, Nereids off is correct, and EXPLAIN shows a suspicious rewrite/rule shape",
                "route": "FE optimizer / Nereids rewrite investigation",
                "next_action": "Use direct_hint_match and test_path_inferred files as primary patch candidates after patch_planner allows patching.",
            },
            {
                "condition": "Nereids on and off are both wrong, or plans are similar but execution result is wrong",
                "route": "BE execution / aggregate function investigation",
                "next_action": "Collect runtime profile / fragment / BE evidence before promoting BE files to primary context.",
            },
            {
                "condition": "Cannot reproduce with minimal SQL",
                "route": "Reproduction gap",
                "next_action": "Do not patch; refine reproduction, data distribution, session variables, or cluster setting.",
            },
        ]
    if family == "crash_or_memory_bugfix":
        return [
            {"condition": "Top user frame maps to source file", "route": "localized crash fix", "next_action": "Patch only after sanitizer/core evidence and ownership/lifetime analysis."},
            {"condition": "Only third-party/system frames", "route": "insufficient evidence", "next_action": "Collect full symbols and repro command."},
        ]
    if family == "performance_regression":
        return [
            {"condition": "Profile regression maps to a changed operator/rule", "route": "performance patch candidate", "next_action": "Patch only with benchmark validation plan."},
            {"condition": "Variance overlaps or baseline unavailable", "route": "measurement gap", "next_action": "Collect stable baseline/current comparison."},
        ]
    return [
        {"condition": "Failing test and expected behavior are known", "route": "localized patch candidate", "next_action": "Re-run patch_planner with evidence."},
        {"condition": "Expected behavior is unclear", "route": "spec gap", "next_action": "Collect design/spec evidence before patching."},
    ]


def yaml_block(value: str, indent: int = 4) -> str:
    pad = " " * indent
    if not value:
        value = "-- TODO"
    return "\n".join(pad + line for line in value.splitlines())


def infer_suspected_rule(hyps: List[Dict[str, Any]], context_pack: Optional[Dict[str, Any]] = None) -> str:
    """Infer the most concrete rule/hint from hypotheses and context-pack signals."""
    blobs: List[str] = []
    if context_pack:
        expansion = context_pack.get("production_expansion") or {}
        for hint in expansion.get("sql_hints") or []:
            blobs.append(str(hint))
        layers = expansion.get("candidate_layers") or {}
        for layer in ("direct_hint_match", "test_path_inferred"):
            for item in layers.get(layer) or []:
                blobs.append(json.dumps(item, ensure_ascii=False))
    for h in hyps:
        blobs.append(json.dumps(h, ensure_ascii=False))
    # Prefer explicit CBO rule names over generic PUSH_DOWN_* fragments.
    for text in blobs:
        m = re.search(r"use_cbo_rule\s*\(\s*([A-Z0-9_]+)\s*\)", text, re.IGNORECASE)
        if m:
            return m.group(1).upper()
    for text in blobs:
        m = re.search(r"\b(PUSH_DOWN_[A-Z0-9_]+)\b", text)
        if m:
            return m.group(1)
    return "TODO"


def classify_suspected_file(path: str, context_pack: Optional[Dict[str, Any]] = None) -> str:
    p = path.lower()
    if not path or path.endswith(".groovy") or "regression-test/" in p:
        return "ignore"
    if p.startswith("be/src/"):
        # BE runtime/pipeline/reader/block surfaces require BE evidence.
        if any(x in p for x in ("/pipeline/", "/exec/", "/runtime/", "/vec/exec/", "/vec/core/", "reader", "block", "runtime_state", "vexpr")):
            return "deferred_be"
        return "supporting"
    if "/rules/" in p or "/rewrite/" in p or "/implementation/" in p or "/planner/" in p or "/glue/translator/" in p:
        return "primary"
    if p.startswith("fe/"):
        return "supporting"
    return "supporting"


def split_suspected_files(reading_order: List[Dict[str, str]], context_pack: Optional[Dict[str, Any]] = None) -> Dict[str, List[str]]:
    files = [x.get("path") for x in reading_order if x.get("path")]
    # Also include selected production candidates so evidence.yaml is useful even when
    # reading order is intentionally short.
    if context_pack:
        expansion = context_pack.get("production_expansion") or {}
        for p in expansion.get("selected_production_paths") or []:
            files.append(str(p))
        for item in expansion.get("deferred_be_candidates") or []:
            if isinstance(item, dict) and item.get("path"):
                files.append(str(item.get("path")))
    result = {"primary": [], "supporting": [], "deferred_be": []}
    for path in unique(files):
        cat = classify_suspected_file(path, context_pack)
        if cat in result and path not in result[cat]:
            result[cat].append(path)
    # Keep template concise.
    result["primary"] = result["primary"][:6]
    result["supporting"] = result["supporting"][:6]
    result["deferred_be"] = result["deferred_be"][:6]
    return result


def build_evidence_template(family: str, query: str, reading_order: List[Dict[str, str]], hyps: List[Dict[str, Any]], context_pack: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    suspected_files = split_suspected_files(reading_order, context_pack)
    suspected_rule = infer_suspected_rule(hyps, context_pack)
    if family == "wrong_result_bugfix":
        return {
            "evidence": {
                "minimal_reproduction_sql": "-- TODO: paste minimal SQL here",
                "expected_result": "-- TODO: paste expected result or baseline result here",
                "actual_result": "-- TODO: paste wrong result here",
                "explain": {
                    "nereids_on": "-- TODO: paste EXPLAIN with Nereids enabled",
                    "nereids_off": "-- TODO: paste EXPLAIN with Nereids disabled",
                },
                "investigation": {
                    "suspected_rule": suspected_rule,
                    "suspected_files": suspected_files,
                    "notes": "TODO: summarize why FE planner or BE execution is suspected",
                },
            }
        }
    if family == "crash_or_memory_bugfix":
        return {
            "evidence": {
                "crash": {
                    "repro_command": "TODO",
                    "top_user_frame": "TODO",
                    "stack": "TODO: paste stack trace",
                    "sanitizer_log": "TODO: paste ASAN/TSAN/UBSAN log if any",
                },
                "investigation": {"suspected_files": suspected_files, "notes": "TODO"},
            }
        }
    if family == "performance_regression":
        return {
            "evidence": {
                "performance": {
                    "benchmark_command": "TODO",
                    "baseline": "TODO",
                    "current": "TODO",
                    "profile": "TODO: paste runtime profile or flamegraph summary",
                    "explain": "TODO",
                },
                "investigation": {"suspected_files": suspected_files, "notes": "TODO"},
            }
        }
    return {
        "evidence": {
            "expected_behavior": "TODO",
            "actual_behavior": "TODO",
            "failing_test": "TODO",
            "investigation": {"suspected_files": suspected_files, "notes": "TODO"},
        }
    }


def infer_rerun_context(patch_plan: Dict[str, Any], context_pack: Dict[str, Any]) -> Dict[str, str]:
    """Infer concrete rerun command values when available."""
    task = patch_plan.get("task") or context_pack.get("task") or {}
    summary = context_pack.get("summary") or patch_plan.get("summary") or {}
    query = str(task.get("query") or "<same query>")
    repo_dir = str(summary.get("repo_dir") or "<DORIS_REPO>")
    index_dir = str(summary.get("index_dir") or ".generated/repo-index")
    # base_ref is not always recorded by context_pack; keep placeholder when absent.
    base_ref = str(summary.get("base_ref") or patch_plan.get("base_ref") or "<BASE_REF>")
    return {"query": query, "repo_dir": repo_dir, "base_ref": base_ref, "index_dir": index_dir}


def render_yaml(obj: Any, indent: int = 0) -> str:
    # Minimal YAML writer sufficient for templates; avoids PyYAML dependency.
    sp = " " * indent
    if isinstance(obj, dict):
        lines: List[str] = []
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{sp}{k}:")
                lines.append(render_yaml(v, indent + 2))
            elif isinstance(v, str) and ("\n" in v or v.startswith("-- TODO") or len(v) > 60):
                lines.append(f"{sp}{k}: |")
                for line in v.splitlines():
                    lines.append(" " * (indent + 2) + line)
            else:
                lines.append(f"{sp}{k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, str) else v}")
        return "\n".join(lines)
    if isinstance(obj, list):
        lines = []
        for item in obj:
            if isinstance(item, (dict, list)):
                lines.append(f"{sp}-")
                lines.append(render_yaml(item, indent + 2))
            else:
                lines.append(f"{sp}- {json.dumps(item, ensure_ascii=False) if isinstance(item, str) else item}")
        return "\n".join(lines)
    return f"{sp}{obj}"


def build_plan(patch_plan: Dict[str, Any], context_pack: Dict[str, Any]) -> InvestigationPlan:
    ttype = task_type(patch_plan, context_pack)
    query = task_query(patch_plan, context_pack)
    family = infer_task_family(ttype, query)
    status = patch_status(patch_plan, context_pack)
    reading = context_reading_order(context_pack)
    missing_raw = evidence_missing(patch_plan, context_pack)
    missing_items: List[EvidenceItem] = []
    for m in missing_raw:
        item = evidence_guidance(m["id"], family, query, reading)
        item.status = m.get("status") or "missing"
        item.detail = m.get("detail") or item.detail
        missing_items.append(item)
    hyps = hypotheses(patch_plan, context_pack)
    collection_steps = build_collection_steps(family, missing_items, reading, hyps)
    evidence_template = build_evidence_template(family, query, reading, hyps, context_pack)
    rerun_context = infer_rerun_context(patch_plan, context_pack)
    can_patch_now = status == "patch_allowed" and not missing_items
    return InvestigationPlan(
        version=VERSION,
        task={"query": query, "task_type": ttype, "family": family, "risk_level": (patch_plan.get("task") or context_pack.get("task") or {}).get("risk_level")},
        patch_permission=patch_plan.get("patch_permission") or context_pack.get("patch_permission") or {},
        status=status,
        can_patch_now=can_patch_now,
        blocking_evidence=missing_items,
        reading_order=reading,
        hypotheses=hyps,
        collection_steps=collection_steps,
        decision_matrix=build_decision_matrix(family),
        evidence_template=evidence_template,
        rerun_context=rerun_context,
    )


def render_markdown(plan: InvestigationPlan, evidence_todo_name: str) -> str:
    lines: List[str] = []
    lines += [
        "# Doris Agent Investigation Note",
        "",
        f"- Investigation note version: `{plan.version}`",
        f"- Task type: `{plan.task.get('task_type')}`",
        f"- Task family: `{plan.task.get('family')}`",
        f"- Risk level: `{plan.task.get('risk_level')}`",
        f"- Patch permission: **{plan.status}**",
        f"- Can patch now: **{'yes' if plan.can_patch_now else 'no'}**",
        "",
        "## Task",
        "",
        plan.task.get("query") or "(none)",
        "",
    ]
    if not plan.can_patch_now:
        lines += [
            "## Current decision",
            "",
            "Do not generate or apply a code patch yet. The current task is in evidence collection mode.",
            "Fill the evidence template, rerun `patch_planner.py`, then regenerate the context pack.",
            "",
        ]
    else:
        lines += ["## Current decision", "", "Patch is allowed by the current plan. Use the patch loop / allowed-files gate before editing.", ""]

    lines += ["## Blocking evidence", ""]
    if plan.blocking_evidence:
        for item in plan.blocking_evidence:
            lines.append(f"### `{item.id}`")
            lines.append(f"- status: `{item.status}`")
            if item.detail:
                lines.append(f"- detail: {item.detail}")
            if item.why_needed:
                lines.append(f"- why needed: {item.why_needed}")
            if item.template_path:
                lines.append(f"- fill in: `{item.template_path}`")
            if item.how_to_collect:
                lines.append("- how to collect:")
                for step in item.how_to_collect:
                    lines.append(f"  - {step}")
            lines.append("")
    else:
        lines.append("- None")
        lines.append("")

    lines += ["## Recommended reading order", ""]
    if plan.reading_order:
        for i, item in enumerate(plan.reading_order[:10], start=1):
            lines.append(f"{i}. `{item.get('path')}`")
            if item.get("why"):
                lines.append(f"   - {item.get('why')}")
    else:
        lines.append("- No reading order found in context pack.")
    lines.append("")

    lines += ["## Candidate hypotheses", ""]
    if plan.hypotheses:
        for h in plan.hypotheses[:8]:
            hid = h.get("id") or h.get("layer") or h.get("file") or "hypothesis"
            lines.append(f"### {hid}")
            for k in ("confidence", "layer", "file", "reason"):
                if h.get(k):
                    lines.append(f"- {k}: {h.get(k)}")
            if h.get("required_next_evidence"):
                lines.append("- required next evidence:")
                for ev in h.get("required_next_evidence"):
                    lines.append(f"  - {ev}")
            lines.append("")
    else:
        lines.append("- None")
        lines.append("")

    lines += ["## Evidence collection plan", ""]
    for i, step in enumerate(plan.collection_steps, start=1):
        lines.append(f"{i}. **{step.get('title')}**")
        if step.get("source"):
            lines.append(f"   - source: `{step.get('source')}`")
        lines.append(f"   - action: {step.get('action')}")
    lines.append("")

    lines += ["## Decision matrix", ""]
    for row in plan.decision_matrix:
        lines.append(f"- If **{row.get('condition')}**")
        lines.append(f"  - route: {row.get('route')}")
        lines.append(f"  - next action: {row.get('next_action')}")
    lines.append("")

    lines += [
        "## Evidence template",
        "",
        f"Copy `{evidence_todo_name}` to `.skill-runs/evidence.yaml`, fill the TODO fields, and rerun patch planning.",
        "",
        "```yaml",
        render_yaml(plan.evidence_template),
        "```",
        "",
        "## Rerun commands",
        "",
        "```bash",
        "python3 scripts/patch_planner.py \\",
        f"  --query {json.dumps(plan.rerun_context.get('query', '<same query>'), ensure_ascii=False)} \\",
        f"  --repo-dir {plan.rerun_context.get('repo_dir', '<DORIS_REPO>')} \\",
        f"  --base-ref {plan.rerun_context.get('base_ref', '<BASE_REF>')} \\",
        "  --selected-tests-file .skill-runs/selected-tests.json \\",
        "  --test-execution-report .skill-runs/test-runs/test-execution-report.json \\",
        "  --evidence-file .skill-runs/evidence.yaml \\",
        "  --output-json .skill-runs/patch-plan.json \\",
        "  --output-md .skill-runs/patch-plan.md",
        "",
        "python3 scripts/context_pack.py \\",
        "  --patch-plan .skill-runs/patch-plan.json \\",
        f"  --repo-dir {plan.rerun_context.get('repo_dir', '<DORIS_REPO>')} \\",
        f"  --index-dir {plan.rerun_context.get('index_dir', '.generated/repo-index')} \\",
        f"  --base-ref {plan.rerun_context.get('base_ref', '<BASE_REF>')} \\",
        "  --output-dir .skill-runs/context-pack",
        "```",
        "",
    ]
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate investigation note and evidence todo from patch plan and context pack.")
    parser.add_argument("--patch-plan", default=DEFAULT_PATCH_PLAN)
    parser.add_argument("--context-pack", default=DEFAULT_CONTEXT_PACK)
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--output-md", default=None)
    parser.add_argument("--output-json", default=None)
    parser.add_argument("--output-evidence", default=None)
    parser.add_argument("--print-version", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    try:
        patch_plan = read_json(Path(args.patch_plan).expanduser().resolve())
        context_pack = read_json(Path(args.context_pack).expanduser().resolve())
        plan = build_plan(patch_plan, context_pack)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    out_dir = Path(args.output_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = Path(args.output_md).expanduser().resolve() if args.output_md else out_dir / "investigation-note.md"
    json_path = Path(args.output_json).expanduser().resolve() if args.output_json else out_dir / "investigation-plan.json"
    evidence_path = Path(args.output_evidence).expanduser().resolve() if args.output_evidence else out_dir / "evidence.todo.yaml"

    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_path.parent.mkdir(parents=True, exist_ok=True)

    write_json(json_path, asdict(plan))
    evidence_path.write_text(render_yaml(plan.evidence_template) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(plan, evidence_path.name), encoding="utf-8")

    print(f"Investigation status: {plan.status}")
    print(f"Can patch now: {'yes' if plan.can_patch_now else 'no'}")
    print(f"Blocking evidence: {len(plan.blocking_evidence)}")
    print(f"Markdown written to: {md_path}")
    print(f"JSON written to: {json_path}")
    print(f"Evidence TODO written to: {evidence_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
