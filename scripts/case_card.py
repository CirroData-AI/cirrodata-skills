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
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_text
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_text  # type: ignore

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc

VERSION = "2026-07-15-v1.4-patch-execution-lineage"
SCHEMA_VERSION = "cirrodata.case-card/v1"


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


def load_json(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    text = read_text(path)
    if not text.strip():
        return {}
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def load_yaml(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    text = read_text(path)
    if not text.strip():
        return {}
    try:
        value = yaml.safe_load(text)
    except yaml.YAMLError:
        return {}
    return value if isinstance(value, dict) else {}


def nested_get(obj: Any, path: Sequence[str], default: Any = None) -> Any:
    cur = obj
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def first_non_empty(*values: Any) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return None


def as_string_list(value: Any) -> List[str]:
    result: List[str] = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                path = item.get("path") or item.get("file") or item.get("name") or item.get("suite_path") or item.get("test")
                if path:
                    result.append(str(path))
    elif isinstance(value, str):
        result.append(value)
    return unique_preserve(result)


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


def slugify(value: str, default: str = "cirrodata-case") -> str:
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


def parse_evidence_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    evidence = data.get("evidence") if isinstance(data.get("evidence"), dict) else data
    reproduction = evidence.get("reproduction") if isinstance(evidence.get("reproduction"), dict) else {}
    source = first_non_empty(reproduction.get("source"), evidence.get("source"), data.get("source"), "")
    status = first_non_empty(reproduction.get("status"), evidence.get("status"), "unknown")
    return {
        "status": status,
        "source": source,
        "confidence": first_non_empty(reproduction.get("confidence"), evidence.get("confidence"), ""),
        "human_review_required": bool(first_non_empty(reproduction.get("human_review_required"), evidence.get("human_review_required"), False)),
        "result_comparison": first_non_empty(reproduction.get("result_comparison"), evidence.get("result_comparison"), ""),
        "minimal_reproduction_sql_present": bool(first_non_empty(evidence.get("minimal_reproduction_sql"), evidence.get("sql"), data.get("minimal_reproduction_sql"))),
        "expected_result_present": bool(first_non_empty(evidence.get("expected_result"), data.get("expected_result"))),
        "actual_result_present": bool(first_non_empty(evidence.get("actual_result"), data.get("actual_result"))),
    }


def normalize_patch_permission(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return {
            "status": value.get("status") or "unknown",
            "reason": value.get("reason") or "",
            "required_before_patch": as_string_list(value.get("required_before_patch")),
        }
    return {"status": "unknown", "reason": "", "required_before_patch": []}


def parse_patch_plan_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    permission = normalize_patch_permission(data.get("patch_permission"))
    evidence = data.get("evidence") if isinstance(data.get("evidence"), dict) else {}
    candidates = []
    for key in ("selected_files", "candidate_files", "production_files", "implementation_files", "files_to_inspect"):
        candidates.extend(as_string_list(data.get(key)))
    for section_name in ("plan", "patch_plan", "implementation", "context", "reading_order"):
        section = data.get(section_name)
        if isinstance(section, dict):
            for key in ("selected_files", "candidate_files", "production_files", "files", "allowed_files"):
                candidates.extend(as_string_list(section.get(key)))
    missing = evidence.get("missing") if isinstance(evidence.get("missing"), list) else []
    available = evidence.get("available") if isinstance(evidence.get("available"), list) else []
    return {
        "patch_permission": permission,
        "candidate_files": unique_preserve(candidates),
        "evidence_missing": missing,
        "evidence_available": available,
    }


def parse_context_pack_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    selected_tests: List[str] = []
    for key in ("selected_tests", "tests", "recommended_tests", "required_tests"):
        selected_tests.extend(as_string_list(data.get(key)))
    for section_name in ("test_plan", "tests", "context", "agent_instructions"):
        section = data.get(section_name)
        if isinstance(section, dict):
            for key in ("selected_tests", "recommended_tests", "required_tests", "tests"):
                selected_tests.extend(as_string_list(section.get(key)))
        elif isinstance(section, list):
            selected_tests.extend(as_string_list(section))
    files: List[str] = []
    for key in ("selected_files", "context_files", "files"):
        files.extend(as_string_list(data.get(key)))
    return {"required_tests": unique_preserve(selected_tests), "context_files": unique_preserve(files)}


def parse_spec_change_artifact(data: Dict[str, Any], spec_dir: Optional[str]) -> Dict[str, Any]:
    summary = first_non_empty(
        data.get("summary"),
        data.get("proposal_summary"),
        nested_get(data, ["proposal", "summary"]),
        nested_get(data, ["change", "summary"]),
        "",
    )
    if not summary and spec_dir:
        proposal = read_text(str(Path(spec_dir).expanduser() / "proposal.md"))
        summary = summarize_text(proposal, 500)
    requirements = []
    for key in ("requirements", "requirement_deltas", "acceptance_criteria"):
        requirements.extend(as_string_list(data.get(key)))
    non_goals = as_string_list(data.get("non_goals"))
    return {"summary": summary or "", "requirements": unique_preserve(requirements), "non_goals": non_goals}


def parse_patch_apply_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    manifest = data.get("manifest") if isinstance(data.get("manifest"), dict) else data
    allowed = []
    forbidden = []
    required_tests = []
    for key in ("allowed_files", "editable_files", "files_allowed"):
        allowed.extend(as_string_list(manifest.get(key)))
    for key in ("forbidden_files", "blocked_files", "files_forbidden"):
        forbidden.extend(as_string_list(manifest.get(key)))
    for key in ("required_tests", "tests", "validation_tests"):
        required_tests.extend(as_string_list(manifest.get(key)))
    return {
        "permission": first_non_empty(manifest.get("permission"), manifest.get("status"), "unknown"),
        "allowed_files": unique_preserve(allowed),
        "forbidden_files": unique_preserve(forbidden),
        "required_tests": unique_preserve(required_tests),
        "edit_intent": as_string_list(manifest.get("edit_intent")),
        "review_focus": as_string_list(manifest.get("review_focus")),
    }


def parse_regression_matrix(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Any] = []
    for key in ("candidates", "results", "matrix", "executions"):
        if isinstance(data.get(key), list):
            rows = data[key]
            break
    if not rows and isinstance(data.get("report"), dict):
        for key in ("candidates", "results", "matrix", "executions"):
            if isinstance(data["report"].get(key), list):
                rows = data["report"][key]
                break
    matrix: List[Dict[str, Any]] = []
    for i, item in enumerate(rows):
        if not isinstance(item, dict):
            continue
        suite = first_non_empty(item.get("suite_name"), item.get("name"), item.get("test_name"), item.get("candidate"), item.get("source_test"), item.get("suite_path"), f"candidate_{i + 1}")
        status = first_non_empty(item.get("status"), item.get("reproduction_status"), item.get("result"), item.get("classification"), "unknown")
        comparison = first_non_empty(item.get("comparison"), item.get("result_comparison"), item.get("reason"), item.get("diagnostic"), "")
        matrix.append({
            "index": item.get("index") or i + 1,
            "suite": suite,
            "status": status,
            "comparison": comparison,
            "runner_summary": first_non_empty(item.get("runner_summary"), item.get("summary"), item.get("decision_reason"), ""),
            "log": first_non_empty(item.get("log_path"), item.get("log"), item.get("combined_log"), ""),
        })
    if not matrix and data:
        candidates_executed = data.get("candidates_executed")
        decision = str(data.get("decision") or "")
        if candidates_executed == 0 or "no regression" in decision.lower() or "no_candidates" in decision.lower():
            matrix.append({
                "index": 1,
                "suite": "__no_regression_candidates__",
                "status": "no_candidates",
                "comparison": "validation_incomplete",
                "runner_summary": decision or "No regression candidates were available.",
                "log": "",
            })
    return matrix


def parse_test_execution_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        return {"status": "not_recorded", "passed": None, "summary": {}, "tests_run": []}
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else data
    status = first_non_empty(data.get("status"), summary.get("status") if isinstance(summary, dict) else "", "unknown")
    tests: List[Dict[str, Any]] = []
    for key in ("results", "tests", "executed_tests"):
        if isinstance(data.get(key), list):
            for item in data[key]:
                if not isinstance(item, dict):
                    continue
                name = first_non_empty(item.get("name"), item.get("path"), item.get("test"), item.get("candidate"), "")
                result = first_non_empty(item.get("status"), item.get("result"), "unknown")
                tests.append({
                    "name": name,
                    "result": result,
                    "returncode": item.get("returncode"),
                    "command": item.get("command") or "",
                    "log": item.get("log") or item.get("log_path") or "",
                })
            break
    failed = 0
    passed_count = 0
    if isinstance(summary, dict):
        try:
            failed = int(summary.get("failed", data.get("failed", 0)) or 0)
        except Exception:
            failed = 0
        try:
            passed_count = int(summary.get("passed", data.get("passed", 0)) or 0)
        except Exception:
            passed_count = 0
    passed = status == "passed" or (failed == 0 and passed_count > 0)
    return {
        "status": status,
        "passed": passed,
        "summary": {
            "total_candidates": first_non_empty(data.get("total_candidates"), summary.get("total_candidates") if isinstance(summary, dict) else None, ""),
            "total_executed": first_non_empty(data.get("total_executed"), summary.get("total_executed") if isinstance(summary, dict) else None, ""),
            "passed": first_non_empty(data.get("passed"), summary.get("passed") if isinstance(summary, dict) else None, ""),
            "failed": first_non_empty(data.get("failed"), summary.get("failed") if isinstance(summary, dict) else None, ""),
        },
        "tests_run": tests,
    }


def parse_failure_analysis_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        return {"overall_status": "not_recorded", "dominant_category": "", "recommended_next_action": "", "findings_count": 0}
    findings = data.get("findings") if isinstance(data.get("findings"), list) else []
    return {
        "overall_status": first_non_empty(data.get("overall_status"), data.get("status"), "unknown"),
        "dominant_category": first_non_empty(data.get("dominant_category"), data.get("category"), ""),
        "recommended_next_action": first_non_empty(data.get("recommended_next_action"), data.get("next_action"), ""),
        "findings_count": len(findings),
    }


def parse_agent_loop_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        return {"status": "not_recorded", "next_action": ""}
    return {
        "status": first_non_empty(data.get("status"), nested_get(data, ["state", "status"]), "unknown"),
        "next_action": first_non_empty(data.get("next_action"), data.get("recommended_next_action"), nested_get(data, ["state", "next_action"]), ""),
    }


def parse_patch_execution_artifact(data: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(data, dict) or not data:
        return {"status": "not_recorded", "paths": [], "approval_matched": False}
    patch = data.get("patch") if isinstance(data.get("patch"), dict) else {}
    approval = data.get("approval") if isinstance(data.get("approval"), dict) else {}
    return {
        "status": first_non_empty(data.get("status"), "unknown"),
        "paths": as_string_list(patch.get("paths")),
        "approval_matched": approval.get("matched") is True,
    }


def build_flow_summary(
    evidence_info: Dict[str, Any],
    patch_info: Dict[str, Any],
    spec_info: Dict[str, Any],
    patch_apply: Dict[str, Any],
    regression_matrix: List[Dict[str, Any]],
    context_info: Dict[str, Any],
    test_execution_info: Optional[Dict[str, Any]] = None,
    failure_analysis_info: Optional[Dict[str, Any]] = None,
    agent_loop_info: Optional[Dict[str, Any]] = None,
    patch_execution_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    test_execution_info = test_execution_info or {}
    failure_analysis_info = failure_analysis_info or {}
    agent_loop_info = agent_loop_info or {}
    patch_execution_info = patch_execution_info or {}
    patch_permission = patch_info.get("patch_permission", {})
    allowed_files = patch_apply.get("allowed_files") or patch_info.get("candidate_files") or []
    required_tests = unique_preserve((patch_apply.get("required_tests") or []) + (context_info.get("required_tests") or []))
    status = patch_permission.get("status") or "unknown"
    repro_status = evidence_info.get("status") or "unknown"
    regression_statuses = {str(r.get("status") or "") for r in regression_matrix}
    failure_status = failure_analysis_info.get("overall_status") or ""
    failure_category = failure_analysis_info.get("dominant_category") or ""
    loop_status = agent_loop_info.get("status") or ""

    if loop_status and loop_status not in {"not_recorded", "unknown"}:
        final_decision = loop_status
    elif failure_status == "failure":
        final_decision = "validation_failed_needs_analysis"
    elif failure_status == "warning" and failure_category == "validation incomplete":
        final_decision = "validation_incomplete_no_regression_candidates"
    elif "no_candidates" in regression_statuses:
        final_decision = "validation_incomplete_no_regression_candidates"
    elif test_execution_info.get("passed") is True and status == "patch_allowed":
        final_decision = "selected_tests_passed_needs_regression_review"
    elif status == "patch_allowed" and allowed_files:
        final_decision = "patch_manifest_ready"
    elif status == "patch_allowed":
        final_decision = "patch_allowed_but_no_allowed_files"
    elif status == "investigation_only":
        final_decision = "investigation_only"
    elif repro_status == "not_reproduced":
        final_decision = "blocked_not_reproduced"
    elif repro_status in {"imported_from_issue", "reproduced"}:
        final_decision = "evidence_ready_needs_patch_plan"
    else:
        final_decision = "needs_human_review"
    return {
        "reproduction_status": repro_status,
        "evidence_source": evidence_info.get("source") or "",
        "patch_permission_status": status,
        "patch_permission_reason": patch_permission.get("reason") or "",
        "spec_change_summary": spec_info.get("summary") or "",
        "allowed_files": unique_preserve(allowed_files),
        "forbidden_files": patch_apply.get("forbidden_files") or [],
        "required_tests": required_tests,
        "regression_candidates_matrix": regression_matrix,
        "post_patch_validation": {
            "selected_tests_status": test_execution_info.get("status") or "not_recorded",
            "selected_tests_passed": test_execution_info.get("passed"),
            "selected_tests_summary": test_execution_info.get("summary") or {},
            "failure_analysis_status": failure_analysis_info.get("overall_status") or "not_recorded",
            "failure_analysis_dominant_category": failure_analysis_info.get("dominant_category") or "",
            "failure_analysis_next_action": failure_analysis_info.get("recommended_next_action") or "",
            "agent_patch_loop_status": agent_loop_info.get("status") or "not_recorded",
            "agent_patch_loop_next_action": agent_loop_info.get("next_action") or "",
            "patch_execution_status": patch_execution_info.get("status") or "not_recorded",
            "patch_execution_paths": patch_execution_info.get("paths") or [],
            "patch_execution_approval_matched": patch_execution_info.get("approval_matched") is True,
        },
        "final_decision": final_decision,
    }


def build_case_card(args: argparse.Namespace) -> Dict[str, Any]:
    route_text = read_text(args.route_report)
    pr_text = read_text(args.pr_check_report)
    pr_desc_text = read_text(args.pr_description_file)
    test_report_text = read_text(args.test_report_file)
    review_text = read_text(args.review_comments_file)

    evidence_data = load_yaml(args.evidence_file)
    patch_plan_data = load_json(args.patch_plan_json)
    context_pack_data = load_json(args.context_pack_json)
    spec_change_data = load_json(args.spec_change_json)
    patch_apply_data = load_json(args.patch_edit_manifest)
    regression_report_data = load_json(args.regression_report_json)
    test_execution_data = load_json(args.test_execution_report_json)
    failure_analysis_data = load_json(args.failure_analysis_json)
    agent_loop_data = load_json(args.agent_loop_state_json)
    patch_execution_data = load_json(args.patch_execution_report_json)

    evidence_info = parse_evidence_artifact(evidence_data)
    patch_info = parse_patch_plan_artifact(patch_plan_data)
    context_info = parse_context_pack_artifact(context_pack_data)
    spec_info = parse_spec_change_artifact(spec_change_data, args.spec_change_dir)
    patch_apply_info = parse_patch_apply_artifact(patch_apply_data)
    regression_matrix = parse_regression_matrix(regression_report_data)
    test_execution_info = parse_test_execution_artifact(test_execution_data)
    failure_analysis_info = parse_failure_analysis_artifact(failure_analysis_data)
    agent_loop_info = parse_agent_loop_artifact(agent_loop_data)
    patch_execution_info = parse_patch_execution_artifact(patch_execution_data)
    flow_summary = build_flow_summary(
        evidence_info,
        patch_info,
        spec_info,
        patch_apply_info,
        regression_matrix,
        context_info,
        test_execution_info,
        failure_analysis_info,
        agent_loop_info,
        patch_execution_info,
    )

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
    tests_run = test_execution_info.get("tests_run") or extract_tests_run(test_report_text)
    review_comments = parse_review_comments(review_text)

    docs_required = bool(required_docs) or bool(re.search(r"docs? required|need docs|文档", pr_text + route_text, re.I))
    has_docs = bool(docs_paths)
    tests_recorded = bool(test_paths or tests_run or test_report_text or test_execution_info.get("status") not in {None, "", "not_recorded"})
    changed_files_recorded = bool(changed_files)

    knowledge_update_reasons = infer_knowledge_update_reasons(candidate_paths, pr_findings, review_comments, risks)

    card: Dict[str, Any] = {
        "schema_version": "1.0",
        "artifact_type": "cirrodata_development_case_card",
        "generator": {
            "name": "case_card.py",
            "version": VERSION,
            "generated_at": _dt.datetime.now().replace(microsecond=0).isoformat(),
        },
        "project": args.project,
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
        "flow_summary": flow_summary,
        "evidence_artifacts": {
            "reproduction": evidence_info,
            "patch_permission": patch_info.get("patch_permission", {}),
            "spec_change": spec_info,
            "patch_apply": patch_apply_info,
            "test_execution": test_execution_info,
            "failure_analysis": failure_analysis_info,
            "agent_patch_loop": agent_loop_info,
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
            "evidence_file": args.evidence_file or "",
            "patch_plan_json": args.patch_plan_json or "",
            "context_pack_json": args.context_pack_json or "",
            "spec_change_json": args.spec_change_json or "",
            "spec_change_dir": args.spec_change_dir or "",
            "patch_edit_manifest": args.patch_edit_manifest or "",
            "regression_report_json": args.regression_report_json or "",
            "test_execution_report_json": args.test_execution_report_json or "",
            "failure_analysis_json": args.failure_analysis_json or "",
            "agent_loop_state_json": args.agent_loop_state_json or "",
            "patch_execution_report_json": args.patch_execution_report_json or "",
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
        f"# CirroData Case Card: {meta.get('title')}",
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
        "## Flow summary",
        "",
    ]
    flow = card.get("flow_summary", {})
    lines.extend([
        f"- Reproduction status: `{flow.get('reproduction_status', 'unknown')}`",
        f"- Evidence source: `{flow.get('evidence_source', '')}`",
        f"- Patch permission: `{flow.get('patch_permission_status', 'unknown')}`",
        f"- Final decision: `{flow.get('final_decision', 'unknown')}`",
        f"- Patch permission reason: {flow.get('patch_permission_reason', '')}",
        "",
        "### Spec change summary",
        "",
        flow.get("spec_change_summary", "") or "Not captured",
        "",
        "### Allowed files",
    ])
    lines.extend([f"- `{x}`" for x in flow.get("allowed_files", [])] or ["- None recorded"])
    lines.extend(["", "### Forbidden files"])
    lines.extend([f"- `{x}`" for x in flow.get("forbidden_files", [])] or ["- None recorded"])
    lines.extend(["", "### Required tests"])
    lines.extend([f"- `{x}`" for x in flow.get("required_tests", [])] or ["- None recorded"])
    lines.extend(["", "### Regression candidates matrix"])
    matrix = flow.get("regression_candidates_matrix", [])
    if matrix:
        lines.append("| # | suite | status | comparison |")
        lines.append("|---:|---|---|---|")
        for row in matrix:
            lines.append(f"| {row.get('index')} | `{row.get('suite')}` | `{row.get('status')}` | {row.get('comparison', '')} |")
    else:
        lines.append("- None recorded")
    validation_flow = flow.get("post_patch_validation") or {}
    lines.extend([
        "",
        "### Post-patch validation",
        f"- Selected tests status: `{validation_flow.get('selected_tests_status', 'not_recorded')}`",
        f"- Selected tests passed: `{validation_flow.get('selected_tests_passed')}`",
        f"- Failure analysis status: `{validation_flow.get('failure_analysis_status', 'not_recorded')}`",
        f"- Failure analysis category: `{validation_flow.get('failure_analysis_dominant_category', '')}`",
        f"- Agent patch loop status: `{validation_flow.get('agent_patch_loop_status', 'not_recorded')}`",
        f"- Agent next action: {validation_flow.get('agent_patch_loop_next_action', '') or validation_flow.get('failure_analysis_next_action', '')}",
        f"- Patch execution status: `{validation_flow.get('patch_execution_status', 'not_recorded')}`",
        f"- Patch execution approval matched: `{validation_flow.get('patch_execution_approval_matched')}`",
    ])
    lines += [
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
    parser = argparse.ArgumentParser(description="Generate a CirroData/Doris development case card.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--route-report", help="Route report generated by route_request.py.")
    parser.add_argument("--pr-check-report", help="PR check report generated by pr_check.py.")
    parser.add_argument("--pr-description-file", help="Optional PR description markdown file.")
    parser.add_argument("--test-report-file", help="Optional test report file.")
    parser.add_argument("--test-execution-report-json", default=".skill-runs/test-runs/test-execution-report.json", help="Optional structured selected test execution report JSON.")
    parser.add_argument("--failure-analysis-json", default=".skill-runs/failure-analysis.json", help="Optional failure analysis JSON generated by failure_log_analyzer.py.")
    parser.add_argument("--agent-loop-state-json", default=".skill-runs/agent-patch-loop/loop-state.json", help="Optional agent patch loop state JSON.")
    parser.add_argument("--patch-execution-report-json", default=".skill-runs/patch-execution/patch-execution-report.json", help="Optional manifest-constrained patch execution report JSON.")
    parser.add_argument("--review-comments-file", help="Optional review comments file.")
    parser.add_argument("--changed-files-file", help="Optional git changed files list.")
    parser.add_argument("--repo-dir", help="Optional Doris/CirroData repository path. Not used for git collection in v1; stored for context only.")
    parser.add_argument("--base-ref", default="origin/branch-3.1", help="Base ref for context. Not used for git collection in v1.")
    parser.add_argument("--target-branch", default="branch-3.1", help="Target branch recorded in the card.")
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
    parser.add_argument("--project", default="cirrodata/doris", help="Project identifier recorded in the card.")
    parser.add_argument("--evidence-file", default=".skill-runs/evidence.yaml", help="Optional evidence.yaml generated by regression runner or import_issue_evidence.py.")
    parser.add_argument("--patch-plan-json", default=".skill-runs/patch-plan.json", help="Optional patch-plan.json generated by patch_planner.py.")
    parser.add_argument("--context-pack-json", default=".skill-runs/context-pack/context-pack.json", help="Optional context-pack.json generated by context_pack.py.")
    parser.add_argument("--spec-change-json", default=".skill-runs/spec-change/spec-change.json", help="Optional spec-change.json generated by spec_change.py.")
    parser.add_argument("--spec-change-dir", default=".skill-runs/spec-change", help="Optional spec-change output directory used to summarize proposal.md when JSON has no summary.")
    parser.add_argument("--patch-edit-manifest", default=".skill-runs/patch-apply/patch-edit-manifest.json", help="Optional patch-edit-manifest.json generated by apply_patch_plan.py.")
    parser.add_argument("--regression-report-json", default=".skill-runs/evidence-candidates/regression-batch-execution-report.json", help="Optional regression batch execution report JSON.")
    parser.add_argument("--output", required=False, default="case-card.yaml", help="Output path. .md outputs markdown; otherwise YAML.")
    parser.add_argument("--format", choices=["yaml", "json", "markdown"], default=None, help="Output format. Defaults from extension.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_path = Path(args.output).expanduser()
    card = attach_artifact_metadata(
        build_case_card(args),
        schema_version=SCHEMA_VERSION,
        artifact_type="case_card",
        producer_name="case_card.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=[
            args.route_report,
            args.pr_check_report,
            args.pr_description_file,
            args.test_report_file,
            args.review_comments_file,
            args.changed_files_file,
            args.evidence_file,
            args.patch_plan_json,
            args.context_pack_json,
            args.spec_change_json,
            args.patch_edit_manifest,
            args.regression_report_json,
            args.test_execution_report_json,
            args.failure_analysis_json,
            args.agent_loop_state_json,
            args.patch_execution_report_json,
        ],
    )
    fmt = args.format
    if fmt is None:
        suffix = output_path.suffix.lower()
        fmt = "markdown" if suffix in {".md", ".markdown"} else "json" if suffix == ".json" else "yaml"
    if fmt == "json":
        content = json.dumps(card, ensure_ascii=False, indent=2)
    elif fmt == "markdown":
        content = render_markdown(card)
    else:
        content = yaml.dump(card, Dumper=NoAliasDumper, allow_unicode=True, sort_keys=False, width=120)
    atomic_write_text(output_path, content + ("" if content.endswith("\n") else "\n"))
    print(f"Case card status: {card['metadata']['status']}")
    print(f"Case card ID: {card['metadata']['case_id']}")
    print(f"Output written to: {output_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
