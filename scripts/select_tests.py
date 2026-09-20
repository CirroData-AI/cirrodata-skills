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
import fnmatch
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

VERSION = "2026-09-20-v2.7-mysql-load-request-routing"
DEFAULT_INDEX_DIR = ".generated/repo-index"

MODULE_HINTS: Dict[str, List[str]] = {
    "Nereids": ["nereids", "optimizer", "plan", "rewrite", "memo", "cascades", "aggregate", "distinct"],
    "SQLAnalysis": ["analysis", "analyzer", "parser", "sql", "syntax", "statement"],
    "Catalog": ["catalog", "metadata", "schema", "partition", "table"],
    "Load": ["load", "stream", "routine", "broker", "insert", "infile", "local_infile"],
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


GENERIC_QUERY_TOKENS: Set[str] = {
    "flow", "patch", "ready", "validation", "validate", "verify", "test", "tests",
    "check", "run", "workflow", "agent", "plan", "change", "file", "files",
    "验证", "流程", "测试", "执行", "检查", "补丁", "修改",
}

KNOWN_REPO_PREFIXES = (
    "fe/", "be/", "regression-test/", "cloud/", "gensrc/", "docs/", "build-support/", ".github/",
)

TEST_FILE_SUFFIXES = (".groovy", "Test.java", "_test.cpp", "_test.cc", "test.cpp", "test.cc")


def is_probably_repo_path(path: str) -> bool:
    path = normalize_path(path)
    return bool(path) and path.startswith(KNOWN_REPO_PREFIXES) and not path.endswith("/")


def is_probably_test_path(path: str) -> bool:
    path = normalize_path(path)
    if not is_probably_repo_path(path):
        return False
    lower = path.lower()
    return (
        lower.startswith("regression-test/") and lower.endswith(".groovy")
    ) or "/src/test/" in lower or "/test/" in lower or lower.endswith(("_test.cpp", "_test.cc")) or path.endswith("Test.java")


def infer_test_type_from_path(path: str) -> str:
    path = normalize_path(path)
    lower = path.lower()
    if lower.startswith("regression-test/") and lower.endswith(".groovy"):
        return "regression"
    if lower.startswith("fe/") and path.endswith("Test.java"):
        return "fe_unit"
    if lower.startswith("be/") and lower.endswith((".cpp", ".cc")):
        return "be_unit"
    return "test"


def infer_tier_from_path(path: str, test_type: str) -> str:
    if test_type in {"fe_unit", "be_unit"}:
        return "fast"
    if test_type == "regression":
        return "medium"
    return "medium"


def suggested_command_for_path(path: str, test_type: str) -> str:
    path = normalize_path(path)
    stem = Path(path).stem
    if test_type == "fe_unit":
        return f"./run-fe-ut.sh --run {stem}"
    if test_type == "be_unit":
        return f"./run-be-ut.sh --run --filter={stem}.*"
    if test_type == "regression":
        suite_dir = str(Path(path).parent).replace("\\", "/")
        return f"./run-regression-test.sh --run -d {suite_dir} -s {stem}"
    return ""


def load_patch_manifest(path: Optional[str]) -> Tuple[List[str], List[str]]:
    if not path:
        return [], []
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return [], [f"patch_manifest_missing:{p}"]
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return [], [f"patch_manifest_load_failed:{p}:{exc}"]
    required = data.get("required_tests") or []
    allowed = data.get("allowed_test_files") or []
    if not isinstance(required, list):
        required = []
    if not isinstance(allowed, list):
        allowed = []

    # required_tests is the manifest's executable validation contract.  The
    # broader allowlist is only a fallback for older manifests which did not
    # emit an explicit required set.
    if required:
        candidates = [str(x) for x in required]
        scope = "required_tests"
    else:
        candidates = [str(x) for x in allowed]
        scope = "allowed_test_files_fallback"
    cleaned = []
    seen = set()
    for item in candidates:
        item = normalize_path(item)
        if is_probably_test_path(item) and item not in seen:
            seen.add(item)
            cleaned.append(item)
    return cleaned, [
        f"patch_manifest_loaded:{p}",
        f"manifest_selection_scope:{scope}",
        f"manifest_tests:{len(cleaned)}",
    ]


def synthetic_test_record(path: str) -> Dict[str, Any]:
    test_type = infer_test_type_from_path(path)
    return {
        "path": normalize_path(path),
        "test_type": test_type,
        "tier": infer_tier_from_path(path, test_type),
        "suggested_command": suggested_command_for_path(path, test_type),
        "tokens": list(tokenize(path)),
        "related_modules": [infer_module_from_path_for_test(path)],
        "module": infer_module_from_path_for_test(path),
    }


def infer_module_from_path_for_test(path: str) -> str:
    path = normalize_path(path)
    if "nereids" in path.lower():
        return "Nereids"
    if path.startswith("fe/"):
        return "FE"
    if path.startswith("be/"):
        return "BEExecution"
    if path.startswith("regression-test/"):
        return "RegressionTest"
    return "Testing"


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
    evidence: List[Dict[str, Any]] = field(default_factory=list)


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
        "加载": "load",
    }
    for cn, en in cn_map.items():
        if cn in text:
            tokens.add(en)
    tokens = {t for t in tokens if t not in GENERIC_QUERY_TOKENS}
    return tokens


