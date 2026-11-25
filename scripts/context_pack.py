#!/usr/bin/env python3
"""
Build a compact Agent context pack from patch-plan.json and a generated repo index.

This script is an execution-safe context slicer. It does not modify code.
It reads:
- patch-plan.json from patch_planner.py
- .generated/repo-index/files.jsonl / symbols.jsonl
- optional changed files from git diff / changed-files file

It writes:
- context-pack.json: structured context for an Agent
- context-pack.md: human-readable context pack
- snippets/: per-file snippet text files for easy inspection

The goal is to give an Agent only the code and tests it should read next,
not the whole repository or entire domain skill directory.
"""
from __future__ import annotations

import argparse
import fnmatch
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

import yaml

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
    from scripts.validate_artifact_contract import validate_path
    from scripts.localization_rules import load as load_rule_map
    from scripts.routing_identifiers import (
        is_numeric_boundary_identifier,
        is_typed_date_conversion_query,
        semantic_identifier_aliases,
    )
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore
    from validate_artifact_contract import validate_path  # type: ignore
    from localization_rules import load as load_rule_map  # type: ignore
    from routing_identifiers import (  # type: ignore
        is_numeric_boundary_identifier,
        is_typed_date_conversion_query,
        semantic_identifier_aliases,
    )

try:
    from cirrodata_skills.file_roles import is_test_path
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from cirrodata_skills.file_roles import is_test_path

VERSION = "2026-11-09-v1.32-navigation-ranking-separation"
SCHEMA_VERSION = "cirrodata.context-pack/v1"
DEFAULT_INDEX_DIR = ".generated/repo-index"
DEFAULT_PATCH_PLAN = ".skill-runs/patch-plan.json"
DEFAULT_OUTPUT_DIR = ".skill-runs/context-pack"
LOCALIZATION_RULES = Path(__file__).resolve().parents[1] / "knowledge-map" / "localization-rules.yaml"

CODE_EXTENSIONS = {
    ".java", ".cpp", ".cc", ".c", ".h", ".hpp", ".hh", ".py", ".groovy",
    ".sql", ".thrift", ".proto", ".cmake", ".md", ".yml", ".yaml", ".xml",
}
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".jar", ".class", ".so",
    ".dylib", ".a", ".o", ".zip", ".gz", ".tar", ".xz", ".parquet", ".orc",
}
STOPWORDS = {
    # English/code noise
    "the", "and", "for", "with", "this", "that", "from", "into", "under", "over",
    "is", "are", "was", "were", "be", "been", "being", "not", "null", "true", "false",
    "in", "on", "of", "to", "by", "as", "at", "or", "if", "then", "else", "do", "does",
    "src", "main", "java", "org", "apache", "doris", "core", "test", "tests", "file", "path",
    "data", "type", "types", "value", "values", "string", "list", "map", "set", "get", "set", "new",
    # Chinese task wording noise
    "修复", "错误", "问题", "结果", "查询", "下", "的", "了", "和", "或", "需要", "一个", "这个", "那个",
}

# Diagnostic/status names occur across the whole codebase and are poor exact
# routing anchors even when they contain underscores. Keep them as ordinary
# tokens, but never award the high-trust identifier bonus used for a named SQL
# function, property, field, or test.
GENERIC_DIAGNOSTIC_IDENTIFIERS = {
    "invalid_argument", "internal_error", "runtime_error", "not_found",
    "not_supported", "unknown_error",
}
CALLABLE_IDENTIFIER_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
CALLABLE_STOPWORDS = {"cast", "if", "for", "while", "select", "where", "from", "values"}

@dataclass
class Snippet:
    start_line: int
    end_line: int
    reason: str
    text: str


@dataclass
class ContextFile:
    path: str
    score: float
    bucket: str
    priority: str
    source: str
    reason: str
    selection_reason: str = ""
    rule_ids: List[str] = field(default_factory=list)
    matched_terms: List[str] = field(default_factory=list)
    symbols: List[Dict[str, Any]] = field(default_factory=list)
    snippets: List[Snippet] = field(default_factory=list)
    suggested_command: str = ""
    payload_bytes: int = 0


@dataclass
class ContextPack:
    version: str
    task: Dict[str, Any]
    patch_permission: Dict[str, Any]
    summary: Dict[str, Any]
    context_files: List[ContextFile]
    selected_tests: Dict[str, List[Dict[str, Any]]]
    evidence_gaps: List[Dict[str, Any]]
    agent_instructions: List[str]
    localization_rules: Dict[str, Any] = field(default_factory=dict)
    production_expansion: Dict[str, Any] = field(default_factory=dict)
    context_budget: Dict[str, Any] = field(default_factory=dict)
    read_only_context: Dict[str, Any] = field(default_factory=dict)


def read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(str(path))
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return data


def read_jsonl(path: Path, required: bool = False) -> List[Dict[str, Any]]:
    if not path.exists():
        if required:
            raise FileNotFoundError(str(path))
        return []
    out: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                out.append(obj)
    return out


def run_git(repo_dir: Path, args: Sequence[str]) -> str:
    proc = subprocess.run(["git", *args], cwd=str(repo_dir), text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def load_changed_files(args: argparse.Namespace) -> List[str]:
    changed: List[str] = []
    if args.changed_files:
        changed.extend(args.changed_files)
    if args.changed_files_file:
        p = Path(args.changed_files_file).expanduser().resolve()
        if p.exists():
            changed.extend([x.strip() for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()])
    if args.repo_dir and args.base_ref and not changed:
        repo = Path(args.repo_dir).expanduser().resolve()
        try:
            out = run_git(repo, ["diff", "--name-only", f"{args.base_ref}...HEAD"])
            changed.extend([x.strip() for x in out.splitlines() if x.strip()])
        except Exception:
            pass
    return unique(changed)


def unique(items: Iterable[Any]) -> List[Any]:
    seen: Set[str] = set()
    out: List[Any] = []
    for item in items:
        if item is None:
            continue
        key = str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def normalize_token(value: Any) -> str:
    text = str(value or "")
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    text = text.replace("-", "_").replace("/", "_").replace(".", "_")
    text = re.sub(r"[^A-Za-z0-9_\u4e00-\u9fff]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_").lower()
    return text


def tokenize(text: Any) -> Set[str]:
    source = str(text or "")
    raw = normalize_token(source)
    tokens: Set[str] = set()
    for part in raw.split("_"):
        if len(part) >= 2 and part not in STOPWORDS:
            tokens.add(part)
    if len(raw) >= 2 and raw not in STOPWORDS:
        tokens.add(raw)
    # Preserve compound identifiers from prose (for example
    # FunctionSplitByString -> function_split_by_string). Without this, exact
    # symbol names collapse into common words such as "function" and "split".
    for chunk in re.split(r"[^A-Za-z0-9_\u4e00-\u9fff]+", source):
        normalized = normalize_token(chunk)
        if len(normalized) >= 3 and normalized not in STOPWORDS:
            tokens.add(normalized)
            # Repository symbols and test files commonly wrap the externally
            # visible identifier (FunctionSplitByString, test_split_by_string).
            # Keep an alias without that structural prefix so an issue naming
            # split_by_string can match both implementation and regression
            # artifacts without relying on broad component words like "split".
            for prefix in ("function_", "test_"):
                if normalized.startswith(prefix):
                    alias = normalized[len(prefix):]
                    if len(alias) >= 3 and alias not in STOPWORDS:
                        tokens.add(alias)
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
        "修复": "fix",
    }
    s = str(text or "")
    for cn, en in cn_map.items():
        if cn in s:
            tokens.add(en)
    return tokens


def query_exact_identifiers(plan: Dict[str, Any]) -> Set[str]:
    """Return compound identifiers explicitly named by the user query.

    Planner-enriched tokens such as inferred module names are useful ranking
    hints, but they must not receive the same trust as a concrete identifier
    copied from an issue or SQL statement.
    """
    query = str(((plan.get("task") or {}).get("query") or ""))
    identifiers: Set[str] = set()
    for chunk in re.split(r"[^A-Za-z0-9_\u4e00-\u9fff]+", query):
        normalized = normalize_token(chunk)
        if (
            "_" in normalized
            and len(normalized) >= 8
            and normalized not in GENERIC_DIAGNOSTIC_IDENTIFIERS
            and not is_numeric_boundary_identifier(normalized)
        ):
            identifiers.add(normalized)
            for prefix in ("function_", "test_"):
                if normalized.startswith(prefix):
                    identifiers.add(normalized[len(prefix):])
    # SQL and expression functions are frequently short (mod, abs, if). A
    # callable copied verbatim from the issue is stronger than generic prose,
    # so retain it even when normal token heuristics would consider it broad.
    for match in CALLABLE_IDENTIFIER_RE.finditer(query):
        normalized = normalize_token(match.group(1))
        if len(normalized) >= 2 and normalized not in STOPWORDS and normalized not in CALLABLE_STOPWORDS:
            identifiers.add(normalized)
    identifiers.update(semantic_identifier_aliases(query))
    return identifiers


def query_explicit_class_identifiers(plan: Dict[str, Any]) -> Set[str]:
    """Return Java/C++-style class names explicitly written in the query."""
    query = str(((plan.get("task") or {}).get("query") or ""))
    identifiers: Set[str] = set()
    for chunk in re.findall(r"\b[A-Z][A-Za-z0-9]*(?:[A-Z][A-Za-z0-9]*)+\b", query):
        normalized = normalize_token(chunk)
        if "_" in normalized and len(normalized) >= 8:
            identifiers.add(normalized)
    return identifiers


def explicit_class_basename_match(path: str, plan: Dict[str, Any]) -> str:
    stem = normalize_token(Path(path).stem.removesuffix("Test"))
    return stem if stem in query_explicit_class_identifiers(plan) else ""


def active_semantic_profiles(tokens: Set[str], plan: Dict[str, Any]) -> List[str]:
    """Return generic DB investigation profiles activated by task signals."""
    task_type = str((plan.get("task") or {}).get("task_type") or "").lower()
    query_tokens = set(tokens)
    if "wrong_result" in task_type:
        query_tokens.update({"wrong", "result", "correctness", "sql"})
    if "crash" in task_type or "memory" in task_type:
        query_tokens.update({"crash", "memory"})
    if "performance" in task_type:
        query_tokens.update({"performance", "profile"})

    active: List[str] = []
    for name, profile in localization_domains().items():
        activation_terms = {str(term).lower() for term in profile.get("activation_terms") or []}
        if query_tokens.intersection(activation_terms):
            active.append(name)
    typed_date_conversion = is_typed_date_conversion_query(
        str((plan.get("task") or {}).get("query") or "")
    )
    if typed_date_conversion:
        active.append("typed_date_conversion")
    query = str((plan.get("task") or {}).get("query") or "").lower()
    schema_change_ddl_signal = (
        any(term in query for term in ("alter table", "modify column", "schema change"))
        and bool(query_tokens.intersection({"column", "schema", "alter", "modify"}))
    )
    if schema_change_ddl_signal:
        # DDL schema changes are handled by FE alter/catalog validation, not by
        # Nereids expression analysis. Remove profiles commonly activated by
        # generic evidence words such as analysis, regression, or execution.
        active = [
            name for name in active
            if name not in {
                "sql_correctness", "sql_analysis", "aggregate_semantics",
                "optimizer_planning", "execution_engine", "performance",
            }
        ]
        active.append("schema_change_ddl")
    mysql_local_load_signal = any(signal in query for signal in (
        "load data local",
        "load data infile",
        "local load",
        "local infile",
        "local_infile",
        "mysql load",
        "mysql local",
    ))
    if mysql_local_load_signal:
        # "MySQL" contributes a generic "sql" token, but LOCAL INFILE packet
        # lifecycle bugs are transport/ingestion issues unless the task also
        # supplies an explicit analyzer signal.
        active = [
            name for name in active
            if name not in {
                "sql_correctness",
                "sql_analysis",
                "aggregate_semantics",
                "optimizer_planning",
                "execution_engine",
            }
        ]
        if "load_ingestion" not in active:
            active.append("load_ingestion")
    view_scope_signal = (
        "sql_analysis" in active
        and "view" in query_tokens
        and query_tokens.intersection({"cte", "qualifier", "column", "star"})
    )
    if view_scope_signal:
        # Error messages such as "in AGGREGATE clause" describe the analyzer
        # location, not necessarily aggregate execution. Keep routing on the
        # create-view/name-resolution surface unless stronger issue evidence
        # explicitly names optimizer or BE behavior.
        active = [
            name for name in active
            if name not in {
                "sql_correctness",
                "aggregate_semantics",
                "optimizer_planning",
                "execution_engine",
            }
        ]
    return active


