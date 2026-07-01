#!/usr/bin/env python3
"""
Select a lightweight, task-specific test plan from a generated repo index.

Inputs:
- .generated/repo-index/tests.jsonl from build_repo_index.py
- query text and/or changed files

Outputs:
- fast / medium / heavy test candidates with score, reason, and suggested command

This is a selector, not an executor. It should be used by pr_check.py or an Agent
before running expensive Doris regression suites.

Examples:
  python3 scripts/select_tests.py --index-dir .generated/repo-index \
    --query "修复 Nereids 下 count distinct 查询结果错误"

  git diff --name-only origin/branch-3.1...HEAD > /tmp/changed-files.txt
  python3 scripts/select_tests.py --index-dir .generated/repo-index \
    --changed-files-file /tmp/changed-files.txt --format markdown
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

VERSION = "2026-07-01-v1-test-slicing-selector"
DEFAULT_INDEX_DIR = ".generated/repo-index"

MODULE_HINTS: Dict[str, List[str]] = {
    "Nereids": ["nereids", "optimizer", "plan", "rewrite", "memo", "cascades", "aggregate", "distinct"],
    "SQLAnalysis": ["analysis", "analyzer", "parser", "sql", "syntax", "statement"],
    "Catalog": ["catalog", "metadata", "schema", "partition", "table"],
    "Load": ["load", "stream", "routine", "broker", "insert"],
    "StorageEngine": ["olap", "tablet", "rowset", "segment", "compaction", "storage"],
    "BEExecution": ["exec", "pipeline", "runtime", "join", "aggregate", "exchange"],
    "BEVectorizedFunctions": ["vec", "vectorized", "function", "agg", "aggregate", "distinct"],
    "Auth": ["auth", "privilege", "role", "user", "grant"],
    "Cloud": ["cloud", "meta", "recycler", "resource"],
    "Docs": ["docs", "document", "manual"],
}

PATH_MODULE_RULES: List[Tuple[str, str]] = [
    ("fe/fe-core/src/main/java/org/apache/doris/nereids/", "Nereids"),
    ("fe/fe-core/src/main/java/org/apache/doris/analysis/", "SQLAnalysis"),
    ("fe/fe-core/src/main/java/org/apache/doris/catalog/", "Catalog"),
    ("fe/fe-core/src/main/java/org/apache/doris/load/", "Load"),
    ("be/src/olap/", "StorageEngine"),
    ("be/src/vec/", "BEVectorizedFunctions"),
    ("be/src/pipeline/", "BEExecution"),
    ("be/src/exec/", "BEExecution"),
    ("be/src/runtime/", "BERuntime"),
    ("cloud/", "Cloud"),
    ("regression-test/", "RegressionTest"),
    ("docs/", "Docs"),
]


@dataclass
class TestCandidate:
    path: str
    test_type: str
    tier: str
    suggested_command: str
    score: float
    reasons: List[str] = field(default_factory=list)
    confidence: str = "medium"
    related_modules: List[str] = field(default_factory=list)


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Index file not found: {path}")
    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return records


def read_lines(path: Optional[str]) -> List[str]:
    if not path:
        return []
    p = Path(path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")
    return [line.strip() for line in p.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]


def tokenize(text: str) -> Set[str]:
    text = text.replace("-", "_").replace("/", "_")
    raw = re.split(r"[^A-Za-z0-9_\u4e00-\u9fff]+", text)
    tokens: Set[str] = set()
    for token in raw:
        if not token:
            continue
        token = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", token).lower()
        parts = token.split("_")
        for part in parts:
            if len(part) >= 2:
                tokens.add(part)
        if len(token) >= 2:
            tokens.add(token)
    # Chinese task keywords to English domain hints.
    cn_map = {
        "查询": "query",
        "结果": "result",
        "错误": "wrong",
        "计划": "plan",
        "聚合": "aggregate",
        "执行": "execution",
        "存储": "storage",
        "权限": "auth",
        "导入": "load",
    }
    for cn, en in cn_map.items():
        if cn in text:
            tokens.add(en)
    return tokens


def infer_modules(query: str, changed_files: List[str]) -> Set[str]:
    modules: Set[str] = set()
    query_tokens = tokenize(query)
    for module, hints in MODULE_HINTS.items():
        if query_tokens.intersection(hints):
            modules.add(module)
    for path in changed_files:
        for prefix, module in PATH_MODULE_RULES:
            if path.startswith(prefix):
                modules.add(module)
    if any("regression-test/" in p for p in changed_files):
        modules.add("RegressionTest")
    return modules


def path_tokens(paths: Iterable[str]) -> Set[str]:
    tokens: Set[str] = set()
    for path in paths:
        tokens |= tokenize(path)
    return tokens


def score_test(test: Dict[str, Any], query_tokens: Set[str], changed_files: List[str], inferred_modules: Set[str]) -> TestCandidate:
    score = 0.0
    reasons: List[str] = []
    test_path = str(test.get("path", ""))
    test_tokens = set(test.get("tokens") or []) | tokenize(test_path)
    related_modules = set(test.get("related_modules") or [])
    module = str(test.get("module") or "")
    if module:
        related_modules.add(module)

    token_overlap = query_tokens.intersection(test_tokens)
    if token_overlap:
        inc = min(20.0, 2.0 * len(token_overlap))
        score += inc
        reasons.append("keyword_overlap:" + ",".join(sorted(list(token_overlap))[:8]))

    module_overlap = inferred_modules.intersection(related_modules)
    if module_overlap:
        inc = 15.0 + 3.0 * len(module_overlap)
        score += inc
        reasons.append("module_overlap:" + ",".join(sorted(module_overlap)))

    changed_tokens = path_tokens(changed_files)
    changed_overlap = changed_tokens.intersection(test_tokens)
    if changed_overlap:
        inc = min(25.0, 2.5 * len(changed_overlap))
        score += inc
        reasons.append("changed_file_token_overlap:" + ",".join(sorted(list(changed_overlap))[:8]))

    for cf in changed_files:
        common_prefix = longest_common_path_prefix(cf, test_path)
        if common_prefix >= 2:
            inc = min(20.0, common_prefix * 3.0)
            score += inc
            reasons.append(f"path_affinity:{common_prefix}_segments")
            break

    # Wrong-result tasks usually need at least one regression candidate.
    lower_query = " ".join(query_tokens)
    if test.get("test_type") == "regression" and any(t in query_tokens for t in {"wrong", "result", "query", "plan", "aggregate", "distinct"}):
        score += 8.0
        reasons.append("wrong_result_prefers_regression")

    # FE/BE source changes should prefer unit tests before heavy regression.
    tier = str(test.get("tier") or "medium")
    if tier == "fast" and changed_files:
        score += 3.0
        reasons.append("fast_feedback")

    confidence = "high" if score >= 35 else "medium" if score >= 18 else "low"
    return TestCandidate(
        path=test_path,
        test_type=str(test.get("test_type") or "test"),
        tier=tier,
        suggested_command=str(test.get("suggested_command") or ""),
        score=round(score, 2),
        reasons=reasons,
        confidence=confidence,
        related_modules=sorted(related_modules),
    )


def longest_common_path_prefix(a: str, b: str) -> int:
    aa = [p for p in a.split("/") if p]
    bb = [p for p in b.split("/") if p]
    count = 0
    for x, y in zip(aa, bb):
        if x != y:
            break
        count += 1
    return count


def select_tests(tests: List[Dict[str, Any]], query: str, changed_files: List[str], max_per_tier: int) -> Dict[str, Any]:
    query_tokens = tokenize(query)
    inferred_modules = infer_modules(query, changed_files)
    candidates = [score_test(t, query_tokens, changed_files, inferred_modules) for t in tests]
    candidates = [c for c in candidates if c.score > 0]
    candidates.sort(key=lambda c: (-c.score, c.tier, c.path))

    tiers: Dict[str, List[TestCandidate]] = {"fast": [], "medium": [], "heavy": []}
    for c in candidates:
        tier = c.tier if c.tier in tiers else "medium"
        if len(tiers[tier]) < max_per_tier:
            tiers[tier].append(c)

    # Add fallback suggestions when index has no precise test matches.
    fallback: List[Dict[str, Any]] = []
    if not any(tiers.values()):
        fallback.append({
            "reason": "No indexed test matched the query or changed files.",
            "suggestion": "Use route_request.py and inspect module-specific test directories manually.",
        })
    if "Nereids" in inferred_modules and not any("regression-test/suites" in c.path for c in candidates[:20]):
        fallback.append({
            "reason": "Nereids or query correctness suspected but no Nereids regression suite matched exactly.",
            "suggestion": "Search regression-test/suites for existing Nereids/query correctness cases, then add a minimal failing SQL case.",
        })
    if {"BEExecution", "BEVectorizedFunctions", "StorageEngine"}.intersection(inferred_modules):
        fallback.append({
            "reason": "BE/storage/execution change or suspicion detected.",
            "suggestion": "Prefer a fast BE unit test first; consider ASan/TSan only for memory/concurrency risk or PR-level checks.",
        })

    return {
        "version": VERSION,
        "query": query,
        "changed_files": changed_files,
        "inferred_modules": sorted(inferred_modules),
        "selected_tests": {tier: [c.__dict__ for c in items] for tier, items in tiers.items()},
        "fallback_guidance": fallback,
    }


def render_markdown(plan: Dict[str, Any]) -> str:
    lines: List[str] = [
        "# Selected Test Plan",
        "",
        f"- Selector version: `{plan['version']}`",
        f"- Query: {plan.get('query') or '(none)'}",
        f"- Changed files: {len(plan.get('changed_files') or [])}",
        "- Inferred modules: " + (", ".join(plan.get("inferred_modules") or []) or "none"),
        "",
    ]
    selected = plan.get("selected_tests") or {}
    for tier in ["fast", "medium", "heavy"]:
        items = selected.get(tier) or []
        lines += [f"## {tier.title()} tests", ""]
        if not items:
            lines += ["No candidates selected.", ""]
            continue
        for item in items:
            lines.append(f"- `{item['path']}` score={item['score']} confidence={item['confidence']}")
            lines.append(f"  - Type: `{item['test_type']}`")
            if item.get("related_modules"):
                lines.append("  - Related modules: " + ", ".join(f"`{m}`" for m in item["related_modules"]))
            if item.get("reasons"):
                lines.append("  - Reasons: " + "; ".join(item["reasons"]))
            if item.get("suggested_command"):
                lines.append(f"  - Suggested command: `{item['suggested_command']}`")
        lines.append("")
    fallback = plan.get("fallback_guidance") or []
    if fallback:
        lines += ["## Fallback guidance", ""]
        for item in fallback:
            lines.append(f"- {item['reason']}")
            lines.append(f"  - {item['suggestion']}")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Select task-specific tests from a generated repo index.")
    parser.add_argument("--index-dir", default=DEFAULT_INDEX_DIR, help="Repo index directory from build_repo_index.py.")
    parser.add_argument("--query", default="", help="Natural language task, issue, or PR intent.")
    parser.add_argument("--changed-files", nargs="*", default=[], help="Changed files as command-line args.")
    parser.add_argument("--changed-files-file", default=None, help="File containing changed files, one per line.")
    parser.add_argument("--max-per-tier", type=int, default=8, help="Max selected tests per tier.")
    parser.add_argument("--format", choices=["markdown", "json", "yaml"], default="markdown")
    parser.add_argument("--output", default=None, help="Optional output path.")
    parser.add_argument("--print-version", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    index_dir = Path(args.index_dir).expanduser().resolve()
    try:
        tests = read_jsonl(index_dir / "tests.jsonl")
        file_changed = read_lines(args.changed_files_file)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    changed_files = list(dict.fromkeys(args.changed_files + file_changed))
    plan = select_tests(tests, args.query, changed_files, args.max_per_tier)

    if args.format == "json":
        output = json.dumps(plan, ensure_ascii=False, indent=2)
    elif args.format == "yaml":
        try:
            import yaml  # type: ignore
            output = yaml.safe_dump(plan, allow_unicode=True, sort_keys=False)
        except Exception:
            output = json.dumps(plan, ensure_ascii=False, indent=2)
    else:
        output = render_markdown(plan)

    if args.output:
        out = Path(args.output).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(output, encoding="utf-8")
        print(f"Selected test plan written to: {out}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