def infer_modules(query: str, changed_files: List[str]) -> Set[str]:
    modules: Set[str] = set()
    query_tokens = tokenize(query)
    query_lower = re.sub(r"\s+", " ", query or "").strip().lower()
    mysql_local_load_signal = any(signal in query_lower for signal in (
        "load data local",
        "load data infile",
        "local load",
        "local infile",
        "local_infile",
        "mysql load",
        "mysql local",
    ))
    for module, hints in MODULE_HINTS.items():
        if query_tokens.intersection(hints):
            modules.add(module)
    if mysql_local_load_signal:
        modules.add("Load")
    for path in changed_files:
        for prefix, module in PATH_MODULE_RULES:
            if path.startswith(prefix):
                modules.add(module)
    if any("regression-test/" in p for p in changed_files):
        modules.add("RegressionTest")
    if mysql_local_load_signal and not query_tokens.intersection({
        "analysis", "analyzer", "parser", "syntax", "statement",
    }):
        modules.discard("SQLAnalysis")
    return modules


def path_tokens(paths: Iterable[str]) -> Set[str]:
    tokens: Set[str] = set()
    for path in paths:
        tokens |= tokenize(path)
    return tokens



def normalize_path(path: str) -> str:
    return str(path or "").strip().replace("\\", "/").lstrip("./")


def path_matches_pattern(path: str, pattern: str) -> bool:
    path = normalize_path(path)
    pattern = normalize_path(pattern)
    if not path or not pattern:
        return False
    if pattern.endswith("/**"):
        return path.startswith(pattern[:-3].rstrip("/") + "/")
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern or "?" in pattern or "[" in pattern:
        return fnmatch.fnmatch(path, pattern)
    return path == pattern or path.startswith(pattern.rstrip("/") + "/")


def record_values(record: Dict[str, Any], keys: Sequence[str]) -> List[str]:
    values: List[str] = []
    for key in keys:
        value = record.get(key)
        if value is None:
            continue
        if isinstance(value, list):
            values.extend(str(v) for v in value if v is not None)
        else:
            values.append(str(value))
    return [normalize_path(v) for v in values if str(v).strip()]


def record_number(record: Dict[str, Any], keys: Sequence[str], default: float = 0.0) -> float:
    for key in keys:
        value = record.get(key)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return default


def load_history_map(index_dir: Path, explicit_path: Optional[str], disabled: bool) -> Tuple[List[Dict[str, Any]], List[str]]:
    if disabled:
        return [], ["history_evidence_disabled"]
    path = Path(explicit_path).expanduser().resolve() if explicit_path else index_dir / "history-test-map.jsonl"
    if not path.exists():
        return [], [f"history_map_missing:{path}"]
    try:
        records = read_jsonl(path)
        return records, [f"history_map_loaded:{path}", f"history_records:{len(records)}"]
    except Exception as exc:
        return [], [f"history_map_load_failed:{path}:{exc}"]