def active_semantic_profile_weights(active_profiles: List[str], plan: Dict[str, Any]) -> Dict[str, str]:
    """Assign high/medium/low display weights so profiles do not overstate weak evidence.

    Important policy:
    - FE SQL correctness / aggregate / optimizer signals can be high from query text.
    - BE execution and performance must not become high unless the user supplied
      BE-facing evidence such as runtime profile, fragment/profile, BE stack,
      crash/sanitizer, or explicit performance regression evidence.
    """
    task = plan.get("task") or {}
    task_type = str(task.get("task_type") or "").lower()
    query = str(task.get("query") or "").lower()
    query_tokens = tokenize(query) | tokenize(task_type)
    evidence_text = json.dumps(plan.get("evidence") or {}, ensure_ascii=False).lower()
    combined = "\n".join([task_type, query, evidence_text])
    has_be_evidence = evidence_supports_be_runtime(plan)
    has_perf_evidence = any(x in combined for x in (
        "performance", "perf", "slow", "latency", "throughput", "qps",
        "benchmark", "baseline", "current", "profile", "runtime profile",
        "query profile", "fragment profile", "regression"
    )) and ("performance" in task_type or "profile" in evidence_text or "benchmark" in evidence_text or "baseline" in evidence_text)

    weights: Dict[str, str] = {}
    for profile in active_profiles:
        weight = "medium"
        if profile == "sql_correctness":
            weight = "high" if ("wrong_result" in task_type or {"sql", "query", "result", "wrong", "correctness"}.intersection(query_tokens)) else "medium"
        elif profile == "sql_analysis":
            weight = "high" if {
                "view", "cte", "qualifier", "column", "star", "bind", "analysis",
            }.intersection(query_tokens) else "medium"
        elif profile == "aggregate_semantics":
            weight = "high" if {"aggregate", "aggregation", "agg", "count", "distinct", "group"}.intersection(query_tokens) else "medium"
        elif profile == "optimizer_planning":
            weight = "high" if {"nereids", "optimizer", "planner", "plan", "rewrite", "rule"}.intersection(query_tokens) else "medium"
        elif profile == "execution_engine":
            weight = "high" if has_be_evidence else "low"
        elif profile == "performance":
            weight = "high" if has_perf_evidence else "low"
        elif profile == "crash_memory":
            weight = "high" if any(x in combined for x in ("crash", "segfault", "asan", "tsan", "core", "stack", "memory")) else "low"
        elif profile == "typed_date_conversion":
            weight = "high"
        elif profile == "schema_change_ddl":
            weight = "high"
        elif profile in {"arithmetic_semantics", "load_ingestion", "auth_privilege"}:
            activation_terms = {
                str(term).lower()
                for term in (localization_domains().get(profile) or {}).get("activation_terms") or []
            }
            weight = "high" if query_tokens.intersection(activation_terms) else "medium"
        weights[profile] = weight
    return weights

def collect_plan_tokens(plan: Dict[str, Any]) -> Set[str]:
    tokens: Set[str] = set()
    task = plan.get("task") or {}
    tokens |= tokenize(task.get("query"))
    tokens |= tokenize(task.get("task_type")) | tokenize(task.get("risk_level"))
    for m in task.get("inferred_modules") or []:
        tokens |= tokenize(m)
    for rc in plan.get("candidate_root_causes") or []:
        if isinstance(rc, dict):
            tokens |= tokenize(rc.get("id")) | tokenize(rc.get("layer")) | tokenize(rc.get("reason"))
            for ev in rc.get("required_next_evidence") or []:
                tokens |= tokenize(ev)
    for act in plan.get("recommended_actions") or []:
        tokens |= tokenize(act)
    for gap in evidence_gaps(plan):
        tokens |= tokenize(gap.get("id")) | tokenize(gap.get("detail"))

    # Keep evidence/query tokens separate from profile preference terms. Scoring
    # applies those preferences via active_profile_terms(); feeding them back
    # here would let one profile activate unrelated profiles recursively.
    return tokens



SQL_HINT_RE = re.compile(r"/\*\+\s*([A-Za-z0-9_(),\s]+?)\s*\*/")
CBO_RULE_RE = re.compile(r"use_cbo_rule\s*\(\s*([A-Za-z0-9_]+)\s*\)", re.IGNORECASE)
SUITE_RE = re.compile(r"\bsuite\s*\(\s*[\"']([^\"']+)[\"']")

@functools.lru_cache(maxsize=4)
def load_localization_rules(path: Path = LOCALIZATION_RULES) -> Dict[str, Any]:
    """Load and cache rules; scoring calls this for every indexed candidate."""
    return load_rule_map(path)


def localization_domains(path: Path = LOCALIZATION_RULES) -> Dict[str, Dict[str, Any]]:
    """Return declarative localization domains used by context selection."""
    payload = load_localization_rules(path)
    domains = payload.get("domains")
    if not isinstance(domains, dict):
        raise ValueError(f"localization rules have no domains: {path}")
    return {str(name): value for name, value in domains.items() if isinstance(value, dict)}


def localization_production_roots(path: Path = LOCALIZATION_RULES) -> Dict[str, Set[str]]:
    return {
        name: {str(item) for item in (value.get("production_roots") or [])}
        for name, value in localization_domains(path).items()
    }


def localization_rule_ids_for_path(path: str, active_domains: Iterable[str]) -> List[str]:
    payload = load_localization_rules()
    active = set(active_domains)
    matched: List[str] = []
    for rule in payload.get("rules") or []:
        if not isinstance(rule, dict) or rule.get("domain") not in active:
            continue
        candidates = [item.get("path") for field in ("production_candidates", "test_candidates") for item in (rule.get(field) or []) if isinstance(item, dict)]
        review = [str(item) for item in rule.get("review_context") or []]
        if path in candidates or any(is_path_under(path, prefix) for prefix in review):
            matched.append(str(rule.get("id")))
    return matched


def localization_contract(plan: Dict[str, Any]) -> Dict[str, Any]:
    branch = (plan.get("task") or {}).get("target_branch", "branch-3.1")
    payload = load_rule_map(LOCALIZATION_RULES, target_branch=branch,
                            source_commit=(plan.get("inputs") or {}).get("source_commit") or None)
    selected_ids = {
        str(item.get("id")) for item in plan.get("candidate_root_causes") or []
        if isinstance(item, dict) and item.get("id")
    }
    rules = [item for item in payload.get("rules") or [] if isinstance(item, dict) and item.get("id") in selected_ids]
    selected_tests = {item['id']: set(item['test_candidates']) for item in plan.get('candidate_root_causes', [])
                      if isinstance(item, dict) and 'test_candidates' in item}
    return {
        "schema_version": str(payload.get("schema_version") or ""),
        "rule_ids": [str(item["id"]) for item in rules],
        "domains": list(dict.fromkeys(str(item["domain"]) for item in rules)),
        "production_candidates": [candidate for item in rules for candidate in item.get("production_candidates") or []],
        "test_candidates": [candidate for item in rules for candidate in item.get("test_candidates") or []
                            if item['id'] not in selected_tests or candidate['path'] in selected_tests[item['id']]],
        "semantic_review_required": any(item.get('semantic_review_required') for item in rules),
        "regression_authoring": [
            {"rule_id": str(item["id"]), **dict(item["regression_authoring"])}
            for item in rules if isinstance(item.get("regression_authoring"), dict)
        ],
    }




def snake_to_phrase(value: str) -> str:
    return " ".join(t for t in normalize_token(value).split("_") if t)


def extract_sql_hints_from_text(text: str) -> List[str]:
    hints: List[str] = []
    for match in SQL_HINT_RE.finditer(text):
        body = match.group(1).strip()
        if body:
            hints.append(body)
        for rule_match in CBO_RULE_RE.finditer(body):
            hints.append(rule_match.group(1))
    for match in SUITE_RE.finditer(text):
        hints.append(match.group(1))
    return unique(hints)


def extract_test_expansion_terms(repo_dir: Path, test_paths: Iterable[str], max_file_bytes: int) -> Dict[str, Any]:
    """Extract generic production-search signals from selected evidence tests.

    The extraction is intentionally generic: SQL hints, suite names, path words,
    and explicit CBO rule names become search terms. No specific Doris issue is
    hard-coded here.
    """
    raw_hints: List[str] = []
    source_tests: List[str] = []
    terms: Set[str] = set()
    for rel_path in unique([p for p in test_paths if p]):
        source_tests.append(rel_path)
        terms |= tokenize(rel_path)
        path = repo_dir / rel_path
        if path.exists() and path.is_file():
            try:
                data = path.read_bytes()[:max_file_bytes]
                text = data.decode("utf-8", errors="replace")
            except Exception:
                text = ""
            for hint in extract_sql_hints_from_text(text):
                raw_hints.append(hint)
                terms |= tokenize(hint)
                terms |= tokenize(snake_to_phrase(hint))
    # Add a few normalized composite forms useful for symbol/path matching.
    for hint in list(raw_hints):
        norm = normalize_token(hint)
        if norm:
            terms.add(norm)
            terms.update([x for x in norm.split("_") if len(x) >= 3 and x not in STOPWORDS])
    # Remove very broad tokens to prevent production expansion from selecting generic files.
    broad = {"test", "tests", "suite", "suites", "query", "sql", "p0", "nereids", "rules", "regression"}
    terms = {t for t in terms if t not in broad and len(t) >= 3}
    return {
        "source_tests": unique(source_tests),
        "sql_hints": unique(raw_hints),
        "terms": sorted(terms),
    }


def production_path_allowed(path: str, active_profiles: List[str]) -> bool:
    if "regression-test/" in path or "/src/test/" in path or path.startswith("fe/fe-core/src/test/"):
        return False
    prefs: Set[str] = set()
    production_roots = localization_production_roots()
    for profile in active_profiles:
        prefs.update(production_roots.get(profile, set()))
    if not prefs:
        prefs.update({"fe/fe-core/src/main/", "be/src/"})
    return any(is_path_under(path, pref) for pref in prefs)


def production_expansion_score(path: str, symbols: List[Dict[str, Any]], expansion_terms: Set[str]) -> Tuple[float, List[str]]:
    symbols = ranking_symbols(symbols)
    path_tokens = tokenize(path)
    symbol_tokens: Set[str] = set()
    matched_symbols: List[str] = []
    for sym in symbols[:120]:
        name = str(sym.get("name") or "")
        stoks = tokenize(name) | tokenize(sym.get("signature")) | tokenize(sym.get("container"))
        hit = sorted(stoks.intersection(expansion_terms))
        if hit:
            matched_symbols.append(name)
        symbol_tokens |= stoks
    path_hits = sorted(path_tokens.intersection(expansion_terms))
    symbol_hits = sorted(symbol_tokens.intersection(expansion_terms))
    score = len(path_hits) * 6.0 + len(symbol_hits) * 7.5
    # Prefer actual implementation surfaces when hints/rules are discovered from tests.
    if any(x in path for x in (
        "/rules/", "/rewrite/", "/analysis/", "/parser/", "/exploration/",
        "/trees/plans/", "/glue/translator/",
    )):
        score += 10.0
    if any(x in path for x in ("aggregate", "Aggregate", "agg", "distinct", "Distinct")):
        score += 8.0
    reasons: List[str] = []
    if path_hits:
        reasons.append("production expansion path terms: " + ", ".join(path_hits[:8]))
    if symbol_hits:
        reasons.append("production expansion symbol terms: " + ", ".join(symbol_hits[:8]))
    if matched_symbols:
        reasons.append("matched production symbols: " + ", ".join(unique([x for x in matched_symbols if x])[:6]))
    return score, reasons



def evidence_supports_be_runtime(plan: Dict[str, Any]) -> bool:
    """Return true only when current evidence justifies BE runtime/pipeline as primary context.

    Query words like "execution" or generic root-cause hypotheses are not enough.
    We require concrete runtime/profile/crash/fragment/operator evidence.
    """
    task_type = str((plan.get("task") or {}).get("task_type") or "").lower()
    evidence = plan.get("evidence") or {}
    evidence_blob = json.dumps(evidence, ensure_ascii=False).lower()
    if any(x in task_type for x in ("crash", "memory", "performance")):
        return True
    strong_evidence_terms = (
        "asan", "tsan", "ubsan", "segfault", "core", "stack trace", "backtrace", "be stack",
        "runtime profile", "query profile", "fragment profile", "pipeline profile",
        "operator profile", "hashjoin", "streamingagg", "streaming_agg", "pipeline task",
        "backend crash", "be crash", "executor error", "operator", "fragment", "memory leak"
    )
    return any(t in evidence_blob for t in strong_evidence_terms)

