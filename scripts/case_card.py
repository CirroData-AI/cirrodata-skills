#!/usr/bin/env python3
"""
Generate a Doris development case card from route/pr-check reports and optional
PR description, test report, review comments, changed files, and manual notes.

This script is intentionally local and deterministic. It does not call an LLM.
It extracts structured signals from the provided artifacts and emits a draft
case card that can be reviewed by a human and later promoted into the Doris
Knowledge Map.

Examples:
  python3 scripts/case_card.py \
    --route-report scripts/route-report.md \
    --pr-check-report scripts/pr-check-report.md \
    --pr-description-file pr-description.md \
    --test-report-file test-report.md \
    --review-comments-file review-comments.md \
    --changed-files-file /tmp/changed-files.txt \
    --title "Fix Nereids count distinct wrong result" \
    --source-type bugfix \
    --output examples/case-cards/fix-nereids-count-distinct.yaml

  python3 scripts/case_card.py --print-version
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc

VERSION = "2026-06-30-v1-case-card-generator"


class NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


ROOT_CAUSE_HINTS = {
    "nereids_plan_generation": "optimizer",
    "expression_or_type_semantics": "expression",
    "be_execution_or_aggregation": "execution",
    "regression_test_or_data_setup": "test_flakiness",
    "storage_engine": "storage",
    "catalog_or_metadata": "metadata",
    "auth_or_privilege": "privilege",
    "load_flow": "load",
    "build_or_ci": "build_ci",
}

COMPONENT_MODULES = {
    "fe": {"FE", "Nereids", "Catalog", "Auth", "Parser", "Analyzer", "Load", "SQLAnalysis", "QueryExecution", "LegacyPlanner"},
    "be": {"BE", "BEExecution", "BEVectorizedFunctions", "StorageEngine", "BERuntime", "BEIO"},
    "cloud": {"Cloud"},
    "regression_test": {"RegressionTest", "Testing"},
    "docs": {"Docs"},
    "gensrc": {"Gensrc", "GeneratedSources", "RPCAndIDL"},
    "build_ci": {"BuildAndRelease", "CI"},
    "thirdparty": {"ThirdParty"},
}

TEST_PATH_PATTERNS = [
    (re.compile(r"(^|/)regression-test/", re.I), "regression_sql"),
    (re.compile(r"(^|/)fe/.*/src/test/|Test\.java$", re.I), "fe_ut"),
    (re.compile(r"(^|/)be/.*/test/|_test\.(cpp|cc)$", re.I), "be_ut"),
    (re.compile(r"(^|/)cloud/.*/test/|cloud.*test", re.I), "cloud_ut"),
    (re.compile(r"(^|/)docs?/|\.md$", re.I), "docs"),
]

CODE_PATH_PATTERNS = [
    re.compile(r"\.(java|cpp|cc|h|hpp|proto|thrift|py|sh|groovy|yaml|yml|xml|cmake)$", re.I),
]


def read_text(path: Optional[str]) -> str:
    if not path:
        return ""
    p = Path(path).expanduser()
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")


def write_text(path: str, content: str) -> None:
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def normalize_token(value: Any) -> str:
    text = str(value or "").strip()
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    text = text.replace("/", "_").replace("-", "_").replace(" ", "_")
    text = re.sub(r"[^a-zA-Z0-9_]+", "", text)
    text = re.sub(r"_+", "_", text)
    return text.lower().strip("_")


def unique_preserve(items: Iterable[Any]) -> List[Any]:
    seen = set()
    result = []
    for item in items:
        if item is None:
            continue
        if isinstance(item, str):
            key = item.strip()
            if not key:
                continue
        else:
            key = json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def slugify(value: str, default: str = "doris-case") -> str:
    text = normalize_token(value)
    text = text.replace("_", "-")
    return text[:80].strip("-") or default


def today() -> str:
    return _dt.date.today().isoformat()


def extract_inline_value(text: str, label: str) -> Optional[str]:
    # Matches bullets like: - Readiness: **needs_human_review** or - Confidence: **high**
    pattern = re.compile(rf"^\s*[-*]\s*{re.escape(label)}\s*:\s*(.+?)\s*$", re.I | re.M)
    match = pattern.search(text or "")
    if not match:
        return None
    value = match.group(1).strip()
    value = re.sub(r"[`*_]", "", value).strip()
    return value or None


def get_section(text: str, heading: str) -> str:
    """Return markdown content under a level-2 heading."""
    if not text:
        return ""
    pattern = re.compile(rf"^##\s+{re.escape(heading)}\s*$", re.I | re.M)
    match = pattern.search(text)
    if not match:
        return ""
    start = match.end()
    next_match = re.search(r"^##\s+", text[start:], re.M)
    end = start + next_match.start() if next_match else len(text)
    return text[start:end].strip()


def extract_bullets(section: str) -> List[str]:
    items: List[str] = []
    for line in (section or "").splitlines():
        line = line.rstrip()
        match = re.match(r"^\s*[-*]\s+(.+?)\s*$", line)
        if not match:
            continue
        item = match.group(1).strip()
        item = re.sub(r"^`(.+)`$", r"\1", item)
        item = re.sub(r"^\*\*(.+?)\*\*:\s*", r"\1: ", item)
        item = item.strip("` ")
        if item:
            items.append(item)
    return unique_preserve(items)


def extract_code_bullets(section: str) -> List[str]:
    result = []
    for item in extract_bullets(section):
        m = re.search(r"`([^`]+)`", item)
        result.append(m.group(1).strip() if m else item.strip())
    return unique_preserve(result)


def extract_subsection_bullets(text: str, section: str, subsection: str) -> List[str]:
    body = get_section(text, section)
    if not body:
        return []
    pattern = re.compile(rf"^###\s+{re.escape(subsection)}\s*$", re.I | re.M)
    match = pattern.search(body)
    if not match:
        return []
    start = match.end()
    next_match = re.search(r"^###\s+", body[start:], re.M)
    end = start + next_match.start() if next_match else len(body)
    return extract_code_bullets(body[start:end])


def parse_route_report(text: str) -> Dict[str, Any]:
    return {
        "confidence": extract_inline_value(text, "Confidence"),
        "changed_files_count": extract_inline_value(text, "Changed files"),
        "matched_modules": extract_code_bullets(get_section(text, "Matched modules")),
        "matched_patterns": extract_code_bullets(get_section(text, "Matched patterns")),
        "related_directories": extract_code_bullets(get_section(text, "Related directories")),
        "recommended_tests": extract_code_bullets(get_section(text, "Recommended tests")),
        "required_docs": extract_code_bullets(get_section(text, "Required docs")),
        "risks": extract_code_bullets(get_section(text, "Risks")),
        "review_rules": extract_code_bullets(get_section(text, "Review rules")),
        "required_outputs": extract_code_bullets(get_section(text, "Required outputs")),
        "candidate_root_cause_paths": parse_candidate_root_causes(get_section(text, "Candidate root cause paths")),
        "investigation_policy": extract_code_bullets(get_section(text, "Investigation policy")),
        "next_steps": extract_bullets(get_section(text, "Next steps")),
    }


def parse_candidate_root_causes(section: str) -> List[Dict[str, Any]]:
    if not section:
        return []
    paths: List[Dict[str, Any]] = []
    # Structured route report: ### `id`
    matches = list(re.finditer(r"^###\s+`?([^`\n]+)`?\s*$", section, re.M))
    if matches:
        for i, match in enumerate(matches):
            rid = match.group(1).strip()
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(section)
            body = section[start:end]
            entry: Dict[str, Any] = {"id": rid}
            for line in body.splitlines():
                m = re.match(r"^\s*[-*]\s+([^:]+):\s*(.+?)\s*$", line)
                if not m:
                    continue
                key = normalize_token(m.group(1))
                value = m.group(2).strip().strip("`")
                if key in {"inspect_modules", "inspect_paths", "evidence_to_collect", "recommended_first_actions", "routing_reasons"}:
                    entry[key] = [x.strip().strip("`") for x in value.split(",") if x.strip()]
                else:
                    entry[key] = value
            # Also capture nested bullet lists after labels.
            entry.setdefault("evidence_to_collect", extract_labeled_nested_bullets(body, "Evidence to collect"))
            entry.setdefault("recommended_first_actions", extract_labeled_nested_bullets(body, "Recommended first actions"))
            entry.setdefault("inspect_paths", extract_labeled_nested_bullets(body, "Inspect paths"))
            entry.setdefault("inspect_modules", extract_labeled_nested_bullets(body, "Inspect modules"))
            paths.append(entry)
        return paths

    # Flat PR check report: - `id` and - **id**: description
    seen = {}
    for line in section.splitlines():
        m1 = re.match(r"^\s*[-*]\s+`([^`]+)`\s*$", line)
        m2 = re.match(r"^\s*[-*]\s+\*\*([^*]+)\*\*:\s*(.+?)\s*$", line)
        if m1:
            rid = m1.group(1).strip()
            seen.setdefault(rid, {"id": rid})
        elif m2:
            rid = m2.group(1).strip()
            seen.setdefault(rid, {"id": rid})["description"] = m2.group(2).strip()
    return list(seen.values())


def extract_labeled_nested_bullets(text: str, label: str) -> List[str]:
    lines = text.splitlines()
    result = []
    active = False
    base_indent = None
    for line in lines:
        if re.match(rf"^\s*[-*]\s+{re.escape(label)}\s*:\s*$", line, re.I):
            active = True
            base_indent = None
            continue
        if active:
            if not line.strip():
                continue
            m = re.match(r"^(\s*)[-*]\s+(.+?)\s*$", line)
            if m:
                indent = len(m.group(1))
                if base_indent is None:
                    base_indent = indent
                if indent >= base_indent:
                    result.append(m.group(2).strip().strip("`"))
                    continue
            # stop at next top-level label/bullet
            if re.match(r"^\s*[-*]\s+[^:]+:\s*", line):
                active = False
    return unique_preserve(result)


def parse_pr_check_report(text: str) -> Dict[str, Any]:
    route_summary = get_section(text, "Route summary")
    return {
        "readiness": extract_inline_value(text, "Readiness"),
        "confidence": extract_inline_value(text, "Confidence"),
        "changed_files_count": extract_inline_value(text, "Changed files"),
        "matched_modules": extract_subsection_bullets(text, "Route summary", "Matched modules"),
        "matched_patterns": extract_subsection_bullets(text, "Route summary", "Matched patterns"),
        "recommended_tests": extract_subsection_bullets(text, "Route summary", "Recommended tests"),
        "required_docs": extract_subsection_bullets(text, "Route summary", "Required docs"),
        "risks": extract_subsection_bullets(text, "Route summary", "Risks"),
        "review_rules": extract_subsection_bullets(text, "Route summary", "Review rules"),
        "candidate_root_cause_paths": parse_candidate_root_causes(get_section(text, "Candidate root cause paths")),
        "findings": parse_findings(get_section(text, "Findings")),
        "suggested_pr_sections": get_section(text, "Suggested PR sections"),
    }


def parse_findings(section: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    for line in (section or "").splitlines():
        top = re.match(r"^\s*[-*]\s+\*\*([^*]+)\*\*\s+`([^`]+)`:\s*(.+?)\s*$", line)
        detail = re.match(r"^\s*[-*]\s+Detail:\s*(.+?)\s*$", line)
        rec = re.match(r"^\s*[-*]\s+Recommendation:\s*(.+?)\s*$", line)
        if top:
            current = {"severity": top.group(1).strip().lower(), "id": top.group(2).strip(), "summary": top.group(3).strip()}
            findings.append(current)
        elif current and detail:
            current["detail"] = detail.group(1).strip()
        elif current and rec:
            current["recommendation"] = rec.group(1).strip()
    return findings


def parse_pr_description(text: str) -> Dict[str, Any]:
    sections = {}
    for heading in ["What", "Why", "How", "Tests", "Risks", "Docs", "Compatibility", "Performance"]:
        sections[heading.lower()] = get_any_heading_section(text, heading)
    return sections


def get_any_heading_section(text: str, heading: str) -> str:
    if not text:
        return ""
    pattern = re.compile(rf"^#+\s+{re.escape(heading)}\s*$", re.I | re.M)
    match = pattern.search(text)
    if not match:
        return ""
    start = match.end()
    next_match = re.search(r"^#+\s+", text[start:], re.M)
    end = start + next_match.start() if next_match else len(text)
    return text[start:end].strip()


def read_changed_files(path: Optional[str], repo_dir: Optional[str], base_ref: str) -> List[str]:
    if path:
        return [line.strip() for line in read_text(path).splitlines() if line.strip()]
    # Do not run git here: keep case_card.py deterministic. pr_check.py is responsible for diff collection.
    return []


def infer_change_type(path: str) -> str:
    # Without diff metadata, default to modify.
    return "modify"


def infer_module_from_path(path: str, modules: Sequence[str]) -> str:
    lower = path.lower()
    if "/nereids/" in lower or lower.startswith("fe/"):
        if "Nereids" in modules and "/nereids/" in lower:
            return "Nereids"
        return "FE" if "FE" in modules else "Unknown"
    if lower.startswith("be/"):
        return "BE" if "BE" in modules else "Unknown"
    if lower.startswith("cloud/"):
        return "Cloud" if "Cloud" in modules else "Unknown"
    if lower.startswith("regression-test/"):
        return "RegressionTest" if "RegressionTest" in modules else "Testing"
    if lower.startswith("docs/") or path.endswith(".md"):
        return "Docs"
    if lower.startswith("gensrc/") or path.endswith((".thrift", ".proto")):
        return "Gensrc"
    return "Unknown"


def infer_test_type(path: str) -> str:
    for pattern, test_type in TEST_PATH_PATTERNS:
        if pattern.search(path):
            return test_type
    return "other"


def is_test_path(path: str) -> bool:
    return infer_test_type(path) not in {"other", "docs"}


def is_doc_path(path: str) -> bool:
    lower = path.lower()
    return lower.startswith("docs/") or lower.endswith(".md")


def estimate_source_type(args: argparse.Namespace, route: Dict[str, Any], pr: Dict[str, Any], description: str) -> str:
    if args.source_type:
        return args.source_type
    text = " ".join(route.get("matched_patterns", []) + pr.get("matched_patterns", [])) + " " + description.lower()
    if "bug" in text or "fix" in text or "wrong_result" in text or "错误" in text or "修复" in text:
        return "bugfix"
    if "docs" in text or "document" in text:
        return "docs"
    if "performance" in text or "benchmark" in text:
        return "performance"
    if "test" in text or "flaky" in text:
        return "test_fix"
    if "refactor" in text:
        return "refactor"
    return "feature"


def estimate_root_cause_category(candidates: List[Dict[str, Any]], manual: Optional[str]) -> str:
    if manual:
        return manual
    if candidates:
        first = normalize_token(candidates[0].get("id", ""))
        return ROOT_CAUSE_HINTS.get(first, "unknown")
    return "unknown"


def estimate_risk_level(risks: Sequence[str], findings: Sequence[Dict[str, Any]]) -> str:
    risk_text = " ".join(risks).lower()
    finding_sev = {str(f.get("severity", "")).lower() for f in findings}
    if "blocker" in finding_sev or "critical" in risk_text or "data_correctness" in risk_text or "privilege_bypass" in risk_text:
        return "critical"
    if "warning" in finding_sev or "manual" in finding_sev or "wrong_result" in risk_text or "correctness" in risk_text:
        return "high"
    if risks:
        return "medium"
    return "low"


def classify_scope(changed_files: Sequence[str]) -> str:
    count = len(changed_files)
    if count == 0:
        return "unknown"
    if count <= 3:
        return "small"
    if count <= 10:
        return "medium"
    return "large"


def affected_components(modules: Sequence[str], changed_files: Sequence[str]) -> Dict[str, bool]:
    module_set = set(modules)
    components = {key: bool(module_set & names) for key, names in COMPONENT_MODULES.items()}
    for path in changed_files:
        lower = path.lower()
        if lower.startswith("fe/"):
            components["fe"] = True
        if lower.startswith("be/"):
            components["be"] = True
        if lower.startswith("cloud/"):
            components["cloud"] = True
        if lower.startswith("regression-test/"):
            components["regression_test"] = True
        if lower.startswith("docs/") or lower.endswith(".md"):
            components["docs"] = True
        if lower.startswith("gensrc/") or lower.endswith((".thrift", ".proto")):
            components["gensrc"] = True
        if lower.startswith((".github/", "build-support/")):
            components["build_ci"] = True
        if lower.startswith("thirdparty/"):
            components["thirdparty"] = True
    return components


def extract_tests_run(test_report: str) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    if not test_report:
        return result
    for line in test_report.splitlines():
        clean = line.strip(" -*\t")
        if not clean:
            continue
        lower = clean.lower()
        if any(token in lower for token in ["pass", "passed", "success", "failed", "fail", "skipped", "not run"]):
            status = "pass" if any(t in lower for t in ["pass", "passed", "success"]) else "fail" if "fail" in lower else "skipped" if "skip" in lower else "not_run"
            result.append({"name": clean[:160], "result": status})
    return result[:50]


def parse_review_comments(text: str) -> List[Dict[str, Any]]:
    comments = []
    if not text:
        return comments
    for line in text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        if clean.startswith(("-", "*", ">")) or re.match(r"^\d+[.)]\s+", clean):
            body = re.sub(r"^[-*>\s]+", "", clean)
            severity = "major" if re.search(r"wrong|correctness|bug|must|block|critical|错误|必须", body, re.I) else "minor"
            category = "test" if re.search(r"test|case|测试", body, re.I) else "docs" if re.search(r"doc|文档", body, re.I) else "correctness" if re.search(r"wrong|correctness|错误|结果", body, re.I) else "other"
            comments.append({"category": category, "severity": severity, "comment": body, "reusable_lesson": False})
    return comments[:100]


def build_case_card(args: argparse.Namespace) -> Dict[str, Any]:
    route_text = read_text(args.route_report)
    pr_text = read_text(args.pr_check_report)
    pr_desc_text = read_text(args.pr_description_file)
    test_report_text = read_text(args.test_report_file)
    review_text = read_text(args.review_comments_file)

    route = parse_route_report(route_text)
    pr = parse_pr_check_report(pr_text)
    pr_desc = parse_pr_description(pr_desc_text)
    changed_files = read_changed_files(args.changed_files_file, args.repo_dir, args.base_ref)

    modules = unique_preserve((route.get("matched_modules") or []) + (pr.get("matched_modules") or []))
    patterns = unique_preserve((route.get("matched_patterns") or []) + (pr.get("matched_patterns") or []))
    risks = unique_preserve((route.get("risks") or []) + (pr.get("risks") or []))
    review_rules = unique_preserve((route.get("review_rules") or []) + (pr.get("review_rules") or []))
    recommended_tests = unique_preserve((route.get("recommended_tests") or []) + (pr.get("recommended_tests") or []))
    required_docs = unique_preserve((route.get("required_docs") or []) + (pr.get("required_docs") or []))

    candidate_paths = route.get("candidate_root_cause_paths") or pr.get("candidate_root_cause_paths") or []
    pr_findings = pr.get("findings", [])
    source_type = estimate_source_type(args, route, pr, args.query or pr_desc_text)
    title = args.title or infer_title(args.query, pr_desc_text, patterns, source_type)
    case_id = args.case_id or f"{source_type}-{slugify(title)}-{today()}"
    confidence = args.confidence or pr.get("confidence") or route.get("confidence") or "medium"
    readiness = pr.get("readiness") or "not_run"

    test_paths = [p for p in changed_files if is_test_path(p)]
    docs_paths = [p for p in changed_files if is_doc_path(p)]
    code_paths = [p for p in changed_files if any(pattern.search(p) for pattern in CODE_PATH_PATTERNS) and not is_test_path(p) and not is_doc_path(p)]
    tests_run = extract_tests_run(test_report_text)
    review_comments = parse_review_comments(review_text)

    docs_required = bool(required_docs) or bool(re.search(r"docs? required|need docs|文档", pr_text + route_text, re.I))
    has_docs = bool(docs_paths)
    tests_recorded = bool(test_paths or tests_run or test_report_text)
    changed_files_recorded = bool(changed_files)

    knowledge_update_reasons = infer_knowledge_update_reasons(candidate_paths, pr_findings, review_comments, risks)

    card: Dict[str, Any] = {
        "schema_version": "1.0",
        "artifact_type": "doris_development_case_card",
        "generator": {
            "name": "case_card.py",
            "version": VERSION,
            "generated_at": _dt.datetime.now().replace(microsecond=0).isoformat(),
        },
        "project": "apache/doris",
        "target_branch": args.target_branch,
        "metadata": {
            "case_id": case_id,
            "title": title,
            "source_type": source_type,
            "source_refs": {
                "issue_urls": args.issue_url or [],
                "pr_urls": args.pr_url or [],
                "commit_hashes": args.commit_hash or [],
                "ci_urls": args.ci_url or [],
                "design_docs": [],
            },
            "status": args.status,
            "confidence": confidence if confidence in {"low", "medium", "high"} else "medium",
            "needs_human_review": True,
        },
        "classification": {
            "task_type": source_type,
            "matched_modules": modules,
            "matched_patterns": patterns,
            "matched_risks": risks,
            "matched_review_rules": review_rules,
            "affected_components": affected_components(modules, changed_files),
            "change_scope": classify_scope(changed_files),
            "risk_level": estimate_risk_level(risks, pr_findings),
        },
        "problem": {
            "requirement_or_bug_description": args.query or summarize_text(pr_desc.get("why") or pr_desc_text or route_text or pr_text),
            "expected_behavior": args.expected_behavior or "",
            "actual_behavior": args.actual_behavior or "",
            "reproduction": {
                "is_reproducible": bool(args.reproduction_sql or re.search(r"repro|复现|sql", route_text + pr_text, re.I)),
                "steps": args.reproduction_step or [],
                "sql": args.reproduction_sql or extract_sql_blocks(pr_desc_text + "\n" + test_report_text),
                "config": [],
                "data_setup": [],
            },
            "acceptance_criteria": split_multi(args.acceptance_criteria),
            "non_goals": split_multi(args.non_goals),
        },
        "analysis": {
            "root_cause_category": estimate_root_cause_category(candidate_paths, args.root_cause_category),
            "candidate_root_cause_paths": candidate_paths,
            "actual_root_cause": args.actual_root_cause or "",
            "impact_analysis": {
                "user_visible_change": bool(required_docs or re.search(r"user-facing|用户|sql|function|syntax|behavior", route_text + pr_text + pr_desc_text, re.I)),
                "compatibility_impact": infer_compatibility_impact(risks, pr_desc_text),
                "performance_impact": infer_performance_impact(risks, pr_desc_text + test_report_text),
                "security_impact": "possible" if any("security" in r or "privilege" in r for r in risks) else "none",
                "data_safety_impact": "possible" if any("data" in r or "correctness" in r or "wrong_result" in r for r in risks) else "none",
            },
            "investigation_policy": route.get("investigation_policy") or [],
            "evidence_collected": build_evidence(candidate_paths, test_report_text, pr_desc_text),
            "similar_existing_implementations": {"files": [], "prs": []},
            "design_decisions": [{"decision": args.design_decision or "", "alternatives_considered": [], "tradeoffs": []}],
        },
        "implementation": {
            "changed_files": [
                {"path": p, "change_type": infer_change_type(p), "module": infer_module_from_path(p, modules), "purpose": ""}
                for p in changed_files
            ],
            "generated_files": [p for p in changed_files if p.endswith(('.pb.h', '.pb.cc')) or '/gen_cpp/' in p or '/gen_java/' in p],
            "key_code_changes": [{"summary": args.implementation_summary or "", "files": code_paths}],
            "compatibility_handling": {"required": any("compat" in r for r in risks), "notes": ""},
            "config_changes": {"added": [], "modified": [], "removed": []},
            "api_or_contract_changes": {
                "thrift_changed": any(p.endswith(".thrift") for p in changed_files),
                "proto_changed": any(p.endswith(".proto") for p in changed_files),
                "sql_syntax_changed": any("sql" in p.lower() or "parser" in p.lower() for p in changed_files),
                "user_api_changed": bool(required_docs),
            },
        },
        "validation": {
            "tests_added": [
                {"path": p, "test_type": infer_test_type(p), "purpose": "", "covers_reproduction": source_type == "bugfix"}
                for p in test_paths
            ],
            "tests_modified": [],
            "tests_run": tests_run,
            "minimum_required_tests": recommended_tests,
            "missing_tests": infer_missing_tests(source_type, recommended_tests, tests_recorded, pr_findings),
            "manual_verification": {"performed": bool(args.manual_verification), "steps": split_multi(args.manual_verification)},
            "performance_validation": {"required": any("performance" in r or "perf" in r for r in risks), "summary": ""},
        },
        "review": {
            "reviewer_comments": review_comments,
            "review_findings": [
                {
                    "id": f.get("id"),
                    "severity": f.get("severity"),
                    "summary": f.get("summary"),
                    "detail": f.get("detail", ""),
                    "recommendation": f.get("recommendation", ""),
                    "resolved": False,
                }
                for f in pr_findings
            ],
            "final_review_state": args.review_state,
        },
        "pr": {
            "checklist_result": readiness,
            "description_sections_detected": {k: bool(v) for k, v in pr_desc.items()},
            "pr_description_summary": summarize_text(pr_desc_text),
        },
        "docs": {
            "docs_required": docs_required,
            "docs_added_or_modified": [{"path": p} for p in docs_paths],
            "examples_synced_with_tests": bool(has_docs and test_paths),
            "english_docs_updated": any("en" in p.lower() for p in docs_paths),
            "localized_docs_updated": any("zh" in p.lower() or "cn" in p.lower() for p in docs_paths),
            "docs_follow_up": [] if (not docs_required or has_docs) else ["Add docs update or explain why docs are not required in the PR description."],
        },
        "lessons_learned": {
            "engineering_lessons": split_multi(args.engineering_lesson),
            "common_pitfalls": infer_common_pitfalls(risks, pr_findings),
            "reusable_patterns": infer_reusable_patterns(patterns, candidate_paths),
            "reviewer_preferences": [],
            "testing_lessons": infer_testing_lessons(source_type, recommended_tests, pr_findings),
            "documentation_lessons": [] if not docs_required else ["User-facing behavior changes should include docs or an explicit no-docs rationale."],
        },
        "knowledge_map_updates": {
            "should_update": bool(knowledge_update_reasons or args.force_knowledge_update),
            "proposed_updates": knowledge_update_reasons,
            "new_entities": {
                "modules": [],
                "directories": [],
                "files": [],
                "patterns": [],
                "risks": [],
                "review_rules": [],
                "test_mappings": [],
            },
            "stale_entities_detected": [],
        },
        "quality_gates": {
            "required_fields_completed": bool(title and source_type and modules and patterns),
            "reproduction_or_acceptance_present": bool(args.reproduction_sql or args.acceptance_criteria or source_type != "bugfix"),
            "changed_files_recorded": changed_files_recorded,
            "tests_recorded": tests_recorded,
            "review_resolution_recorded": args.review_state in {"approved", "merged"},
            "docs_decision_recorded": bool((not docs_required) or has_docs or pr_desc_text),
            "knowledge_update_decision_recorded": True,
            "human_review_required_before_promotion": True,
        },
        "promotion_policy": {
            "can_promote": False,
            "reason": "Draft cards require human review before promotion.",
            "suggested_target": "cases/draft/",
        },
        "source_artifacts": {
            "route_report": args.route_report or "",
            "pr_check_report": args.pr_check_report or "",
            "pr_description_file": args.pr_description_file or "",
            "test_report_file": args.test_report_file or "",
            "review_comments_file": args.review_comments_file or "",
            "changed_files_file": args.changed_files_file or "",
        },
    }
    return card


def infer_title(query: Optional[str], pr_desc_text: str, patterns: Sequence[str], source_type: str) -> str:
    if query:
        return query.strip()[:120]
    # Try PR description first heading
    m = re.search(r"^#\s+(.+?)\s*$", pr_desc_text or "", re.M)
    if m:
        return m.group(1).strip()[:120]
    if patterns:
        return f"{source_type}: {patterns[0]}"
    return f"Doris {source_type} case"


def summarize_text(text: str, limit: int = 500) -> str:
    clean = re.sub(r"\s+", " ", text or "").strip()
    return clean[:limit]


def split_multi(values: Optional[Sequence[str]]) -> List[str]:
    result: List[str] = []
    for value in values or []:
        for part in re.split(r"\n|;", value):
            part = part.strip()
            if part:
                result.append(part)
    return result


def extract_sql_blocks(text: str) -> List[str]:
    blocks = []
    for m in re.finditer(r"```(?:sql)?\s*(.*?)```", text or "", re.S | re.I):
        body = m.group(1).strip()
        if body:
            blocks.append(body)
    return blocks[:20]


def infer_compatibility_impact(risks: Sequence[str], text: str) -> str:
    joined = " ".join(risks).lower() + " " + (text or "").lower()
    if "metadata" in joined:
        return "metadata"
    if "rpc" in joined or "thrift" in joined or "proto" in joined:
        return "rpc"
    if "sql" in joined or "syntax" in joined:
        return "sql_syntax"
    if "config" in joined or "default_behavior" in joined:
        return "config"
    if "compat" in joined or "behavior" in joined:
        return "behavior"
    return "unknown" if risks else "none"


def infer_performance_impact(risks: Sequence[str], text: str) -> str:
    joined = " ".join(risks).lower() + " " + (text or "").lower()
    if "measured regression" in joined:
        return "measured_regression"
    if "measured improvement" in joined:
        return "measured_improvement"
    if "performance" in joined or "perf" in joined or "benchmark" in joined:
        return "possible"
    return "none"


def build_evidence(candidates: Sequence[Dict[str, Any]], test_report: str, pr_desc: str) -> Dict[str, Any]:
    required = []
    for candidate in candidates:
        required.extend(candidate.get("evidence_to_collect", []) or [])
    text = (test_report or "") + "\n" + (pr_desc or "")
    collected = []
    for ev in unique_preserve(required):
        ev_norm = normalize_token(ev)
        if ev_norm and re.search(re.escape(ev_norm).replace("_", ".{0,5}"), normalize_token(text)):
            collected.append(ev)
    return {"required": unique_preserve(required), "collected_or_mentioned": collected, "missing": [e for e in unique_preserve(required) if e not in collected]}


def infer_missing_tests(source_type: str, recommended: Sequence[str], tests_recorded: bool, findings: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    missing = []
    if source_type == "bugfix" and not tests_recorded:
        missing.append({"test": "failing reproduction test", "reason": "Bugfix case should capture the failing behavior.", "follow_up_required": True})
    if recommended and not tests_recorded:
        missing.append({"test": ", ".join(recommended[:5]), "reason": "Recommended tests are present in route result but no test evidence was recorded.", "follow_up_required": True})
    for f in findings:
        if str(f.get("id", "")).startswith("PR-TEST") and str(f.get("severity", "")).lower() in {"warning", "manual", "blocked"}:
            missing.append({"test": f.get("id"), "reason": f.get("summary", ""), "follow_up_required": True})
    return missing


def infer_common_pitfalls(risks: Sequence[str], findings: Sequence[Dict[str, Any]]) -> List[str]:
    result = []
    risk_set = {normalize_token(r) for r in risks}
    if "nereids_wrong_result" in risk_set or "query_correctness" in risk_set:
        result.append("Do not assume a Nereids rule bug before comparing Nereids on/off plans and results.")
    if "be_memory_or_resource_leak" in risk_set:
        result.append("BE changes need explicit resource ownership, cancellation, and error-path review.")
    if "flaky_test" in risk_set or "nondeterministic_test" in risk_set:
        result.append("Regression tests should avoid time, ordering, random, or suite-global-state dependence.")
    for f in findings:
        rec = f.get("recommendation")
        if rec:
            result.append(rec)
    return unique_preserve(result)


def infer_reusable_patterns(patterns: Sequence[str], candidates: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    result = []
    for pattern in patterns:
        result.append({"pattern": pattern, "applies_when": [], "avoid_when": []})
    for candidate in candidates:
        cid = candidate.get("id")
        if cid:
            result.append({"pattern": f"root_cause_path:{cid}", "applies_when": candidate.get("evidence_to_collect", []), "avoid_when": []})
    return result


def infer_testing_lessons(source_type: str, recommended: Sequence[str], findings: Sequence[Dict[str, Any]]) -> List[str]:
    lessons = []
    if source_type == "bugfix":
        lessons.append("Bugfixes should first add or identify a failing reproduction case.")
    if recommended:
        lessons.append("Recommended test areas: " + ", ".join(recommended[:8]))
    for f in findings:
        if "test" in str(f.get("id", "")).lower() or "test" in str(f.get("summary", "")).lower():
            if f.get("recommendation"):
                lessons.append(f["recommendation"])
    return unique_preserve(lessons)


def infer_knowledge_update_reasons(candidates: Sequence[Dict[str, Any]], findings: Sequence[Dict[str, Any]], review_comments: Sequence[Dict[str, Any]], risks: Sequence[str]) -> List[Dict[str, Any]]:
    updates = []
    if candidates:
        updates.append({
            "target_file": "development-patterns.yaml",
            "update_type": "clarify",
            "reason": "Candidate root-cause paths were used; verify whether the final root cause adds a reusable diagnostic pattern.",
            "proposed_change": "After human review, add this case as an example under the matched development pattern if it reveals a reusable investigation path.",
            "requires_human_review": True,
        })
    if any("wrong_result" in normalize_token(r) or "correctness" in normalize_token(r) for r in risks):
        updates.append({
            "target_file": "risk-map.yaml",
            "update_type": "clarify",
            "reason": "Query correctness or wrong-result risk is involved.",
            "proposed_change": "Consider linking the accepted case as an example for query correctness risk after root cause is confirmed.",
            "requires_human_review": True,
        })
    for comment in review_comments:
        if comment.get("reusable_lesson"):
            updates.append({
                "target_file": "review-rules.yaml",
                "update_type": "clarify",
                "reason": "Reviewer comment was marked reusable.",
                "proposed_change": comment.get("comment", ""),
                "requires_human_review": True,
            })
    return unique_preserve(updates)


def render_markdown(card: Dict[str, Any]) -> str:
    meta = card["metadata"]
    cls = card["classification"]
    lines = [
        f"# Doris Case Card: {meta.get('title')}",
        "",
        f"- Case ID: `{meta.get('case_id')}`",
        f"- Source type: `{meta.get('source_type')}`",
        f"- Status: `{meta.get('status')}`",
        f"- Confidence: `{meta.get('confidence')}`",
        f"- Needs human review: `{meta.get('needs_human_review')}`",
        "",
        "## Classification",
        "",
        "- Matched modules: " + ", ".join(f"`{x}`" for x in cls.get("matched_modules", [])),
        "- Matched patterns: " + ", ".join(f"`{x}`" for x in cls.get("matched_patterns", [])),
        "- Risk level: `" + str(cls.get("risk_level")) + "`",
        "- Change scope: `" + str(cls.get("change_scope")) + "`",
        "",
        "## Problem",
        "",
        card["problem"].get("requirement_or_bug_description", ""),
        "",
        "## Candidate root cause paths",
        "",
    ]
    candidates = card["analysis"].get("candidate_root_cause_paths", [])
    if candidates:
        for item in candidates:
            lines.append(f"- `{item.get('id')}`: {item.get('description', item.get('name', ''))}")
    else:
        lines.append("- Not captured")
    lines += ["", "## Validation", ""]
    tests_added = card["validation"].get("tests_added", [])
    tests_run = card["validation"].get("tests_run", [])
    missing = card["validation"].get("missing_tests", [])
    lines.append("### Tests added")
    lines.extend([f"- `{t.get('path')}` ({t.get('test_type')})" for t in tests_added] or ["- None recorded"])
    lines.append("")
    lines.append("### Tests run")
    lines.extend([f"- {t.get('name')} → `{t.get('result')}`" for t in tests_run] or ["- None recorded"])
    lines.append("")
    lines.append("### Missing tests")
    lines.extend([f"- {t.get('test')}: {t.get('reason')}" for t in missing] or ["- None detected"])
    lines += ["", "## Review findings", ""]
    findings = card["review"].get("review_findings", [])
    lines.extend([f"- **{f.get('severity')}** `{f.get('id')}`: {f.get('summary')}" for f in findings] or ["- None recorded"])
    lines += ["", "## Knowledge map update suggestions", ""]
    updates = card["knowledge_map_updates"].get("proposed_updates", [])
    lines.extend([f"- `{u.get('target_file')}` / `{u.get('update_type')}`: {u.get('reason')}" for u in updates] or ["- None"])
    lines += ["", "## Quality gates", ""]
    for key, value in card.get("quality_gates", {}).items():
        lines.append(f"- {key}: `{value}`")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a Doris development case card.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--route-report", help="Route report generated by route_request.py.")
    parser.add_argument("--pr-check-report", help="PR check report generated by pr_check.py.")
    parser.add_argument("--pr-description-file", help="Optional PR description markdown file.")
    parser.add_argument("--test-report-file", help="Optional test report file.")
    parser.add_argument("--review-comments-file", help="Optional review comments file.")
    parser.add_argument("--changed-files-file", help="Optional git changed files list.")
    parser.add_argument("--repo-dir", help="Optional Doris repository path. Not used for git collection in v1; stored for context only.")
    parser.add_argument("--base-ref", default="origin/branch-3.1", help="Base ref for context. Not used for git collection in v1.")
    parser.add_argument("--target-branch", default="branch-3.1", help="Target Doris branch recorded in the card.")
    parser.add_argument("--query", help="Original user request, issue title, or PR intent.")
    parser.add_argument("--title", help="Case card title.")
    parser.add_argument("--case-id", help="Stable case ID. Defaults to source-type/title/date slug.")
    parser.add_argument("--source-type", choices=["feature", "bugfix", "refactor", "performance", "test_fix", "docs", "review", "ci_failure", "other"], help="Case source type.")
    parser.add_argument("--status", default="draft", choices=["draft", "human_reviewed", "accepted", "rejected", "archived"], help="Case card status.")
    parser.add_argument("--confidence", choices=["low", "medium", "high"], help="Confidence level.")
    parser.add_argument("--issue-url", action="append", help="Issue URL. Can be repeated.")
    parser.add_argument("--pr-url", action="append", help="PR URL. Can be repeated.")
    parser.add_argument("--commit-hash", action="append", help="Commit hash. Can be repeated.")
    parser.add_argument("--ci-url", action="append", help="CI URL. Can be repeated.")
    parser.add_argument("--expected-behavior", help="Expected behavior.")
    parser.add_argument("--actual-behavior", help="Actual behavior.")
    parser.add_argument("--reproduction-step", action="append", help="Reproduction step. Can be repeated.")
    parser.add_argument("--reproduction-sql", action="append", help="Reproduction SQL. Can be repeated.")
    parser.add_argument("--acceptance-criteria", action="append", help="Acceptance criteria. Can be repeated; semicolon-separated values are split.")
    parser.add_argument("--non-goals", action="append", help="Non-goals. Can be repeated; semicolon-separated values are split.")
    parser.add_argument("--root-cause-category", help="Manual root cause category override.")
    parser.add_argument("--actual-root-cause", help="Confirmed root cause summary.")
    parser.add_argument("--design-decision", help="Key design decision summary.")
    parser.add_argument("--implementation-summary", help="Key implementation summary.")
    parser.add_argument("--manual-verification", action="append", help="Manual verification step. Can be repeated.")
    parser.add_argument("--review-state", default="not_reviewed", choices=["not_reviewed", "changes_requested", "approved", "merged"], help="Final review state.")
    parser.add_argument("--engineering-lesson", action="append", help="Engineering lesson. Can be repeated.")
    parser.add_argument("--force-knowledge-update", action="store_true", help="Force knowledge_map_updates.should_update=true.")
    parser.add_argument("--output", required=False, default="case-card.yaml", help="Output path. .md outputs markdown; otherwise YAML.")
    parser.add_argument("--format", choices=["yaml", "json", "markdown"], default=None, help="Output format. Defaults from extension.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    card = build_case_card(args)
    output_path = args.output
    fmt = args.format
    if fmt is None:
        suffix = Path(output_path).suffix.lower()
        fmt = "markdown" if suffix in {".md", ".markdown"} else "json" if suffix == ".json" else "yaml"
    if fmt == "json":
        content = json.dumps(card, ensure_ascii=False, indent=2)
    elif fmt == "markdown":
        content = render_markdown(card)
    else:
        content = yaml.dump(card, Dumper=NoAliasDumper, allow_unicode=True, sort_keys=False, width=120)
    write_text(output_path, content)
    print(f"Case card status: {card['metadata']['status']}")
    print(f"Case card ID: {card['metadata']['case_id']}")
    print(f"Output written to: {Path(output_path).expanduser().resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
