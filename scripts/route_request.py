#!/usr/bin/env python3
"""
Route a natural-language request, issue, CI log, or git diff to the relevant
Apache Doris Knowledge Map entries.

This script is intentionally lightweight and deterministic. It does not call an
LLM. It reads the YAML files under knowledge-map/ and returns matched modules,
development patterns, directories, tests, docs, risks, review rules, and a
recommended next-step plan.

Examples:
  python3 scripts/route_request.py \
    --knowledge-map-dir ./knowledge-map \
    --query "修复 Nereids 下 count distinct 查询结果错误"

  git diff --name-only origin/branch-3.1...HEAD > /tmp/changed.txt
  python3 scripts/route_request.py \
    --knowledge-map-dir ./knowledge-map \
    --input-file issue.md \
    --changed-files-file /tmp/changed.txt \
    --format yaml

  python3 scripts/route_request.py \
    --knowledge-map-dir ./knowledge-map \
    --diff-file patch.diff \
    --format markdown
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc

VERSION = "2026-06-30-v1-knowledge-map-router"

DEFAULT_MAP_FILES = {
    "modules": "modules.yaml",
    "directories": "directories.yaml",
    "files": "files.yaml",
    "patterns": "development-patterns.yaml",
    "tests": "test-map.yaml",
    "docs": "docs-map.yaml",
    "risks": "risk-map.yaml",
    "review_rules": "review-rules.yaml",
    "router": "router.yaml",
    "commands": "commands.yaml",
}

KEYWORD_WEIGHT = 3
PATH_WEIGHT = 6
PATTERN_NAME_WEIGHT = 2
MODULE_NAME_WEIGHT = 2
MAX_ROUTE_DETAILS = 10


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


def unique_keep_order(items: Iterable[Any]) -> List[Any]:
    seen: Set[str] = set()
    result: List[Any] = []
    for item in items:
        if item is None:
            continue
        key = json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data if isinstance(data, dict) else {}


def load_knowledge_maps(knowledge_map_dir: Path) -> Dict[str, Dict[str, Any]]:
    maps: Dict[str, Dict[str, Any]] = {}
    for key, filename in DEFAULT_MAP_FILES.items():
        maps[key] = load_yaml(knowledge_map_dir / filename)
    return maps


def text_from_sources(query: Optional[str], input_file: Optional[Path], diff_file: Optional[Path]) -> str:
    parts: List[str] = []
    if query:
        parts.append(query)
    if input_file:
        parts.append(input_file.read_text(encoding="utf-8", errors="replace"))
    if diff_file:
        parts.append(diff_file.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts).strip()


def extract_changed_files_from_text(text: str) -> List[str]:
    files: List[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # git diff --git a/foo b/foo
        m = re.match(r"diff --git a/(.*?) b/(.*)$", line)
        if m:
            files.append(m.group(2))
            continue
        # git name-status: M\tfoo/bar
        m = re.match(r"^[AMDRCU]\d*\s+(.+)$", line)
        if m:
            files.append(m.group(1).strip())
            continue
        # --name-only style or path-looking line.
        if "/" in line and not line.startswith(("+++", "---", "@@", "+", "-")):
            if re.search(r"\.(java|cpp|cc|c|h|hpp|proto|thrift|groovy|md|sh|py|yaml|yml|xml|json|gradle|cmake|txt)$", line) or line.endswith("/"):
                files.append(line)
    cleaned = []
    for item in files:
        item = item.strip().strip('"').strip("'")
        item = item[2:] if item.startswith("./") else item
        item = item.replace("a/", "", 1) if item.startswith("a/") else item
        item = item.replace("b/", "", 1) if item.startswith("b/") else item
        if item and item not in {"/dev/null"}:
            cleaned.append(item)
    return unique_keep_order(cleaned)


def read_changed_files(path: Optional[Path]) -> List[str]:
    if not path:
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    return extract_changed_files_from_text(text)


def match_keyword(text_lower: str, keyword: str) -> bool:
    kw = str(keyword or "").strip()
    if not kw:
        return False
    return kw.lower() in text_lower


def path_matches(pattern: str, changed_files: Sequence[str]) -> bool:
    if not pattern or not changed_files:
        return False
    pat = pattern.strip()
    pat = pat[2:] if pat.startswith("./") else pat
    # Treat plain directories as prefix matches.
    if pat.endswith("/"):
        return any(f.startswith(pat) for f in changed_files)
    return any(fnmatch.fnmatch(f, pat) or f.startswith(pat.rstrip("*")) for f in changed_files)


def score_route(route: Dict[str, Any], text_lower: str, changed_files: Sequence[str]) -> Tuple[int, List[str]]:
    match = route.get("match", {}) if isinstance(route.get("match"), dict) else {}
    score = 0
    reasons: List[str] = []

    for keyword in as_list(match.get("keywords")):
        if isinstance(keyword, str) and match_keyword(text_lower, keyword):
            score += KEYWORD_WEIGHT
            reasons.append(f"keyword:{keyword}")

    for pattern in as_list(match.get("paths")):
        if isinstance(pattern, str) and path_matches(pattern, changed_files):
            score += PATH_WEIGHT
            reasons.append(f"path:{pattern}")

    # Some pattern routes place output under match.output; ignore it for scoring.
    return score, reasons


def extract_route_output(route: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(route.get("output"), dict):
        return route["output"]
    match = route.get("match")
    if isinstance(match, dict) and isinstance(match.get("output"), dict):
        return match["output"]
    return {}


def build_indexes(maps: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    indexes: Dict[str, Dict[str, Dict[str, Any]]] = {
        "modules": {},
        "patterns": {},
        "tests": {},
        "docs": {},
        "risks": {},
        "review_rules": {},
        "files": {},
        "file_groups": {},
    }

    for module in as_list(maps["modules"].get("modules")):
        if not isinstance(module, dict):
            continue
        names = [module.get("id"), module.get("name")] + as_list(module.get("aliases"))
        for sub in as_list(module.get("submodules")):
            if isinstance(sub, dict):
                names.extend([sub.get("id"), sub.get("name")])
                names.extend(as_list(sub.get("aliases")))
            elif isinstance(sub, str):
                names.append(sub)
        for name in names:
            if name:
                indexes["modules"][normalize_token(name)] = module

    for pattern in as_list(maps["patterns"].get("patterns")):
        if isinstance(pattern, dict):
            for key in ("id", "name"):
                if pattern.get(key):
                    indexes["patterns"][normalize_token(pattern[key])] = pattern

    for test in as_list(maps["tests"].get("test_mappings")):
        if isinstance(test, dict):
            for key in ("id", "name", "change_area"):
                if test.get(key):
                    indexes["tests"][normalize_token(test[key])] = test

    for doc in as_list(maps["docs"].get("doc_change_mappings")):
        if isinstance(doc, dict):
            for key in ("id", "change_type", "name"):
                if doc.get(key):
                    indexes["docs"][normalize_token(doc[key])] = doc

    risk_map = maps["risks"]
    for group in ("risk_taxonomy", "cross_cutting_risks"):
        for risk in as_list(risk_map.get(group)):
            if isinstance(risk, dict):
                for key in ("id", "risk_id", "name"):
                    if risk.get(key):
                        indexes["risks"][normalize_token(risk[key])] = risk

    for rule in as_list(maps["review_rules"].get("review_rules")):
        if isinstance(rule, dict):
            for key in ("id", "rule_id", "name"):
                if rule.get(key):
                    indexes["review_rules"][normalize_token(rule[key])] = rule

    for item in as_list(maps["files"].get("key_files")):
        if isinstance(item, dict):
            path = item.get("path") or item.get("file")
            if path:
                indexes["files"][normalize_token(path)] = item
    for group in as_list(maps["files"].get("file_groups")):
        if isinstance(group, dict):
            for key in ("id", "name", "module"):
                if group.get(key):
                    indexes["file_groups"][normalize_token(group[key])] = group

    return indexes


def add_output(acc: Dict[str, List[Any]], output: Dict[str, Any]) -> None:
    field_map = {
        "modules": "matched_modules",
        "patterns": "matched_patterns",
        "directories": "related_directories",
        "tests": "recommended_tests",
        "docs": "required_docs",
        "risks": "risks",
        "review_rules": "review_rules",
        "required_outputs": "required_outputs",
    }
    for source_key, target_key in field_map.items():
        for item in as_list(output.get(source_key)):
            acc[target_key].append(item)


def infer_from_indexes(acc: Dict[str, List[Any]], indexes: Dict[str, Dict[str, Dict[str, Any]]], text_lower: str, changed_files: Sequence[str]) -> None:
    # Add direct mentions of module and pattern names.
    for norm, module in indexes["modules"].items():
        display = module.get("name") or module.get("id") or norm
        if str(display).lower() in text_lower or norm.replace("_", " ") in text_lower:
            acc["matched_modules"].append(display)
    for norm, pattern in indexes["patterns"].items():
        names = [pattern.get("id"), pattern.get("name")] + as_list(pattern.get("user_intents"))
        if any(isinstance(n, str) and n.lower() in text_lower for n in names):
            acc["matched_patterns"].append(pattern.get("id") or pattern.get("name"))

    # Add matching file groups based on changed paths.
    for group in indexes["file_groups"].values():
        paths = as_list(group.get("paths") or group.get("matched_paths") or group.get("related_paths"))
        if any(isinstance(p, str) and path_matches(p, changed_files) for p in paths):
            if group.get("module"):
                acc["matched_modules"].append(group["module"])
            acc["related_file_groups"].append(group.get("name") or group.get("id") or group.get("module"))
            acc["related_directories"].extend(paths)


def expand_patterns(acc: Dict[str, List[Any]], indexes: Dict[str, Dict[str, Dict[str, Any]]]) -> None:
    pattern_ids = unique_keep_order(acc.get("matched_patterns", []))
    for pattern_id in pattern_ids:
        pattern = indexes["patterns"].get(normalize_token(pattern_id))
        if not pattern:
            continue
        acc["matched_modules"].extend(as_list(pattern.get("likely_modules")))
        acc["related_directories"].extend(as_list(pattern.get("likely_paths")))
        acc["required_outputs"].extend(as_list(pattern.get("required_outputs")))
        acc["risk_notes"].extend(as_list(pattern.get("risk_points")))
        acc["review_focus"].extend(as_list(pattern.get("review_focus")))
        acc["pre_pr_checks"].extend(as_list(pattern.get("pre_pr_checks")))

        test_strategy = pattern.get("test_strategy")
        if isinstance(test_strategy, dict):
            acc["recommended_tests"].extend(as_list(test_strategy.get("required_tests")))
            acc["test_focus"].extend(as_list(test_strategy.get("test_focus")))
        elif test_strategy:
            acc["test_focus"].extend(as_list(test_strategy))

        docs_strategy = pattern.get("docs_strategy")
        if isinstance(docs_strategy, dict):
            if docs_strategy.get("required") is True:
                acc["required_docs"].append(pattern.get("id") or pattern_id)
            acc["doc_targets"].extend(as_list(docs_strategy.get("likely_doc_targets")))
            acc["doc_focus"].extend(as_list(docs_strategy.get("required_content")))

        workflow = pattern.get("agent_workflow")
        if workflow:
            acc["agent_workflow"].extend(as_list(workflow))


def expand_tests_docs_risks_rules(acc: Dict[str, List[Any]], indexes: Dict[str, Dict[str, Dict[str, Any]]]) -> Dict[str, List[Dict[str, Any]]]:
    details: Dict[str, List[Dict[str, Any]]] = {"tests": [], "docs": [], "risks": [], "review_rules": []}

    for test_name in unique_keep_order(acc.get("recommended_tests", [])):
        item = indexes["tests"].get(normalize_token(test_name))
        if item:
            details["tests"].append({
                "id": item.get("id") or item.get("name") or test_name,
                "name": item.get("name") or item.get("change_area") or test_name,
                "recommended_test_types": item.get("recommended_test_types"),
                "test_paths": item.get("test_paths"),
                "validation_focus": item.get("validation_focus"),
                "test_selector_hint": item.get("test_selector_hint"),
            })

    for doc_name in unique_keep_order(acc.get("required_docs", [])):
        item = indexes["docs"].get(normalize_token(doc_name))
        if item:
            details["docs"].append({
                "id": item.get("id") or item.get("change_type") or doc_name,
                "change_type": item.get("change_type") or doc_name,
                "required_docs": item.get("required_docs"),
                "likely_doc_areas": item.get("likely_doc_areas"),
                "review_focus": item.get("review_focus"),
            })

    for risk_name in unique_keep_order(acc.get("risks", [])):
        item = indexes["risks"].get(normalize_token(risk_name))
        if item:
            details["risks"].append({
                "id": item.get("id") or item.get("risk_id") or item.get("name") or risk_name,
                "name": item.get("name") or risk_name,
                "category": item.get("category"),
                "severity_default": item.get("severity_default"),
                "description": item.get("description"),
            })

    for rule_name in unique_keep_order(acc.get("review_rules", [])):
        item = indexes["review_rules"].get(normalize_token(rule_name))
        if item:
            details["review_rules"].append({
                "id": item.get("id") or item.get("rule_id") or rule_name,
                "name": item.get("name"),
                "severity": item.get("severity"),
                "category": item.get("category"),
                "check": item.get("check"),
                "suggested_fix": item.get("suggested_fix"),
            })

    return details


def route_request(maps: Dict[str, Dict[str, Any]], text: str, changed_files: Sequence[str]) -> Dict[str, Any]:
    indexes = build_indexes(maps)
    text_lower = text.lower()
    acc: Dict[str, List[Any]] = defaultdict(list)
    route_matches: List[Dict[str, Any]] = []

    router = maps["router"]
    for route_group in ("module_routes", "pattern_routes"):
        for route in as_list(router.get(route_group)):
            if not isinstance(route, dict):
                continue
            score, reasons = score_route(route, text_lower, changed_files)
            if score <= 0:
                continue
            output = extract_route_output(route)
            add_output(acc, output)
            route_matches.append({
                "id": route.get("id") or route.get("name"),
                "type": route_group.rstrip("s"),
                "score": score,
                "reasons": reasons,
                "output": output,
            })

    infer_from_indexes(acc, indexes, text_lower, changed_files)
    expand_patterns(acc, indexes)

    for key in list(acc.keys()):
        acc[key] = unique_keep_order(acc[key])

    details = expand_tests_docs_risks_rules(acc, indexes)
    route_matches = sorted(route_matches, key=lambda x: x["score"], reverse=True)

    confidence = "low"
    if route_matches:
        top = route_matches[0]["score"]
        confidence = "high" if top >= 9 else "medium" if top >= 3 else "low"

    next_steps = build_next_steps(acc, details)

    return {
        "router_version": VERSION,
        "confidence": confidence,
        "input_summary": {
            "text_chars": len(text),
            "changed_files": list(changed_files),
        },
        "route_matches": route_matches[:MAX_ROUTE_DETAILS],
        "matched_modules": acc.get("matched_modules", []),
        "matched_patterns": acc.get("matched_patterns", []),
        "related_directories": acc.get("related_directories", []),
        "related_file_groups": acc.get("related_file_groups", []),
        "recommended_tests": acc.get("recommended_tests", []),
        "required_docs": acc.get("required_docs", []),
        "risks": acc.get("risks", []),
        "review_rules": acc.get("review_rules", []),
        "required_outputs": acc.get("required_outputs", []),
        "test_focus": acc.get("test_focus", []),
        "doc_targets": acc.get("doc_targets", []),
        "doc_focus": acc.get("doc_focus", []),
        "risk_notes": acc.get("risk_notes", []),
        "review_focus": acc.get("review_focus", []),
        "pre_pr_checks": acc.get("pre_pr_checks", []),
        "agent_workflow": acc.get("agent_workflow", []),
        "details": details,
        "next_steps": next_steps,
        "warnings": build_router_warnings(acc, route_matches),
    }


def build_next_steps(acc: Dict[str, List[Any]], details: Dict[str, List[Dict[str, Any]]]) -> List[str]:
    steps: List[str] = []
    if acc.get("matched_patterns"):
        steps.append("Confirm the matched development pattern and affected modules with a human reviewer before generating a patch.")
    if acc.get("related_directories"):
        steps.append("Inspect the related directories and locate the closest existing implementation or regression case.")
    if acc.get("required_outputs"):
        steps.append("Prepare the required outputs listed by the matched pattern, such as design notes, root cause analysis, tests, or PR summary.")
    if details.get("tests") or acc.get("recommended_tests"):
        steps.append("Create or update the recommended tests before final PR readiness check.")
    if details.get("docs") or acc.get("required_docs"):
        steps.append("Update user-facing documentation when behavior, syntax, configuration, or operational guidance changes.")
    if details.get("review_rules") or acc.get("review_rules"):
        steps.append("Run /doris-review and /doris-pr-check using the matched review rules.")
    if not steps:
        steps.append("No strong route matched. Use /doris-route with more context, changed files, or a git diff.")
    return steps


def build_router_warnings(acc: Dict[str, List[Any]], route_matches: Sequence[Dict[str, Any]]) -> List[str]:
    warnings: List[str] = []
    if not route_matches:
        warnings.append("No explicit router rule matched. Results may rely only on direct keyword inference.")
    if not acc.get("matched_patterns"):
        warnings.append("No development pattern matched. Consider adding more requirement context or updating router.yaml.")
    if not acc.get("recommended_tests"):
        warnings.append("No test mapping matched. Manually decide the minimum validation set.")
    return warnings


def render_markdown(result: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# Doris Request Routing Report")
    lines.append("")
    lines.append(f"- Router version: `{result['router_version']}`")
    lines.append(f"- Confidence: **{result['confidence']}**")
    lines.append(f"- Changed files: {len(result['input_summary']['changed_files'])}")
    lines.append("")

    def section(title: str, items: Sequence[Any]) -> None:
        lines.append(f"## {title}")
        lines.append("")
        if not items:
            lines.append("None")
        else:
            for item in items:
                lines.append(f"- `{item}`" if not isinstance(item, dict) else f"- `{item.get('id') or item.get('name')}`: {item.get('description') or item.get('check') or ''}")
        lines.append("")

    section("Matched modules", result.get("matched_modules", []))
    section("Matched patterns", result.get("matched_patterns", []))
    section("Related directories", result.get("related_directories", []))
    section("Recommended tests", result.get("recommended_tests", []))
    section("Required docs", result.get("required_docs", []))
    section("Risks", result.get("risks", []))
    section("Review rules", result.get("review_rules", []))
    section("Required outputs", result.get("required_outputs", []))

    lines.append("## Route matches")
    lines.append("")
    if not result.get("route_matches"):
        lines.append("None")
    else:
        for match in result["route_matches"]:
            reasons = ", ".join(match.get("reasons", []))
            lines.append(f"- `{match.get('id')}` score={match.get('score')} reasons={reasons}")
    lines.append("")

    lines.append("## Next steps")
    lines.append("")
    for step in result.get("next_steps", []):
        lines.append(f"- {step}")
    lines.append("")

    if result.get("warnings"):
        lines.append("## Router warnings")
        lines.append("")
        for warning in result["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")

    return "\n".join(lines)


def render_output(result: Dict[str, Any], output_format: str) -> str:
    if output_format == "json":
        return json.dumps(result, ensure_ascii=False, indent=2)
    if output_format == "yaml":
        return yaml.safe_dump(result, allow_unicode=True, sort_keys=False)
    return render_markdown(result)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Route a Doris request using the Knowledge Map.")
    parser.add_argument("--knowledge-map-dir", default="knowledge-map", help="Directory containing knowledge-map YAML files.")
    parser.add_argument("--query", default=None, help="Natural-language request, issue summary, or task description.")
    parser.add_argument("--input-file", default=None, help="Optional text file containing an issue, requirement, CI log, or prompt.")
    parser.add_argument("--diff-file", default=None, help="Optional git diff file. Changed files will be extracted from it.")
    parser.add_argument("--changed-files-file", default=None, help="Optional file containing git changed files, one per line or name-status format.")
    parser.add_argument("--changed-file", action="append", default=[], help="Changed file path. Can be supplied multiple times.")
    parser.add_argument("--format", choices=["markdown", "json", "yaml"], default="markdown", help="Output format.")
    parser.add_argument("--output", default=None, help="Optional output report path. Defaults to stdout.")
    parser.add_argument("--print-version", action="store_true", help="Print router version and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    knowledge_map_dir = Path(args.knowledge_map_dir).expanduser().resolve()
    input_file = Path(args.input_file).expanduser().resolve() if args.input_file else None
    diff_file = Path(args.diff_file).expanduser().resolve() if args.diff_file else None
    changed_files_file = Path(args.changed_files_file).expanduser().resolve() if args.changed_files_file else None

    maps = load_knowledge_maps(knowledge_map_dir)
    text = text_from_sources(args.query, input_file, diff_file)
    changed_files = []
    changed_files.extend(args.changed_file or [])
    changed_files.extend(read_changed_files(changed_files_file))
    if diff_file:
        changed_files.extend(extract_changed_files_from_text(diff_file.read_text(encoding="utf-8", errors="replace")))
    changed_files = unique_keep_order(changed_files)

    if not text and not changed_files:
        print("No input provided. Use --query, --input-file, --diff-file, or --changed-file.", file=sys.stderr)
        return 2

    result = route_request(maps, text, changed_files)
    output = render_output(result, args.format)

    if args.output:
        out_path = Path(args.output).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Route status: {result['confidence']}")
        print(f"Report written to: {out_path}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