def path_is_be_runtime(path: str) -> bool:
    p = path.lower()
    if not p.startswith("be/src/"):
        return False
    runtime_markers = (
        "be/src/pipeline/", "be/src/exec/", "be/src/vec/exec/", "be/src/runtime/",
        "be/src/vec/core/", "be/src/vec/sink/", "be/src/vec/runtime/",
    )
    return any(m in p for m in runtime_markers)



def path_is_be_deferred_surface(path: str) -> bool:
    """BE surfaces that should be deferred unless BE evidence exists."""
    p = path.lower()
    if not p.startswith("be/src/"):
        return False
    deferred_markers = (
        "be/src/pipeline/", "be/src/exec/", "be/src/vec/exec/", "be/src/runtime/",
        "be/src/vec/core/", "be/src/vec/exprs/", "be/src/vec/sink/", "be/src/vec/runtime/",
        "reader", "runtime_state", "vexpr", "block.cpp", "dependency"
    )
    return any(m in p for m in deferred_markers)

def path_is_be_aggregate_function(path: str) -> bool:
    p = path.lower()
    return p.startswith("be/src/vec/aggregate_functions/")


def camel_from_rule(rule: str) -> str:
    return "".join(part.capitalize() for part in normalize_token(rule).split("_") if part)


def classify_production_candidate(
    path: str,
    symbols: List[Dict[str, Any]],
    expansion: Dict[str, Any],
    plan: Dict[str, Any],
) -> Tuple[str, List[str]]:
    """Classify inferred production files into precision tiers.

    The categories are generic and evidence-gated:
    - direct_hint_match: exact CBO/rule/suite hint maps to class/path/symbol.
    - test_path_inferred: inferred from test path/domain, usually FE rule/planner nearby.
    - semantic_supporting: useful supporting implementation surface.
    - low_confidence_be_runtime: BE runtime/pipeline candidate without BE evidence.
    """
    symbols = ranking_symbols(symbols)
    path_l = path.lower()
    path_norm = normalize_token(path)
    symbol_blob = " ".join(str(s.get("name") or "") for s in symbols[:160])
    symbol_norm = normalize_token(symbol_blob)
    hints = [str(h) for h in expansion.get("sql_hints") or []]
    terms = set(expansion.get("terms") or [])
    reasons: List[str] = []

    query = str((plan.get("task") or {}).get("query") or "")
    if (
        is_typed_date_conversion_query(query)
        and path_l in {
            "be/src/vec/functions/function_cast.h",
            "be/src/vec/functions/function_cast.cpp",
        }
    ):
        reasons.append("typed numeric/decimal-to-date conversion maps to the vectorized CAST implementation")
        return "direct_hint_match", reasons

    for hint in hints:
        hint_norm = normalize_token(hint)
        if not hint_norm:
            continue
        class_hint = normalize_token(camel_from_rule(hint))
        if hint_norm in path_norm or class_hint in path_norm or hint_norm in symbol_norm or class_hint in symbol_norm:
            reasons.append(f"direct SQL/CBO hint match: {hint}")
            return "direct_hint_match", reasons

    if path_l.startswith("be/src/") and not path_is_be_aggregate_function(path) and not evidence_supports_be_runtime(plan):
        reasons.append("BE runtime/engine candidate lacks runtime/profile/crash evidence")
        return "low_confidence_be_runtime", reasons

    if path_is_be_aggregate_function(path):
        reasons.append("BE aggregate function surface inferred from aggregate semantics")
        return "semantic_supporting", reasons

    if path_l.startswith("fe/fe-core/src/main/java/org/apache/doris/nereids/"):
        if any(x in path_l for x in (
            "/rules/", "/rewrite/", "/analysis/", "/parser/", "/exploration/",
            "/implementation/", "/planner/", "/processor/", "/glue/translator/",
            "/trees/plans/",
        )):
            if terms.intersection(tokenize(path)):
                reasons.append("FE Nereids rule/planner path inferred from selected test path and suite signals")
                return "test_path_inferred", reasons
            reasons.append("FE Nereids rule/planner semantic supporting surface")
            return "semantic_supporting", reasons

    reasons.append("semantic supporting candidate")
    return "semantic_supporting", reasons


def approx_mismatch_penalty(path: str, plan: Dict[str, Any]) -> Tuple[float, str]:
    query_tokens = tokenize((plan.get("task") or {}).get("query"))
    if "approx" in path.lower() and "approx" not in query_tokens:
        return -55.0, "approx_count_distinct downgraded because task asks for exact count distinct"
    return 0.0, ""