def history_score_for_test(
    test_path: str,
    changed_files: List[str],
    history_records: List[Dict[str, Any]],
    max_evidence: int,
) -> Tuple[float, List[str], List[Dict[str, Any]]]:
    if not history_records or not changed_files or not test_path:
        return 0.0, [], []

    total = 0.0
    reasons: List[str] = []
    evidence: List[Dict[str, Any]] = []
    normalized_changed = [normalize_path(p) for p in changed_files]
    normalized_test = normalize_path(test_path)

    source_keys = (
        "source_pattern", "source_patterns", "source_path", "source_paths",
        "code_pattern", "code_patterns", "code_path", "code_paths",
        "changed_pattern", "changed_patterns", "changed_path", "changed_paths",
    )
    test_keys = (
        "test_pattern", "test_patterns", "test_path", "test_paths",
        "target_pattern", "target_patterns", "target_path", "target_paths",
    )

    for record in history_records:
        source_patterns = record_values(record, source_keys)
        test_patterns = record_values(record, test_keys)
        if not source_patterns or not test_patterns:
            continue

        matched_sources = [cf for cf in normalized_changed if any(path_matches_pattern(cf, pat) for pat in source_patterns)]
        if not matched_sources:
            continue
        matched_tests = [pat for pat in test_patterns if path_matches_pattern(normalized_test, pat)]
        if not matched_tests:
            continue

        support = record_number(record, ("support", "count", "cochange_count", "commit_count", "occurrences"), 1.0)
        confidence = record_number(record, ("confidence", "score", "weight"), 0.5)
        confidence = max(0.0, min(confidence, 1.0))
        inc = min(35.0, 8.0 + support * 2.0 + confidence * 15.0)
        total += inc
        reasons.append(f"history_cochange:support={support:g},confidence={confidence:.2f}")
        if len(evidence) < max_evidence:
            evidence.append({
                "type": "history_cochange",
                "score_increment": round(inc, 2),
                "support": support,
                "confidence": confidence,
                "matched_changed_files": matched_sources[:5],
                "matched_test_patterns": matched_tests[:5],
                "source_patterns": source_patterns[:5],
                "method": record.get("method") or record.get("source") or "git_cochange",
            })

    if total > 0:
        total = min(60.0, total)
    return total, reasons[:5], evidence

def score_test(test: Dict[str, Any], query_tokens: Set[str], changed_files: List[str], inferred_modules: Set[str], history_records: List[Dict[str, Any]], max_history_evidence: int, manifest_tests: Optional[Set[str]] = None) -> TestCandidate:
    score = 0.0
    reasons: List[str] = []
    test_path = str(test.get("path", ""))
    manifest_tests = manifest_tests or set()
    if normalize_path(test_path) in manifest_tests:
        score += 80.0
        reasons.append("patch_manifest_required_test")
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

    evidence: List[Dict[str, Any]] = []
    for cf in changed_files:
        common_prefix = longest_common_path_prefix(cf, test_path)
        if common_prefix >= 2:
            inc = min(20.0, common_prefix * 3.0)
            score += inc
            reasons.append(f"path_affinity:{common_prefix}_segments")
            break

    history_score, history_reasons, history_evidence = history_score_for_test(
        test_path, changed_files, history_records, max_history_evidence
    )
    if history_score > 0:
        score += history_score
        reasons.extend(history_reasons)
        evidence.extend(history_evidence)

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
        # Canonicalize commands for known Doris test types so existing indexes
        # generated by older versions cannot reintroduce invalid selectors.
        suggested_command=(
            suggested_command_for_path(test_path, str(test.get("test_type") or "test"))
            or str(test.get("suggested_command") or "")
        ),
        score=round(score, 2),
        reasons=reasons,
        confidence=confidence,
        related_modules=sorted(related_modules),
        evidence=evidence,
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