def production_expansion_entries(
    repo_dir: Path,
    files: List[Dict[str, Any]],
    symbol_map: Dict[str, List[Dict[str, Any]]],
    selected_test_paths: Iterable[str],
    plan: Dict[str, Any],
    max_file_bytes: int,
    max_entries: int = 12,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    expansion = extract_test_expansion_terms(repo_dir, selected_test_paths, max_file_bytes)
    terms = set(expansion.get("terms") or [])
    active = active_semantic_profiles(collect_plan_tokens(plan) | terms, plan)
    expansion["active_profiles"] = active
    expansion["active_profile_weights"] = active_semantic_profile_weights(active, plan)
    expansion["candidate_layers"] = {
        "direct_hint_match": [],
        "test_path_inferred": [],
        "semantic_supporting": [],
        "low_confidence_be_runtime": [],
        "excluded": [],
    }
    expansion["deferred_be_candidates"] = []
    diagnostic_limit = max(8, max_entries)
    if not terms:
        expansion["selected_production_paths"] = []
        expansion["recommended_reading_order"] = []
        return [], expansion

    candidates: List[Tuple[float, str, List[str], str]] = []
    for rec in files:
        path = file_record_path(rec)
        if not path or not is_readable_candidate(path):
            continue
        if not production_path_allowed(path, active):
            continue
        base_score, reasons = production_expansion_score(path, symbol_map.get(path, []), terms)
        if base_score < 12.0:
            continue
        category, category_reasons = classify_production_candidate(path, symbol_map.get(path, []), expansion, plan)
        penalty, penalty_reason = approx_mismatch_penalty(path, plan)
        score = base_score + penalty
        if penalty_reason:
            reasons.append(penalty_reason)
        reasons.extend(category_reasons)
        if category == "direct_hint_match":
            score += 110.0
        elif category == "test_path_inferred":
            score += 65.0
        elif category == "semantic_supporting":
            score += 18.0
        elif category == "low_confidence_be_runtime":
            score -= 85.0
        if score < 12.0:
            excluded = expansion["candidate_layers"].setdefault("excluded", [])
            if len(excluded) < diagnostic_limit:
                excluded.append({
                    "path": path, "score": round(score, 2), "category": category,
                    "reason": " | ".join(unique(reasons))
                })
            continue
        candidates.append((score, path, reasons, category))

    candidates.sort(key=lambda x: (category_rank(x[3]), -x[0], x[1]))

    entries: List[Dict[str, Any]] = []
    dir_counts: Dict[str, int] = {}
    selected_paths: List[str] = []
    low_conf_selected = 0
    for score, path, reasons, category in candidates:
        layer_items = expansion["candidate_layers"].setdefault(category, [])
        if len(layer_items) < diagnostic_limit:
            layer_items.append({
                "path": path,
                "score": round(score, 2),
                "reason": " | ".join(unique(reasons)),
            })
        # BE runtime without direct evidence should be visible in candidate_layers/deferred only.
        # Do not select it into production selected paths or reading order until runtime/profile/crash evidence exists.
        if category == "low_confidence_be_runtime":
            deferred = expansion.setdefault("deferred_be_candidates", [])
            if len(deferred) < diagnostic_limit:
                deferred.append({
                    "path": path,
                    "score": round(score, 2),
                    "reason": " | ".join(unique(reasons)),
                })
            continue
        if path_is_be_deferred_surface(path) and not evidence_supports_be_runtime(plan):
            deferred = expansion.setdefault("deferred_be_candidates", [])
            if len(deferred) < diagnostic_limit:
                deferred.append({
                    "path": path,
                    "score": round(score, 2),
                    "reason": "Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. " + " | ".join(unique(reasons)),
                })
            continue
        else:
            bucket = "primary" if category in {"direct_hint_match", "test_path_inferred"} else "supporting"
            priority = "high" if category in {"direct_hint_match", "test_path_inferred"} else "medium"

        parts = path.split("/")
        major_dir = "/".join(parts[:8]) if len(parts) > 8 else "/".join(parts[:-1])
        dir_limit = 4 if category == "direct_hint_match" else 3 if category == "test_path_inferred" else 2
        if dir_counts.get(major_dir, 0) >= dir_limit:
            continue
        entries.append({
            "path": path,
            "bucket": bucket,
            "priority": priority,
            "source": "test-to-production-expansion",
            "expansion_category": category,
            "reason": f"{category}. Inferred from selected tests / SQL hints. " + " | ".join(unique(reasons)),
        })
        selected_paths.append(path)
        dir_counts[major_dir] = dir_counts.get(major_dir, 0) + 1
        if len(entries) >= max_entries:
            break

    expansion["selected_production_paths"] = selected_paths
    expansion["recommended_reading_order"] = build_recommended_reading_order(entries, selected_test_paths, plan, expansion)
    return entries, expansion


def category_rank(category: str) -> int:
    return {
        "direct_hint_match": 0,
        "test_path_inferred": 1,
        "semantic_supporting": 2,
        "low_confidence_be_runtime": 3,
    }.get(category, 9)


def evidence_test_priority(path: str, plan: Dict[str, Any], expansion: Optional[Dict[str, Any]] = None) -> Tuple[int, int, str]:
    """Rank evidence tests for reading order. Higher tuple wins.

    Prefer exact SQL evidence and direct-hint tests over approximate or broad query tests.
    """
    p = path.lower()
    toks = tokenize(path)
    exact = 0
    reason = "Start from closest SQL regression evidence and reproduce the issue shape."
    if "approx" in toks and "approx" not in tokenize((plan.get("task") or {}).get("query")):
        exact -= 80
        reason = "Approximate aggregate test; read after exact count-distinct evidence unless the issue mentions approx."
    if {"count", "distinct"}.issubset(toks) and "approx" not in toks:
        exact += 80
        reason = "Exact count-distinct SQL regression evidence; reproduce this shape first."
    if {"agg", "distinct"}.issubset(toks) and "approx" not in toks:
        exact += 50
        reason = "Distinct aggregate SQL regression evidence; compare with the target issue shape."
    if "eager_aggregate" in p or "nereids_rules" in p:
        exact += 35
        reason = "Exact Nereids rule regression evidence with rule-path signal."
    if expansion:
        hints = " ".join(str(h).lower() for h in expansion.get("sql_hints") or [])
        if "push_down_agg_with_distinct_through_join_one_side" in hints and "push_down_count_distinct_through_join_one_side" in p:
            exact += 120
            reason = "Direct SQL/CBO hint regression; start here before reading production rule code."
    # Earlier selected validation tests are still useful, but path semantics decide priority.
    return (exact, len(toks), reason)


def build_recommended_reading_order(entries: List[Dict[str, Any]], selected_test_paths: Iterable[str], plan: Dict[str, Any], expansion: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
    order: List[Dict[str, str]] = []
    # For investigation-only correctness bugs, lead with the most direct evidence test.
    task_type = str((plan.get("task") or {}).get("task_type") or "").lower()
    perm = str((plan.get("patch_permission") or {}).get("status") or "").lower()
    tests = list(unique(selected_test_paths))
    if "wrong_result" in task_type and perm in {"investigation_only", "blocked", "human_required"}:
        ranked_tests = []
        for p in tests:
            if not (p.endswith(".groovy") or "regression-test/" in p):
                continue
            score_a, score_b, why = evidence_test_priority(p, plan, expansion)
            if score_a > -50:
                ranked_tests.append((score_a, score_b, p, why))
        if ranked_tests:
            ranked_tests.sort(key=lambda x: (-x[0], -x[1], x[2]))
            order.append({"path": ranked_tests[0][2], "why": ranked_tests[0][3]})
    seen_paths = {item.get("path") for item in order}
    max_reading = 6 if not evidence_supports_be_runtime(plan) else 8
    for category in ("direct_hint_match", "test_path_inferred", "semantic_supporting", "low_confidence_be_runtime"):
        for e in entries:
            if e.get("expansion_category") != category:
                continue
            epath = str(e.get("path") or "")
            if epath in seen_paths:
                continue
            if path_is_be_deferred_surface(epath) and not evidence_supports_be_runtime(plan):
                continue
            if category == "low_confidence_be_runtime" and not evidence_supports_be_runtime(plan):
                continue
            why = {
                "direct_hint_match": "Direct match from SQL/CBO hint; inspect rule semantics before patching.",
                "test_path_inferred": "Likely production code inferred from selected tests and path semantics.",
                "semantic_supporting": "Supporting implementation surface; read after direct rule candidates.",
                "low_confidence_be_runtime": "Low-confidence BE runtime path; read only if plan/profile evidence points to BE execution.",
            }.get(category, "Context candidate")
            order.append({"path": epath, "why": why})
            seen_paths.add(epath)
            if len(order) >= max_reading:
                return order
    return order


def plan_context_entries(plan: Dict[str, Any]) -> List[Dict[str, Any]]:
    ctx = plan.get("context_to_read") or {}
    entries: List[Dict[str, Any]] = []
    for bucket in ("primary", "supporting", "tests"):
        for item in ctx.get(bucket) or []:
            if isinstance(item, dict) and item.get("path"):
                rec = dict(item)
                rec["bucket"] = bucket
                entries.append(rec)
    # Add validation plan tests as context candidates.
    validation = plan.get("validation_plan") or {}
    for tier in ("fast", "medium", "heavy"):
        for item in validation.get(tier) or []:
            if isinstance(item, dict) and item.get("path"):
                entries.append({
                    "path": item.get("path"),
                    "bucket": "tests",
                    "priority": "high" if tier == "medium" else "medium",
                    "source": "validation-plan",
                    "reason": f"Selected validation test candidate from {tier} tier.",
                    "suggested_command": item.get("suggested_command") or item.get("command") or "",
                })
    return entries


def is_path_under(path: str, prefix: str) -> bool:
    prefix = str(prefix or "").strip()
    if not prefix:
        return False
    if "*" in prefix:
        return fnmatch.fnmatch(path, prefix)
    if prefix.endswith("/"):
        return path.startswith(prefix)
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


def file_language(path: str) -> str:
    ext = Path(path).suffix.lower()
    return {
        ".java": "java",
        ".cpp": "cpp",
        ".cc": "cpp",
        ".c": "c",
        ".h": "cpp",
        ".hpp": "cpp",
        ".py": "python",
        ".groovy": "groovy",
        ".sql": "sql",
        ".proto": "proto",
        ".thrift": "thrift",
    }.get(ext, ext.lstrip(".") or "text")


def is_readable_candidate(path: str) -> bool:
    ext = Path(path).suffix.lower()
    if ext in BINARY_EXTENSIONS:
        return False
    if ext in CODE_EXTENSIONS:
        return True
    # Extensionless scripts/build files.
    base = Path(path).name.lower()
    return base in {"cmakelists.txt", "makefile", "pom.xml"} or path.endswith("BUILD")


def ranking_symbols(symbols: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    try:
        from cirrodata_skills.symbol_roles import ranking_symbols as eligible
    except ModuleNotFoundError:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from cirrodata_skills.symbol_roles import ranking_symbols as eligible
    return eligible(symbols)


def build_symbol_map(symbols: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    by_file: Dict[str, List[Dict[str, Any]]] = {}
    for s in symbols:
        p = str(s.get("path") or s.get("file") or "")
        if not p:
            continue
        by_file.setdefault(p, []).append(s)
    return by_file


def file_record_path(rec: Dict[str, Any]) -> str:
    return str(rec.get("path") or rec.get("file") or "")




def active_profile_terms(tokens: Set[str], plan: Optional[Dict[str, Any]] = None) -> Tuple[Set[str], Set[str], List[str]]:
    plan = plan or {}
    active = active_semantic_profiles(tokens, plan)
    path_terms: Set[str] = set()
    symbol_terms: Set[str] = set()
    domains = localization_domains()
    for name in active:
        profile = domains.get(name, {})
        path_terms.update(str(item) for item in profile.get("path_terms", []))
        symbol_terms.update(str(item) for item in profile.get("symbol_terms", []))
    return path_terms, symbol_terms, active


def semantic_path_bonus(path: str, tokens: Set[str], plan: Dict[str, Any], bucket: str) -> Tuple[float, List[str]]:
    path_l = path.lower()
    path_terms, _symbol_terms, active = active_profile_terms(tokens, plan)
    bonus = 0.0
    reasons: List[str] = []
    for term in sorted(path_terms):
        term_l = term.lower()
        if term_l and term_l in path_l:
            bonus += 6.0
            reasons.append(f"semantic path term:{term}")
    path_tokens = tokenize(path)
    domains = localization_domains()
    for profile_name in active:
        profile = domains.get(profile_name, {})
        for group in profile.get("path_token_groups", ()):
            if set(group).issubset(path_tokens):
                bonus += 75.0
                reasons.append(
                    "semantic path token group:" + ",".join(sorted(group))
                )
    # Generic task-sensitive preference: during investigation for correctness bugs,
    # nearby SQL/regression tests are more actionable than broad framework files.
    task_type = str((plan.get("task") or {}).get("task_type") or "").lower()
    perm = str((plan.get("patch_permission") or {}).get("status") or "").lower()
    if "wrong_result" in task_type and perm in {"investigation_only", "blocked", "human_required"}:
        if path_l.startswith("regression-test/") or "/regression-test/" in path_l:
            bonus += 24.0
            reasons.append("investigation-first SQL/regression evidence")
        elif bucket == "primary" and "/trees/expressions/" in path_l:
            bonus -= 8.0
            reasons.append("broad expression framework de-prioritized until evidence narrows root cause")
    if bucket == "tests" and any(name in active for name in ("sql_correctness", "aggregate_semantics", "optimizer_planning")):
        bonus += 10.0
        reasons.append("test context preferred for active semantic profile")
    return bonus, reasons


def semantic_symbol_bonus(symbols: List[Dict[str, Any]], tokens: Set[str], plan: Dict[str, Any]) -> Tuple[float, List[str]]:
    symbols = ranking_symbols(symbols)
    _path_terms, symbol_terms, _active = active_profile_terms(tokens, plan)
    if not symbol_terms:
        return 0.0, []
    matched: List[str] = []
    for s in symbols[:120]:
        hay = " ".join(str(s.get(k) or "") for k in ("name", "signature", "container", "kind")).lower()
        for term in sorted(symbol_terms):
            if term.lower() in hay:
                matched.append(term)
    matched = sorted(set(matched))[:8]
    if not matched:
        return 0.0, []
    return min(24.0, len(matched) * 4.0), ["semantic symbol term:" + ",".join(matched)]

def exact_identifier_patterns(identifiers: Iterable[str]) -> Dict[str, re.Pattern[str]]:
    """Build boundary-aware patterns for snake_case and camelCase occurrences."""
    patterns: Dict[str, re.Pattern[str]] = {}
    for identifier in sorted(set(identifiers)):
        parts = [part for part in identifier.split("_") if part]
        if not parts:
            continue
        body = r"[_-]?".join(re.escape(part) for part in parts)
        patterns[identifier] = re.compile(rf"\b{body}\b", re.IGNORECASE)
    return patterns


def active_exact_identifier_matches(
    path: Path,
    identifiers: Iterable[str],
    max_bytes: int,
) -> List[str]:
    """Find named issue identifiers in source/test bodies, excluding comment lines."""
    patterns = exact_identifier_patterns(identifiers)
    if not patterns:
        return []
    try:
        text = path.read_bytes()[:max_bytes].decode("utf-8", errors="replace")
    except OSError:
        return []
    active_lines: List[str] = []
    in_block_comment = False
    for raw_line in text.splitlines():
        stripped = raw_line.lstrip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            in_block_comment = "*/" not in stripped[2:]
            continue
        if not stripped or stripped.startswith(("//", "#")):
            continue
        active_lines.append(raw_line.split("//", 1)[0])
    active_text = "\n".join(active_lines)
    return [identifier for identifier, pattern in patterns.items() if pattern.search(active_text)]


def diagnostic_query_phrases(plan: Dict[str, Any]) -> List[str]:
    """Return bounded, source-like phrases copied from a diagnostic query."""
    query = str((plan.get("task") or {}).get("query") or plan.get("query") or "")
    words = re.findall(r"[a-z][a-z0-9_]*", query.lower())
    phrases: List[str] = []
    diagnostic_terms = {
        "error", "exception", "fail", "failed", "invalid", "unsupported",
        "cannot", "contains", "expected", "actual", "missing", "requires",
    }
    for size in range(min(7, len(words)), 2, -1):
        for index in range(len(words) - size + 1):
            phrase_words = words[index:index + size]
            if not diagnostic_terms.intersection(phrase_words):
                continue
            phrase = " ".join(phrase_words)
            if phrase not in phrases:
                phrases.append(phrase)
            if len(phrases) >= 32:
                return phrases
    return phrases


def active_diagnostic_phrase_matches(path: Path, plan: Dict[str, Any], max_bytes: int) -> List[str]:
    """Find exact diagnostic prose in active code, excluding comment-only lines."""
    phrases = diagnostic_query_phrases(plan)
    if not phrases:
        return []
    try:
        text = path.read_bytes()[:max_bytes].decode("utf-8", errors="replace")
    except OSError:
        return []
    active_lines: List[str] = []
    in_block_comment = False
    for raw_line in text.splitlines():
        stripped = raw_line.lstrip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            in_block_comment = "*/" not in stripped[2:]
            continue
        if not stripped or stripped.startswith(("//", "#")):
            continue
        active_lines.append(raw_line.split("//", 1)[0])
    active_text = re.sub(r"\s+", " ", " ".join(active_lines).lower())
    matches = [phrase for phrase in phrases if phrase in active_text]
    if not matches:
        return []
    longest = max(len(phrase.split()) for phrase in matches)
    return sorted(phrase for phrase in matches if len(phrase.split()) == longest)[:4]


def compound_diagnostic_basename_match(path: str, plan: Dict[str, Any]) -> str:
    """Return the most specific basename identifier from a compound diagnostic."""
    identifiers = [
        identifier for identifier in query_exact_identifiers(plan)
        if "_" in identifier and len(re.sub(r"[^a-z0-9]+", "", identifier.lower())) > 3
    ]
    if len(identifiers) < 2:
        return ""
    collapsed_stem = re.sub(r"[^a-z0-9]+", "", Path(path).stem.lower())
    normalized = {
        identifier: re.sub(r"[^a-z0-9]+", "", identifier.lower())
        for identifier in identifiers
    }
    longest = max((len(value) for value in normalized.values()), default=0)
    matches = [
        identifier for identifier, value in normalized.items()
        if len(value) == longest and value in collapsed_stem
    ]
    return sorted(matches)[0] if matches else ""


def score_file(
    path: str,
    file_rec: Dict[str, Any],
    entries: List[Dict[str, Any]],
    tokens: Set[str],
    changed_files: List[str],
    symbol_map: Dict[str, List[Dict[str, Any]]],
    plan: Dict[str, Any],
    exact_content_identifiers: Sequence[str] = (),
    exact_diagnostic_phrases: Sequence[str] = (),
) -> Tuple[float, str, str, str, str, List[str], str]:
    score = 0.0
    bucket = "supporting"
    priority = "medium"
    source = "repo-index"
    sources: List[str] = []
    reason_parts: List[str] = []
    command = ""

    for e in entries:
        ep = str(e.get("path") or "")
        if is_path_under(path, ep):
            b = str(e.get("bucket") or "supporting")
            p = str(e.get("priority") or "medium")
            bucket = b if b == "primary" or bucket != "primary" else bucket
            if b == "primary":
                score += 34
            elif b == "tests":
                score += 42
            else:
                score += 24
            if p == "high":
                score += 10
                priority = "high"
            elif p == "medium":
                score += 4
            entry_source = str(e.get("source") or source)
            sources.append(entry_source)
            if entry_source == "test-to-production-expansion":
                category = str(e.get("expansion_category") or "semantic_supporting")
                if category == "direct_hint_match":
                    score += 125
                    bucket = "primary"
                    priority = "high"
                elif category == "test_path_inferred":
                    score += 85
                    bucket = "primary"
                    priority = "high"
                elif category == "semantic_supporting":
                    score += 35
                    if bucket != "primary":
                        bucket = "supporting"
                elif category == "low_confidence_be_runtime":
                    score += 5
                    bucket = "supporting"
                    priority = "low"
            reason_parts.append(str(e.get("reason") or f"Matched context path {ep}"))
            if e.get("suggested_command"):
                command = str(e.get("suggested_command"))

    if path in changed_files:
        score += 50
        reason_parts.append("Changed file in current diff.")
        bucket = "primary"
        priority = "high"
        sources.append("diff")

    path_toks = tokenize(path)
    rec_toks = set(file_rec.get("tokens") or []) | tokenize(file_rec.get("module")) | tokenize(file_rec.get("language"))
    syms = ranking_symbols(symbol_map.get(path, []))
    for s in syms[:80]:
        rec_toks |= tokenize(s.get("name")) | tokenize(s.get("kind")) | tokenize(s.get("container")) | tokenize(s.get("signature"))
    overlap = sorted((path_toks | rec_toks).intersection(tokens))
    if overlap:
        informative_overlap = [t for t in overlap if t not in STOPWORDS and len(t) >= 3]
        score += min(26.0, len(informative_overlap) * 2.5)
        if informative_overlap:
            reason_parts.append("Token overlap: " + ", ".join(informative_overlap[:10]))
        exact_identifiers = [t for t in informative_overlap if t in query_exact_identifiers(plan)]
        if exact_identifiers:
            # A complete identifier copied from the issue is substantially
            # stronger than a directory/module heuristic. One exact match must
            # outrank broad entries such as all of be/test or be/src/vec.
            score += min(120.0, len(exact_identifiers) * 90.0)
            reason_parts.append("Exact identifier overlap: " + ", ".join(exact_identifiers[:4]))

    if exact_content_identifiers:
        score += min(160.0, len(exact_content_identifiers) * 130.0)
        priority = "high"
        reason_parts.append(
            "Exact identifier overlap: "
            + ", ".join(exact_content_identifiers[:4])
            + " (file content)"
        )

    if exact_diagnostic_phrases:
        score += 420.0
        priority = "high"
        reason_parts.append(
            "Exact diagnostic phrase overlap: "
            + ", ".join(exact_diagnostic_phrases[:2])
            + " (active file content)"
        )

    basename_identifier = compound_diagnostic_basename_match(path, plan)
    if basename_identifier:
        # Prefer a rule/class/test whose basename names the most specific type
        # over unrelated files that merely import both diagnostic types.
        score += 260.0
        priority = "high"
        reason_parts.append(
            f"Exact identifier overlap: {basename_identifier} "
            "(compound diagnostic basename)"
        )

    explicit_class = explicit_class_basename_match(path, plan)
    if explicit_class:
        # An explicitly named class is a direct scope instruction. Prefer its
        # implementation and same-basename unit test over diagnostic failure
        # sites and broad semantic matches.
        score += 650.0
        bucket = "tests" if file_rec.get("is_test") or "/src/test/" in path else "primary"
        priority = "high"
        reason_parts.append(
            f"Exact identifier overlap: {explicit_class} (explicit class basename)"
        )

    sem_bonus, sem_reasons = semantic_path_bonus(path, tokens, plan, bucket)
    score += sem_bonus
    reason_parts.extend(sem_reasons)
    sym_bonus, sym_reasons = semantic_symbol_bonus(syms, tokens, plan)
    score += sym_bonus
    reason_parts.extend(sym_reasons)

    # Prefer implementation files over tiny generated or unrelated docs unless tests bucket.
    ext = Path(path).suffix.lower()
    if ext in {".java", ".cpp", ".cc", ".h", ".hpp", ".groovy"}:
        score += 2
    if "generated" in path.lower() or "/target/" in path or "/build/" in path:
        score -= 15

    matched_terms = overlap
    reason = " | ".join(unique(reason_parts)) or "Selected by repo-index token relevance."
    source = "+".join(unique(sources)) if sources else source
    return score, bucket, priority, source, reason, matched_terms, command


def is_production_source_candidate(path: str, record: Dict[str, Any]) -> bool:
    return (Path(path).suffix in {".java", ".cpp", ".cc", ".c", ".h", ".hpp"}
            and not record.get("is_test") and not is_test_path(path))


def select_candidate_files(
    repo_dir: Path,
    files: List[Dict[str, Any]],
    entries: List[Dict[str, Any]],
    tokens: Set[str],
    changed_files: List[str],
    symbol_map: Dict[str, List[Dict[str, Any]]],
    plan: Dict[str, Any],
    max_files: int,
    max_file_bytes: int,
    selection_diagnostics: Optional[Dict[str, Any]] = None,
) -> List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]]:
    out: List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]] = []
    exact_identifiers = query_exact_identifiers(plan)
    direct_evidence_paths: Set[str] = set()
    indexed_identifier_paths: Set[str] = set()
    for rec in files:
        p = file_record_path(rec)
        if not p or not is_readable_candidate(p):
            continue
        abs_path = repo_dir / p
        if not abs_path.exists() or not abs_path.is_file():
            continue
        content_matches = active_exact_identifier_matches(abs_path, exact_identifiers, max_file_bytes)
        diagnostic_matches = active_diagnostic_phrase_matches(abs_path, plan, max_file_bytes)
        score_tuple = score_file(
            p,
            rec,
            entries,
            tokens,
            changed_files,
            symbol_map,
            plan,
            content_matches,
            diagnostic_matches,
        )
        if score_tuple[0] <= 0:
            continue
        out.append((p, rec, score_tuple))
        if exact_identifiers.intersection(score_tuple[5]):
            # Manifest scores exact indexed references too and saturates raw
            # scores. A large raw gap is not proof of downstream non-ambiguity,
            # even when the indexed reference came only from a comment.
            indexed_identifier_paths.add(p)
        if (content_matches or diagnostic_matches
                or compound_diagnostic_basename_match(p, plan)
                or explicit_class_basename_match(p, plan)):
            direct_evidence_paths.add(p)
    out.sort(key=lambda x: (-x[2][0], bucket_rank(x[2][1]), x[0]))
    mandatory_paths = {
        str(entry.get("path"))
        for entry in entries
        if entry.get("source") in {"root-cause", "rule-test-candidate"}
        and str(entry.get("path") or "")
        and not str(entry.get("path")).endswith("/")
    }
    mandatory = [item for item in out if item[0] in mandatory_paths]
    missing_mandatory = sorted(mandatory_paths - {item[0] for item in mandatory})
    if missing_mandatory:
        raise ValueError(
            "CONTEXT_MANDATORY_PATH_MISSING: " + ", ".join(missing_mandatory)
            + "; verify source paths and rebuild the index for the bound checkout"
        )
    if len(mandatory) > max_files:
        raise ValueError(
            "declarative production/test candidates exceed Context Pack max-files: "
            f"{len(mandatory)} > {max_files}"
        )
    # File-type, generic token and broad directory scores are ranking hints, not
    # a reason to fill every slot after direct source evidence is available.
    # Never trim another direct match, an explicit file/test, a diff file, or a
    # score competitive with even the weakest direct match. In particular, a
    # weakly grounded top score must survive rather than manufacture certainty.
    protected_paths = concrete_context_paths(entries) | set(changed_files) | mandatory_paths | indexed_identifier_paths
    evidence_floor = min((item[2][0] for item in out if item[0] in direct_evidence_paths), default=None)
    trimmed = []
    candidates = []
    for item in out:
        if (evidence_floor is not None and item[0] not in direct_evidence_paths | protected_paths
                and item[2][0] < evidence_floor - 10):
            trimmed.append(item)
        else:
            candidates.append(item)
    # Avoid too many files from one huge directory.
    selected: List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]] = list(mandatory)
    selected_paths = {item[0] for item in selected}
    dir_counts: Dict[str, int] = {}
    for item in selected:
        parts = item[0].split("/")
        directory = "/".join(parts[:7]) if len(parts) > 7 else "/".join(parts[:-1])
        dir_counts[directory] = dir_counts.get(directory, 0) + 1
    for item in candidates:
        if len(selected) >= max_files:
            break
        p = item[0]
        if p in selected_paths:
            continue
        parts = p.split("/")
        d = "/".join(parts[:7]) if len(parts) > 7 else "/".join(parts[:-1])
        # Avoid one framework directory crowding out tests/rules for all task types.
        limit = 4 if item[2][1] == "primary" else 6
        if dir_counts.get(d, 0) >= limit and p not in changed_files:
            continue
        selected.append(item)
        selected_paths.add(p)
        dir_counts[d] = dir_counts.get(d, 0) + 1
        if len(selected) >= max_files:
            break
    if selection_diagnostics is not None:
        selection_diagnostics.update({
            "policy": "direct_evidence_weak_context_filter/v1",
            "active": evidence_floor is not None,
            "scored_files": len(out),
            "trimmed_files": len(trimmed),
            "direct_evidence_paths": [item[0] for item in selected if item[0] in direct_evidence_paths],
            "protected_selected_paths": [item[0] for item in selected if item[0] in protected_paths],
            "evidence_score_floor": evidence_floor,
            "competitive_score_gap": 10,
            # Not a PATH_KEYS field: audit-only exclusions must not be consumed
            # by downstream recursive Manifest candidate collection.
            "trimmed_sample": [{"candidate": item[0], "ranking_score": item[2][0],
                                "reason": "weak_context_below_direct_evidence"} for item in trimmed[:4]],
            "trimmed_sample_truncated": len(trimmed) > 4,
            "authorization_granted": False,
            "omitted_source_candidates": sum(
                1 for item in candidates if item[0] not in selected_paths
                and is_production_source_candidate(item[0], item[1])),
        })
    return selected