def select_tests(tests: List[Dict[str, Any]], query: str, changed_files: List[str], max_per_tier: int, history_records: Optional[List[Dict[str, Any]]] = None, history_status: Optional[List[str]] = None, max_history_evidence: int = 3, manifest_tests: Optional[List[str]] = None, manifest_status: Optional[List[str]] = None, include_low_confidence: bool = False) -> Dict[str, Any]:
    query_tokens = tokenize(query)
    inferred_modules = infer_modules(query, changed_files)
    history_records = history_records or []
    history_status = history_status or []
    manifest_tests = [normalize_path(x) for x in (manifest_tests or [])]
    manifest_status = manifest_status or []
    manifest_set = set(manifest_tests)

    by_path: Dict[str, Dict[str, Any]] = {normalize_path(str(t.get("path", ""))): t for t in tests if t.get("path")}
    augmented_tests = list(tests)
    for path in manifest_tests:
        if path not in by_path:
            augmented_tests.append(synthetic_test_record(path))

    candidates = [score_test(t, query_tokens, changed_files, inferred_modules, history_records, max_history_evidence, manifest_set) for t in augmented_tests]
    candidates = [c for c in candidates if c.score > 0]
    candidates.sort(key=lambda c: (-c.score, c.tier, c.path))

    # A manifest-bound run must execute its declared tests, not fill tier
    # quotas with merely similar/co-changing tests.  Scored non-manifest
    # candidates remain useful only when no manifest contract is available.
    if manifest_set:
        candidates = [c for c in candidates if normalize_path(c.path) in manifest_set]

    skipped_low_confidence: List[Dict[str, Any]] = []
    tiers: Dict[str, List[TestCandidate]] = {"fast": [], "medium": [], "heavy": []}
    for c in candidates:
        if c.confidence == "low" and normalize_path(c.path) not in manifest_set and not include_low_confidence:
            skipped_low_confidence.append(c.__dict__)
            continue
        tier = c.tier if c.tier in tiers else "medium"
        # A manifest is an execution contract, so its required tests must not be
        # silently truncated by the heuristic feedback-size limit.
        if manifest_set or len(tiers[tier]) < max_per_tier:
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
        "history_evidence": {
            "enabled": bool(history_records),
            "records_loaded": len(history_records),
            "status": history_status,
            "candidates_with_history": sum(
                1 for items in tiers.values() for c in items
                if any(e.get("type") == "history_cochange" for e in c.evidence)
            ),
        },
        "patch_manifest_evidence": {
            "enabled": bool(manifest_tests),
            "status": manifest_status,
            "tests_loaded": len(manifest_tests),
            "selection_mode": "manifest_constrained" if manifest_tests else "evidence_ranked",
        },
        "selected_tests": {tier: [c.__dict__ for c in items] for tier, items in tiers.items()},
        "skipped_low_confidence_tests": skipped_low_confidence[:50],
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
    history = plan.get("history_evidence") or {}
    if history:
        lines += [
            "## History co-change evidence",
            "",
            f"- Enabled: {history.get('enabled')}",
            f"- Records loaded: {history.get('records_loaded', 0)}",
            f"- Selected candidates with history evidence: {history.get('candidates_with_history', 0)}",
        ]
        for status in history.get("status") or []:
            lines.append(f"- Status: `{status}`")
        lines.append("")
    manifest = plan.get("patch_manifest_evidence") or {}
    if manifest:
        lines += [
            "## Patch manifest evidence",
            "",
            f"- Enabled: {manifest.get('enabled')}",
            f"- Tests loaded: {manifest.get('tests_loaded', 0)}",
        ]
        for status in manifest.get("status") or []:
            lines.append(f"- Status: `{status}`")
        lines.append("")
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
            for ev in item.get("evidence") or []:
                if ev.get("type") == "history_cochange":
                    lines.append(
                        "  - Evidence: history co-change "
                        f"support={ev.get('support')} confidence={ev.get('confidence')} "
                        f"changed={ev.get('matched_changed_files')} tests={ev.get('matched_test_patterns')}"
                    )
            if item.get("suggested_command"):
                lines.append(f"  - Suggested command: `{item['suggested_command']}`")
        lines.append("")
    skipped_low = plan.get("skipped_low_confidence_tests") or []
    if skipped_low:
        lines += ["## Skipped low-confidence tests", ""]
        for item in skipped_low[:20]:
            lines.append(f"- `{item.get('path')}` score={item.get('score')} reasons={'; '.join(item.get('reasons') or [])}")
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
    parser.add_argument("--history-map-file", default=None, help="Optional history-test-map.jsonl path. Defaults to <index-dir>/history-test-map.jsonl.")
    parser.add_argument("--disable-history-evidence", action="store_true", help="Disable git history co-change evidence.")
    parser.add_argument("--max-history-evidence", type=int, default=3, help="Max history evidence entries retained per selected test.")
    parser.add_argument("--patch-edit-manifest", default=None, help="Optional patch-edit-manifest.json. Its required_tests/allowed_test_files are prioritized over low-confidence keyword matches.")
    parser.add_argument("--include-low-confidence", action="store_true", help="Include low-confidence keyword-only matches. Default is to skip them unless they come from the patch manifest.")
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
    history_records, history_status = load_history_map(index_dir, args.history_map_file, args.disable_history_evidence)
    manifest_tests, manifest_status = load_patch_manifest(args.patch_edit_manifest)
    plan = select_tests(
        tests,
        args.query,
        changed_files,
        args.max_per_tier,
        history_records=history_records,
        history_status=history_status,
        max_history_evidence=args.max_history_evidence,
        manifest_tests=manifest_tests,
        manifest_status=manifest_status,
        include_low_confidence=args.include_low_confidence,
    )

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