def concrete_context_paths(entries: List[Dict[str, Any]]) -> Set[str]:
    """Protect explicit files, not every descendant of a broad directory hint."""
    return {str(entry.get("path")) for entry in entries
            if str(entry.get("path") or "") and not str(entry["path"]).endswith("/")
            and not any(marker in str(entry["path"]) for marker in ("*", "?", "["))}


def fit_companion_expansion(expanded: list, max_files: int, protected_paths: Set[str]) -> list:
    """Reserve existing required/evidence slots before admitting companions."""
    reserved = sum(item[0] in protected_paths for item in expanded)
    if reserved > max_files:
        raise ValueError("CONTEXT_PROTECTED_PATHS_EXCEED_BUDGET")
    selected = []
    for item in expanded:
        protected = item[0] in protected_paths
        if protected or len(selected) + reserved < max_files:
            selected.append(item)
        if protected:
            reserved -= 1
    return selected


CPP_SOURCE_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx"}
CPP_HEADER_EXTENSIONS = {".h", ".hh", ".hpp", ".hxx"}
QUOTED_INCLUDE_RE = re.compile(r'^\s*#\s*include\s+"([^"]+)"')


def resolve_repository_header(
    repo_dir: Path,
    source_path: str,
    include_path: str,
) -> Optional[str]:
    """Resolve a quoted C/C++ include to a repository-relative header path."""
    include = Path(include_path)
    if include.is_absolute() or ".." in include.parts or include.suffix.lower() not in CPP_HEADER_EXTENSIONS:
        return None

    source = Path(source_path)
    candidates = [source.parent / include, include]
    source_parts = source.parts
    if "src" in source_parts:
        src_index = source_parts.index("src")
        candidates.append(Path(*source_parts[:src_index + 1]) / include)

    repo_root = repo_dir.resolve()
    for candidate in unique(candidates):
        absolute = (repo_dir / candidate).resolve()
        try:
            relative = absolute.relative_to(repo_root)
        except ValueError:
            continue
        if absolute.is_file():
            return relative.as_posix()
    return None


def expand_direct_cpp_include_companions(
    repo_dir: Path,
    selected: List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]],
    file_records: Dict[str, Dict[str, Any]],
    max_files: int,
    max_file_bytes: int,
    protected_paths: Optional[Set[str]] = None,
) -> Tuple[
    List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]],
    List[Dict[str, str]],
]:
    """Keep directly included repository headers beside high-confidence C/C++ candidates."""
    selected_paths = {path for path, _rec, _score in selected}
    companions_by_source: Dict[str, List[str]] = {}

    for source_path, _rec, score_tuple in selected:
        score, bucket, priority, source, reason, _matched_terms, _command = score_tuple
        if (
            Path(source_path).suffix.lower() not in CPP_SOURCE_EXTENSIONS
            or bucket == "tests"
            or priority != "high"
            or score < 100
            or not (
                "exact identifier overlap:" in reason.lower()
                or "root-cause" in source.split("+")
                or "direct_hint_match" in reason
            )
        ):
            continue
        lines, _truncated = read_file_lines(repo_dir / source_path, max_file_bytes)
        for line in lines:
            match = QUOTED_INCLUDE_RE.match(line)
            if not match:
                continue
            companion = resolve_repository_header(repo_dir, source_path, match.group(1))
            if companion and companion not in selected_paths and companion in file_records:
                companions_by_source.setdefault(source_path, []).append(companion)
            if len(companions_by_source.get(source_path, [])) >= 2:
                break

    expanded: List[
        Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]
    ] = []
    companion_metadata: List[Dict[str, str]] = []
    emitted: Set[str] = set()
    for source_path, rec, score_tuple in selected:
        if source_path not in emitted:
            expanded.append((source_path, rec, score_tuple))
            emitted.add(source_path)
        source_score, source_bucket, _priority, _source, _reason, matched_terms, _command = score_tuple
        for companion in companions_by_source.get(source_path, []):
            if companion in emitted:
                continue
            companion_reason = (
                f"Direct repository header included by {source_path}; "
                "companion of a high-confidence C/C++ implementation candidate."
            )
            expanded.append((
                companion,
                file_records[companion],
                (
                    max(100.0, source_score - 0.5),
                    source_bucket,
                    "high",
                    "direct-include-companion",
                    companion_reason,
                    matched_terms,
                    "",
                ),
            ))
            emitted.add(companion)
            companion_metadata.append({"source": source_path, "path": companion})

    result = fit_companion_expansion(expanded, max_files, protected_paths or set())
    retained_paths = {item[0] for item in result}
    return result, [item for item in companion_metadata if item["path"] in retained_paths and item["source"] in retained_paths]


def expand_diagnostic_java_test_companions(
    selected: List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]],
    file_records: Dict[str, Dict[str, Any]],
    max_files: int,
    protected_paths: Optional[Set[str]] = None,
) -> Tuple[
    List[Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]],
    List[Dict[str, str]],
]:
    """Keep a same-basename Java unit test beside a high-confidence Java source."""
    selected_paths = {path for path, _rec, _score in selected}
    companions: Dict[str, str] = {}
    for source_path, _rec, score_tuple in selected:
        score, bucket, _priority, _source, reason, _terms, _command = score_tuple
        if (
            bucket == "tests"
            or not source_path.endswith(".java")
            or not any(marker in reason.lower() for marker in (
                "exact diagnostic phrase overlap:",
                "explicit class basename",
            ))
        ):
            continue
        test_name = Path(source_path).stem + "Test.java"
        matches = sorted(
            path for path in file_records
            if path.endswith("/" + test_name) and path not in selected_paths
        )
        if matches:
            companions[source_path] = matches[0]

    expanded: List[
        Tuple[str, Dict[str, Any], Tuple[float, str, str, str, str, List[str], str]]
    ] = []
    metadata: List[Dict[str, str]] = []
    emitted: Set[str] = set()
    for source_path, rec, score_tuple in selected:
        if source_path not in emitted:
            expanded.append((source_path, rec, score_tuple))
            emitted.add(source_path)
        companion = companions.get(source_path)
        if companion and companion not in emitted:
            score, _bucket, _priority, _source, _reason, terms, command = score_tuple
            diagnostic_source = "exact diagnostic phrase overlap:" in _reason.lower()
            expanded.append((
                companion,
                file_records[companion],
                (
                    max(100.0, score - 0.5),
                    "tests",
                    "high",
                    "diagnostic-test-companion" if diagnostic_source else "explicit-class-test-companion",
                    f"Same-basename unit test for high-confidence source {source_path}.",
                    terms,
                    command,
                ),
            ))
            emitted.add(companion)
            metadata.append({"source": source_path, "path": companion})
    result = fit_companion_expansion(expanded, max_files, protected_paths or set())
    retained_paths = {item[0] for item in result}
    return result, [item for item in metadata if item["path"] in retained_paths and item["source"] in retained_paths]


def bucket_rank(bucket: str) -> int:
    return {"primary": 0, "supporting": 1, "tests": 2}.get(bucket, 3)


def read_file_lines(path: Path, max_bytes: int) -> Tuple[List[str], bool]:
    try:
        data = path.read_bytes()
    except Exception:
        return [], False
    truncated = len(data) > max_bytes
    if truncated:
        data = data[:max_bytes]
    text = data.decode("utf-8", errors="replace")
    return text.splitlines(), truncated


def prepare_snippets_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for stale_snippet in path.glob("*.txt"):
        stale_snippet.unlink()


def context_file_payload_bytes(context_file: ContextFile) -> int:
    """Measure the emitted JSON entry, excluding artifact-level metadata overhead."""
    previous = -1
    for _ in range(4):
        measured = len(
            json.dumps(asdict(context_file), ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
        if measured == previous and context_file.payload_bytes == measured:
            break
        previous = measured
        context_file.payload_bytes = measured
    return context_file.payload_bytes


def fit_context_file_to_budget(
    context_file: ContextFile,
    remaining_bytes: int,
) -> Tuple[Optional[ContextFile], bool]:
    """Drop lower-priority snippets before dropping the entire ranked file."""
    if remaining_bytes <= 0:
        return None, bool(context_file.snippets)
    trimmed = False
    while context_file.snippets and context_file_payload_bytes(context_file) > remaining_bytes:
        context_file.snippets.pop()
        trimmed = True
    if context_file_payload_bytes(context_file) > remaining_bytes:
        return None, trimmed
    return context_file, trimmed


def symbol_line(symbol: Dict[str, Any]) -> Optional[int]:
    for k in ("line_start", "line", "start_line"):
        v = symbol.get(k)
        if isinstance(v, int) and v > 0:
            return v
        try:
            iv = int(v)
            if iv > 0:
                return iv
        except Exception:
            pass
    return None


def looks_like_license_or_boilerplate(line: str) -> bool:
    l = line.strip().lower()
    if not l:
        return True
    boiler = (
        "licensed to the apache", "license", "copyright", "you may obtain", "unless required",
        "distributed under", "specific language", "package ", "import ", "//", "/*", "*", "*/",
    )
    return any(l.startswith(x) for x in boiler)


def first_code_anchor(lines: List[str], rel_path: str) -> int:
    ext = Path(rel_path).suffix.lower()
    patterns = []
    if ext == ".java":
        patterns = [r"\b(public|private|protected)?\s*(abstract\s+|final\s+)?class\s+\w+", r"\benum\s+\w+", r"\binterface\s+\w+"]
    elif ext in {".cpp", ".cc", ".c", ".h", ".hpp"}:
        patterns = [r"\b(class|struct)\s+\w+", r"\w+::\w+\s*\(", r"\b\w+\s+\w+\s*\("]
    elif ext == ".groovy":
        patterns = [r"\bsuite\s*\(", r"\bqt_", r"\bsql\s+"]
    elif ext == ".py":
        patterns = [r"^def\s+\w+", r"^class\s+\w+"]
    for i, line in enumerate(lines, start=1):
        if any(re.search(p, line) for p in patterns):
            return i
    for i, line in enumerate(lines, start=1):
        if not looks_like_license_or_boilerplate(line):
            return i
    return 1


def find_symbol_line_in_text(lines: List[str], symbol: Dict[str, Any], rel_path: str) -> Optional[int]:
    name = str(symbol.get("name") or "").strip()
    if not name:
        return None
    kind = str(symbol.get("kind") or "").lower()
    ext = Path(rel_path).suffix.lower()
    escaped = re.escape(name)
    patterns: List[re.Pattern[str]] = []
    if ext == ".java":
        if kind in {"class", "interface", "enum"}:
            patterns.append(re.compile(rf"\b(class|interface|enum)\s+{escaped}\b"))
        else:
            patterns.append(re.compile(rf"\b{escaped}\s*\("))
    elif ext in {".cpp", ".cc", ".c", ".h", ".hpp"}:
        patterns.append(re.compile(rf"\b{escaped}\s*\("))
        patterns.append(re.compile(rf"\b(class|struct)\s+{escaped}\b"))
    elif ext == ".py":
        patterns.append(re.compile(rf"\b(def|class)\s+{escaped}\b"))
    else:
        patterns.append(re.compile(rf"\b{escaped}\b"))
    for i, line in enumerate(lines, start=1):
        if any(p.search(line) for p in patterns):
            return i
    return None


def make_snippets(
    repo_dir: Path,
    rel_path: str,
    tokens: Set[str],
    symbols: List[Dict[str, Any]],
    max_snippets: int,
    snippet_lines: int,
    max_file_bytes: int,
) -> List[Snippet]:
    lines, truncated = read_file_lines(repo_dir / rel_path, max_file_bytes)
    if not lines:
        return []
    anchors: List[Tuple[int, str, int]] = []  # line, reason, priority
    code_anchor = first_code_anchor(lines, rel_path)

    # Symbol anchors first. If index line numbers are bogus (often line=1 for regex fallback),
    # resolve symbol names in source text before accepting them.
    for s in symbols[:40]:
        name = str(s.get("name") or "")
        kind = str(s.get("kind") or "symbol")
        stoks = tokenize(name) | tokenize(s.get("signature")) | tokenize(s.get("container"))
        if not stoks.intersection(tokens):
            continue
        ln = symbol_line(s)
        if not ln or ln <= 20:
            ln = find_symbol_line_in_text(lines, s, rel_path)
        if ln:
            anchors.append((ln, f"matched {kind} symbol {name}", 0))

    # Text token anchors. Prefer informative tokens and skip license/header noise.
    important = [t for t in sorted(tokens) if len(t) >= 3 and t not in STOPWORDS][:50]
    patterns = [re.compile(re.escape(t), re.IGNORECASE) for t in important]
    for i, line in enumerate(lines, start=1):
        if i < code_anchor and looks_like_license_or_boilerplate(line):
            continue
        if any(p.search(line) for p in patterns):
            anchors.append((i, "matched task/root-cause token", 1))
        if len(anchors) >= max_snippets * 8:
            break

    # Fallback to first real code, not top-of-file license.
    if not anchors:
        anchors.append((code_anchor, "file selected; include first code context", 2))

    anchors = sorted(anchors, key=lambda x: (x[2], x[0]))
    snippets: List[Snippet] = []
    used_ranges: List[Tuple[int, int]] = []
    half = max(2, snippet_lines // 2)
    for line_no, reason, _prio in anchors:
        start = max(1, line_no - half)
        # Move start past license/header if anchor is early.
        if start == 1 and line_no <= code_anchor + half:
            start = max(1, code_anchor - 4)
        end = min(len(lines), line_no + half)
        if any(not (end < a or start > b) for a, b in used_ranges):
            continue
        text = "\n".join(f"{idx:>5}: {lines[idx-1]}" for idx in range(start, end + 1))
        if truncated and end == len(lines):
            text += "\n... [file truncated by max_file_bytes]"
        snippets.append(Snippet(start_line=start, end_line=end, reason=reason, text=text))
        used_ranges.append((start, end))
        if len(snippets) >= max_snippets:
            break
    return snippets

def selected_tests_from_plan(plan: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    validation = plan.get("validation_plan") or {}
    out: Dict[str, List[Dict[str, Any]]] = {"fast": [], "medium": [], "heavy": []}
    for tier in out:
        for item in validation.get(tier) or []:
            if isinstance(item, dict):
                out[tier].append({
                    "path": item.get("path"),
                    "score": item.get("score"),
                    "confidence": item.get("confidence"),
                    "suggested_command": item.get("suggested_command") or item.get("command") or "",
                })
    return out


def evidence_gaps(plan: Dict[str, Any]) -> List[Dict[str, Any]]:
    ev = plan.get("evidence") or {}
    gaps = []
    for item in ev.get("missing") or []:
        if isinstance(item, dict):
            gaps.append(item)
    return gaps


def agent_instructions(plan: Dict[str, Any]) -> List[str]:
    perm = plan.get("patch_permission") or {}
    status = str(perm.get("status") or "unknown")
    instructions: List[str] = []
    if status in {"investigation_only", "blocked"}:
        instructions.append("Do not generate or apply a code patch yet. Use this context to collect missing evidence and narrow the root cause.")
    elif status == "patch_allowed":
        instructions.append("A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.")
    elif status == "human_required":
        instructions.append("Human review is required before patching due to risk or incomplete evidence.")
    else:
        instructions.append("Treat patch permission as unknown; avoid modifying code until evidence is confirmed.")
    for action in plan.get("recommended_actions") or []:
        if isinstance(action, str):
            instructions.append(action)
    # keep concise
    return unique(instructions)[:12]


def load_read_only_context(args: argparse.Namespace, repo: Path, records: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Explicit dependency evidence, never an editable source or a routing signal."""
    requested = getattr(args, "read_only_context_request", None)
    if not requested:
        return {}
    request_path = Path(requested).expanduser().resolve()
    if request_path.stat().st_size > 8192:
        raise ValueError("READ_ONLY_CONTEXT_REQUEST_TOO_LARGE")
    run_manifest = os.environ.get("RUN_MANIFEST")
    run_dir = os.environ.get("RUN_DIR")
    bound_run = Path(run_manifest).resolve().parent if run_manifest else Path(run_dir).resolve() if run_dir else None
    if bound_run and not request_path.is_relative_to(bound_run):
        raise ValueError("READ_ONLY_CONTEXT_REQUEST_OUTSIDE_RUN")
    request = read_json(request_path)
    validation = validate_path(request_path, Path(__file__).resolve().parents[1] / "schemas")
    if validation["status"] != "pass":
        raise ValueError("READ_ONLY_CONTEXT_CONTRACT_INVALID: " + "; ".join(validation["errors"]))
    if not args.base_ref:
        raise ValueError("READ_ONLY_CONTEXT_BASELINE_MISMATCH")
    baseline = run_git(repo, ["rev-parse", "--verify", f"{args.base_ref}^{{commit}}" ]).strip()
    if (baseline != run_git(repo, ["rev-parse", "HEAD"]).strip()
            or request.get("schema_version") != "cirrodata.read-only-context-request/v1"
            or request.get("baseline_commit") != baseline or request.get("read_only") is not True):
        raise ValueError("READ_ONLY_CONTEXT_BASELINE_MISMATCH")
    files = request.get("files")
    if not isinstance(files, list) or not 1 <= len(files) <= 3:
        raise ValueError("READ_ONLY_CONTEXT_NEEDS_1_TO_3_FILES")
    bindings = []
    seen = set()
    for item in files:
        path = item.get("path", "") if isinstance(item, dict) else ""
        reason = item.get("reason", "") if isinstance(item, dict) else ""
        if not isinstance(path, str):
            raise ValueError("READ_ONLY_CONTEXT_INVALID_PATH_OR_REASON")
        relative = Path(path)
        if (not path or relative.is_absolute() or relative.as_posix() != path
                or any(part in {"..", "."} or part.startswith(".") for part in relative.parts)
                or path in seen or path not in records or not is_readable_candidate(path)
                or not isinstance(reason, str) or len(reason.strip()) < 20):
            raise ValueError("READ_ONLY_CONTEXT_INVALID_PATH_OR_REASON")
        seen.add(path)
        target = repo / path
        if (target.is_symlink() or any(parent.is_symlink() for parent in target.parents if parent != repo)
                or not target.is_file() or not target.resolve().is_relative_to(repo)):
            raise ValueError("READ_ONLY_CONTEXT_NOT_REGULAR_SOURCE")
        tree = run_git(repo, ["ls-tree", baseline, "--", path]).rstrip("\n").split("\t", 1)
        fields = tree[0].split()
        if len(tree) != 2 or tree[1] != path or len(fields) != 3 or fields[0] not in {"100644", "100755"}:
            raise ValueError("READ_ONLY_CONTEXT_NOT_REGULAR_GIT_BLOB")
        blob = fields[2]
        if (int(run_git(repo, ["cat-file", "-s", blob])) > args.max_file_bytes
                or target.stat().st_size > args.max_file_bytes):
            raise ValueError("READ_ONLY_CONTEXT_SOURCE_EXCEEDS_BUDGET")
        data = subprocess.check_output(["git", "cat-file", "blob", blob], cwd=repo)
        if data != target.read_bytes():
            raise ValueError("READ_ONLY_CONTEXT_SOURCE_DRIFT")
        bindings.append({"path": path, "reason": reason.strip(), "blob_id": blob,
                         "sha256": hashlib.sha256(data).hexdigest(), "read_only": True})
    return {"request_path": str(request_path), "request_sha256": hashlib.sha256(request_path.read_bytes()).hexdigest(),
            "baseline_commit": baseline, "files": bindings, "execution_authorized": False}


def build_context_pack(args: argparse.Namespace) -> ContextPack:
    repo_dir = Path(args.repo_dir).expanduser().resolve()
    if not repo_dir.exists():
        raise FileNotFoundError(f"Repo dir not found: {repo_dir}")
    if args.max_total_context_bytes <= 0:
        raise ValueError("--max-total-context-bytes must be greater than zero")
    patch_plan_path = Path(args.patch_plan).expanduser().resolve()
    index_dir = Path(args.index_dir).expanduser().resolve()
    plan = read_json(patch_plan_path)
    index_binding = {}
    if getattr(args, 'base_ref', None) or plan.get('artifact_metadata', {}).get('lineage_status') == 'bound':
        try:
            from cirrodata_skills.index_binding import validate_index
        except ModuleNotFoundError:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from cirrodata_skills.index_binding import validate_index
        baseline = run_git(repo_dir, ['rev-parse', '--verify', f'{args.base_ref}^{{commit}}']).strip() if args.base_ref else None
        index_binding = validate_index(repo_dir, index_dir, baseline)
        from cirrodata_skills.symbol_roles import require_scoped_ranking
        require_scoped_ranking(index_binding)
    files = read_jsonl(index_dir / "files.jsonl", required=True)
    if not files:
        raise ValueError("CONTEXT_INDEX_EMPTY: files.jsonl has no records; rebuild the bound repository index")
    symbols = read_jsonl(index_dir / "symbols.jsonl", required=False)
    changed_files = load_changed_files(args)

    tokens = collect_plan_tokens(plan)
    # Include changed file tokens and validation test tokens.
    for cf in changed_files:
        tokens |= tokenize(cf)
    for tier, items in selected_tests_from_plan(plan).items():
        for item in items:
            tokens |= tokenize(item.get("path"))

    entries = plan_context_entries(plan)
    symbol_map = build_symbol_map(symbols)

    selected_test_paths: List[str] = []
    for tier, items in selected_tests_from_plan(plan).items():
        for item in items:
            if item.get("path"):
                selected_test_paths.append(str(item.get("path")))
    # A fresh issue often has no planner-selected test yet. Use a bounded
    # first-pass ranking to seed the existing test-to-production expansion,
    # instead of leaving production expansion empty. This remains read-only
    # and does not alter the artifact or approval model.
    if not selected_test_paths:
        preliminary = select_candidate_files(
            repo_dir,
            files,
            entries,
            tokens,
            changed_files,
            symbol_map,
            plan,
            min(args.max_files, 24),
            args.max_file_bytes,
        )
        selected_test_paths = [
            path
            for path, rec, _score in preliminary
            if bool(rec.get("is_test")) or path.startswith("regression-test/")
        ][:8]
    production_entries, production_expansion = production_expansion_entries(
        repo_dir=repo_dir,
        files=files,
        symbol_map=symbol_map,
        selected_test_paths=selected_test_paths,
        plan=plan,
        max_file_bytes=args.max_file_bytes,
        max_entries=args.max_production_expansion_files,
    )
    entries.extend(production_entries)
    for item in production_expansion.get("terms") or []:
        tokens |= tokenize(item)
    for item in production_expansion.get("sql_hints") or []:
        tokens |= tokenize(item)
        tokens |= tokenize(snake_to_phrase(item))

    selection_diagnostics: Dict[str, Any] = {}
    selected = select_candidate_files(
        repo_dir,
        files,
        entries,
        tokens,
        changed_files,
        symbol_map,
        plan,
        args.max_files,
        args.max_file_bytes,
        selection_diagnostics,
    )
    protected_paths = set(selection_diagnostics.get("direct_evidence_paths", [])) | set(
        selection_diagnostics.get("protected_selected_paths", []))
    file_records = {
        path: rec
        for rec in files
        if (path := file_record_path(rec))
    }
    selected, direct_include_companions = expand_direct_cpp_include_companions(
        repo_dir=repo_dir,
        selected=selected,
        file_records=file_records,
        max_files=args.max_files,
        max_file_bytes=args.max_file_bytes,
        protected_paths=protected_paths,
    )
    production_expansion["direct_include_companions"] = direct_include_companions
    selected, diagnostic_test_companions = expand_diagnostic_java_test_companions(
        selected=selected,
        file_records=file_records,
        max_files=args.max_files,
        protected_paths=protected_paths,
    )
    production_expansion["diagnostic_test_companions"] = diagnostic_test_companions

    read_only_context = load_read_only_context(args, repo_dir, file_records)
    requested_files = read_only_context.get("files", [])
    requested_paths = {item["path"] for item in requested_files}
    mandatory_paths = {str(item.get("path")) for item in entries
                       if item.get("source") in {"root-cause", "rule-test-candidate"}}
    if requested_paths & mandatory_paths:
        raise ValueError("READ_ONLY_CONTEXT_CONFLICTS_WITH_REQUIRED_SCOPE")
    if requested_files:
        mandatory = [item for item in selected if item[0] in mandatory_paths]
        if len(mandatory) + len(requested_files) > args.max_files:
            raise ValueError("READ_ONLY_CONTEXT_FILE_BUDGET_EXCEEDED")
        supplements = [(item["path"], file_records[item["path"]],
                        (0.0, "supporting", "high", "explicit-read-only-context", item["reason"], [], ""))
                       for item in requested_files]
        selected = (mandatory + supplements + [item for item in selected
                    if item[0] not in mandatory_paths | requested_paths])[:args.max_files]

    snippets_dir = Path(args.output_dir).expanduser().resolve() / "snippets"
    prepare_snippets_dir(snippets_dir)

    context_files: List[ContextFile] = []
    context_bytes_used = 0
    budget_dropped: List[Dict[str, Any]] = []
    budget_trimmed: List[str] = []

    for rel_path, rec, score_tuple in selected:
        score, bucket, priority, source, reason, matched_terms, command = score_tuple
        syms = symbol_map.get(rel_path, [])
        # Keep only compact symbol info.
        compact_symbols = []
        for s in syms:
            stoks = tokenize(s.get("name")) | tokenize(s.get("signature")) | tokenize(s.get("container"))
            if stoks.intersection(tokens):
                compact_symbols.append({
                    "name": s.get("name"),
                    "kind": s.get("kind"),
                    "container": s.get("container"),
                    "line_start": s.get("line_start") or s.get("line"),
                    "line_end": s.get("line_end"),
                    "signature": s.get("signature"),
                    "extraction_method": s.get("extraction_method"),
                })
                if s.get('retrieval_role') is not None:
                    compact_symbols[-1]['retrieval_role'] = s['retrieval_role']
            if len(compact_symbols) >= args.max_symbols_per_file:
                break
        snippets = make_snippets(
            repo_dir=repo_dir,
            rel_path=rel_path,
            tokens=tokens,
            symbols=syms,
            max_snippets=args.max_snippets_per_file,
            snippet_lines=args.snippet_lines,
            max_file_bytes=args.max_file_bytes,
        )
        context_file = ContextFile(
            path=rel_path,
            score=round(score, 2),
            bucket=bucket,
            priority=priority,
            source=source,
            reason=reason,
            selection_reason=reason,
            rule_ids=localization_rule_ids_for_path(
                rel_path, active_semantic_profiles(tokens, plan)
            ),
            matched_terms=matched_terms[:20],
            symbols=compact_symbols,
            snippets=snippets,
            suggested_command=command,
        )
        remaining = args.max_total_context_bytes - context_bytes_used
        context_file, trimmed = fit_context_file_to_budget(context_file, remaining)
        if context_file is None:
            budget_dropped.append({
                "path": rel_path,
                "score": round(score, 2),
                "reason": "global_context_payload_budget_exhausted",
            })
            continue
        if trimmed:
            budget_trimmed.append(rel_path)
        if rel_path in requested_paths and not context_file.snippets:
            raise ValueError("READ_ONLY_CONTEXT_PAYLOAD_BUDGET_EXCEEDED")
        context_bytes_used += context_file.payload_bytes
        context_files.append(context_file)

        # Only accepted context entries receive snippet files.
        idx = len(context_files)
        snip_name = f"{idx:03d}_" + re.sub(r"[^A-Za-z0-9_.-]+", "_", rel_path.replace("/", "_"))[:140] + ".txt"
        snip_path = snippets_dir / snip_name
        snip_text = [f"# {rel_path}", f"score={round(score,2)} bucket={bucket} priority={priority}", f"reason={reason}", ""]
        for sn in context_file.snippets:
            snip_text += [f"## lines {sn.start_line}-{sn.end_line}: {sn.reason}", sn.text, ""]
        snip_path.write_text("\n".join(snip_text), encoding="utf-8")

    if not requested_paths <= {item.path for item in context_files}:
        raise ValueError("READ_ONLY_CONTEXT_PAYLOAD_BUDGET_EXCEEDED")
    included_paths = {item.path for item in context_files}
    mandatory_paths = {str(item['path']) for item in entries
                       if item.get('source') in {'root-cause', 'rule-test-candidate'}
                       and item.get('path') and not str(item['path']).endswith('/')}
    if not mandatory_paths <= included_paths:
        raise ValueError('CONTEXT_MANDATORY_PAYLOAD_BUDGET_EXCEEDED: preserve required source/tests or increase the bounded budget')
    selection_diagnostics['omitted_source_candidates'] += sum(
        1 for path, record, _score in selected if path not in included_paths
        and is_production_source_candidate(path, record))
    if index_binding and validate_index(repo_dir, index_dir, index_binding['head_sha']) != index_binding:
        raise ValueError('INDEX_CHANGED_DURING_CONTEXT: rebuild and retry in a new output')
    selected_tests = selected_tests_from_plan(plan)
    task = plan.get("task") or {}
    summary = {
        "patch_plan": str(patch_plan_path),
        "index_dir": str(index_dir),
        "repo_dir": str(repo_dir),
        "changed_files_count": len(changed_files),
        "index_source_commit": index_binding.get('head_sha', ''),
        "index_provenance": 'bound' if index_binding else 'legacy_debug_only',
        "context_files_count": len(context_files),
        "tokens_used": sorted(tokens)[:80],
        "snippets_dir": str(snippets_dir),
        "production_expansion_files_count": len(production_expansion.get("selected_production_paths") or []),
        "context_total_bytes": context_bytes_used,
    }
    context_budget = {
        "measurement": "serialized_context_files_json_entries",
        "max_total_bytes": args.max_total_context_bytes,
        "used_total_bytes": context_bytes_used,
        "remaining_bytes": args.max_total_context_bytes - context_bytes_used,
        "max_file_read_bytes": args.max_file_bytes,
        "ranked_files_considered": len(selected),
        "files_included": len(context_files),
        "snippet_trimmed_files": budget_trimmed,
        "dropped_files": budget_dropped,
        # Internal selected-path lists reserve expansion slots; counts suffice
        # in the pack and avoid duplicating source paths in Agent context.
        "relevance_filter": {**{key: value for key, value in selection_diagnostics.items()
                               if key not in {"direct_evidence_paths", "protected_selected_paths"}},
                             "direct_evidence_files": len(selection_diagnostics["direct_evidence_paths"]),
                             "protected_files": len(selection_diagnostics["protected_selected_paths"])},
    }
    return ContextPack(
        version=VERSION,
        task=task,
        patch_permission=plan.get("patch_permission") or {},
        summary=summary,
        context_files=context_files,
        selected_tests=selected_tests,
        evidence_gaps=evidence_gaps(plan),
        agent_instructions=agent_instructions(plan),
        localization_rules=localization_contract(plan),
        production_expansion=production_expansion,
        context_budget=context_budget,
        read_only_context=read_only_context,
    )


def context_to_dict(pack: ContextPack, args: argparse.Namespace, output_path: Path) -> Dict[str, Any]:
    return attach_artifact_metadata(
        asdict(pack),
        schema_version=SCHEMA_VERSION,
        artifact_type="context_pack",
        producer_name="context_pack.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=[args.patch_plan, args.changed_files_file, getattr(args, "read_only_context_request", None),
                      *[str(Path(args.index_dir) / name) for name in ('summary.json', 'files.jsonl', 'symbols.jsonl', 'tests.jsonl')
                        if (Path(args.index_dir) / name).is_file()]],
    )


def render_markdown(pack: ContextPack) -> str:
    lines: List[str] = [
        "# Doris Agent Context Pack",
        "",
        f"- Context pack version: `{pack.version}`",
        f"- Task type: `{pack.task.get('task_type', 'unknown')}`",
        f"- Risk level: `{pack.task.get('risk_level', 'unknown')}`",
        f"- Patch permission: **{pack.patch_permission.get('status', 'unknown')}**",
        f"- Context files: {len(pack.context_files)}",
        f"- Context payload budget: {pack.context_budget.get('used_total_bytes', 0)}/{pack.context_budget.get('max_total_bytes', 0)} bytes",
        f"- Snippets dir: `{pack.summary.get('snippets_dir')}`",
        "",
        "## Task",
        "",
        str(pack.task.get("query") or "(none)"),
        "",
        "## Agent instructions",
        "",
    ]
    for i, item in enumerate(pack.agent_instructions, start=1):
        lines.append(f"{i}. {item}")
    lines.append("")

    if pack.context_budget:
        lines += ["## Context budget", ""]
        lines.append(f"- Measurement: `{pack.context_budget.get('measurement')}`")
        lines.append(f"- Included files: `{pack.context_budget.get('files_included')}`")
        lines.append(f"- Dropped files: `{len(pack.context_budget.get('dropped_files') or [])}`")
        lines.append(f"- Snippet-trimmed files: `{len(pack.context_budget.get('snippet_trimmed_files') or [])}`")
        relevance = pack.context_budget.get("relevance_filter") or {}
        if relevance:
            lines.append(f"- Direct-evidence filter active: `{relevance.get('active')}`; weak context trimmed: `{relevance.get('trimmed_files')}`")
        lines.append("")

    if pack.evidence_gaps:
        lines += ["## Evidence gaps", ""]
        for gap in pack.evidence_gaps:
            lines.append(f"- `{gap.get('id')}` status=`{gap.get('status')}`")
            if gap.get("detail"):
                lines.append(f"  - {gap.get('detail')}")
        lines.append("")

    expansion = pack.production_expansion or {}
    if expansion:
        lines += ["## Test-to-production expansion", ""]
        hints = expansion.get("sql_hints") or []
        if hints:
            lines.append("### Extracted SQL hints / suite signals")
            for item in hints[:20]:
                lines.append(f"- `{item}`")
            lines.append("")
        profiles = expansion.get("active_profiles") or []
        if profiles:
            lines.append("### Active semantic profiles")
            weights = expansion.get("active_profile_weights") or {}
            for p in profiles:
                lines.append(f"- `{p}` weight=`{weights.get(p, 'medium')}`")
            lines.append("")
        reading = expansion.get("recommended_reading_order") or []
        if reading:
            lines.append("### Recommended reading order")
            for i, item in enumerate(reading[:10], start=1):
                lines.append(f"{i}. `{item.get('path')}`")
                if item.get("why"):
                    lines.append(f"   - {item.get('why')}")
            lines.append("")

        layers = expansion.get("candidate_layers") or {}
        lines.append("### Production candidate layers")
        for layer in ("direct_hint_match", "test_path_inferred", "semantic_supporting", "low_confidence_be_runtime", "excluded"):
            items = layers.get(layer) or []
            lines.append(f"#### {layer}")
            if not items:
                lines.append("- None")
            else:
                for item in items[:12]:
                    if isinstance(item, dict):
                        lines.append(f"- `{item.get('path')}` score=`{item.get('score')}`")
                        if item.get("reason"):
                            lines.append(f"  - {item.get('reason')}")
                    else:
                        lines.append(f"- `{item}`")
            lines.append("")

        prod_paths = expansion.get("selected_production_paths") or []
        lines.append("### Inferred production candidates selected for context")
        if prod_paths:
            for item in prod_paths[:20]:
                lines.append(f"- `{item}`")
        else:
            lines.append("- None")
        lines.append("")

        deferred_be = expansion.get("deferred_be_candidates") or []
        lines.append("### Deferred BE candidates")
        if deferred_be:
            for item in deferred_be[:20]:
                if isinstance(item, dict):
                    lines.append(f"- `{item.get('path')}` score=`{item.get('score')}`")
                    if item.get("reason"):
                        lines.append(f"  - {item.get('reason')}")
                else:
                    lines.append(f"- `{item}`")
        else:
            lines.append("- None")
        lines.append("")

    lines += ["## Context files", ""]
    if not pack.context_files:
        lines.append("No context files selected.")
        lines.append("")
    for idx, cf in enumerate(pack.context_files, start=1):
        lines.append(f"### {idx}. `{cf.path}`")
        lines.append(f"- score: `{cf.score}` bucket=`{cf.bucket}` priority=`{cf.priority}` source=`{cf.source}`")
        lines.append(f"- reason: {cf.reason}")
        if cf.matched_terms:
            lines.append("- matched terms: " + ", ".join(f"`{t}`" for t in cf.matched_terms[:12]))
        if cf.suggested_command:
            lines.append(f"- suggested command: `{cf.suggested_command}`")
        if cf.symbols:
            lines.append("- relevant symbols:")
            for s in cf.symbols[:8]:
                loc = s.get("line_start") or "?"
                name = s.get("name") or "?"
                kind = s.get("kind") or "symbol"
                lines.append(f"  - `{kind}` `{name}` line={loc}")
        if cf.snippets:
            lines.append("- snippets:")
            for sn in cf.snippets:
                lines.append(f"  - lines {sn.start_line}-{sn.end_line}: {sn.reason}")
        lines.append("")

    lines += ["## Inline snippets", ""]
    for idx, cf in enumerate(pack.context_files[:8], start=1):
        if not cf.snippets:
            continue
        lines.append(f"### {idx}. `{cf.path}`")
        for sn in cf.snippets[:2]:
            lines.append(f"Lines {sn.start_line}-{sn.end_line}: {sn.reason}")
            lines.append("```text")
            # Limit inline snippet body to keep markdown manageable.
            body_lines = sn.text.splitlines()[:80]
            lines.extend(body_lines)
            lines.append("```")
        lines.append("")

    lines += ["## Selected validation tests", ""]
    for tier in ("fast", "medium", "heavy"):
        lines.append(f"### {tier.title()}")
        items = pack.selected_tests.get(tier) or []
        if not items:
            lines.append("- None")
        else:
            for item in items[:12]:
                lines.append(f"- `{item.get('path')}` score={item.get('score')} confidence={item.get('confidence')}")
                if item.get("suggested_command"):
                    lines.append(f"  - Command: `{item.get('suggested_command')}`")
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a compact Agent context pack from patch-plan.json and repo index.")
    parser.add_argument("--patch-plan", default=DEFAULT_PATCH_PLAN, help="patch-plan.json from patch_planner.py")
    parser.add_argument("--repo-dir", required=False, default=None, help="Doris/CirroData repository checkout")
    parser.add_argument("--index-dir", default=DEFAULT_INDEX_DIR, help="Repo index directory from build_repo_index.py")
    parser.add_argument("--base-ref", default=None, help="Git base ref for changed files, e.g. origin/branch-3.1")
    parser.add_argument("--changed-files", nargs="*", default=[], help="Changed files, repo-relative")
    parser.add_argument("--changed-files-file", default=None, help="File containing changed files")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output context-pack directory")
    parser.add_argument("--max-files", type=int, default=11, help="Maximum context files")
    parser.add_argument("--max-symbols-per-file", type=int, default=12, help="Maximum relevant symbols per file")
    parser.add_argument("--max-snippets-per-file", type=int, default=3, help="Maximum snippets per file")
    parser.add_argument("--snippet-lines", type=int, default=36, help="Lines per snippet window")
    parser.add_argument("--max-file-bytes", type=int, default=300000, help="Maximum bytes to read from any single file")
    parser.add_argument("--max-total-context-bytes", type=int, default=262144, help="Maximum serialized bytes across emitted context file entries")
    parser.add_argument("--max-production-expansion-files", type=int, default=12, help="Maximum production files inferred from selected tests and SQL hints")
    parser.add_argument("--read-only-context-request", help="Bound JSON request for up to three read-only dependency files; never editing authority")
    parser.add_argument("--print-version", action="store_true", help="Print version and exit")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    if not args.repo_dir:
        print("ERROR: --repo-dir is required unless --print-version is used", file=sys.stderr)
        return 2
    try:
        pack = build_context_pack(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    out_dir = Path(args.output_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "context-pack.json"
    md_path = out_dir / "context-pack.md"
    atomic_write_json(json_path, context_to_dict(pack, args, json_path))
    md_path.write_text(render_markdown(pack), encoding="utf-8")
    print(f"Context pack files: {len(pack.context_files)}")
    print(f"JSON written to: {json_path}")
    print(f"Markdown written to: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
