#!/usr/bin/env python3
"""
Generate a conservative patch plan for Doris/CirroData repo-level coding tasks.

This script is the bridge between PR checking and automated patching:
- It consumes query / changed files / dynamic test plan / test execution report.
- It classifies the task and evidence state.
- It produces an investigation-first patch plan.
- It never modifies source code.

The key safety rule is simple: database-kernel patches are allowed only when
root-cause evidence is sufficient. Wrong-result, crash, and performance tasks
usually start in investigation_only mode.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
    from scripts.localization_rules import load as load_rule_map
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore
    from localization_rules import load as load_rule_map  # type: ignore

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None

VERSION = "2026-10-27-v1.26-reviewed-semantic-families"
SCHEMA_VERSION = "cirrodata.patch-plan/v1"
DEFAULT_RUN_DIR = ".skill-runs"
DEFAULT_INDEX_DIR = ".generated/repo-index"
DEFAULT_OUTPUT_JSON = ".skill-runs/patch-plan.json"
DEFAULT_OUTPUT_MD = ".skill-runs/patch-plan.md"
LOCALIZATION_RULES = Path(__file__).resolve().parents[1] / "knowledge-map" / "localization-rules.yaml"

BUGFIX_WORDS = {
    "fix", "bug", "wrong", "incorrect", "error", "failure", "failed", "fails",
    "unknown column", "regression",
    "修复", "错误", "结果错误", "不正确", "失败", "问题", "缺陷",
}
WRONG_RESULT_WORDS = {
    "wrong result", "incorrect result", "result mismatch", "query result", "count distinct",
    "returns sql null", "return sql null", "instead of null", "instead of sql null", "instead of json",
    "结果错误", "查询结果", "结果不正确", "结果不一致", "错结果",
}
CRASH_WORDS = {
    "crash", "segfault", "segmentation fault", "core dumped", "sigsegv", "abort",
    "崩溃", "core", "宕机", "段错误",
}
PERF_WORDS = {
    "slow", "performance", "profile", "benchmark", "latency", "qps", "throughput",
    "性能", "慢", "耗时", "profile",
}
FEATURE_WORDS = {
    "add", "support", "implement", "feature", "新增", "支持", "实现", "功能",
}
DOC_WORDS = {"doc", "docs", "document", "readme", "文档"}

MODULE_PATH_RULES: List[Tuple[str, str]] = [
    ("fe/fe-core/src/main/java/org/apache/doris/cloud/backup/", "BackupRestore"),
    ("fe/fe-core/src/main/java/org/apache/doris/backup/", "BackupRestore"),
    ("fe/fe-core/src/main/java/org/apache/doris/nereids/", "Nereids"),
    ("fe/fe-core/src/main/java/org/apache/doris/analysis/", "SQLAnalysis"),
    ("fe/fe-core/src/main/java/org/apache/doris/alter/", "SchemaChange"),
    ("fe/fe-core/src/main/java/org/apache/doris/catalog/", "Catalog"),
    ("fe/fe-core/src/main/java/org/apache/doris/load/", "Load"),
    ("fe/", "FE"),
    ("be/src/vec/", "BEVectorizedFunctions"),
    ("be/src/pipeline/", "BEPipeline"),
    ("be/src/exec/", "BEExecution"),
    ("be/src/runtime/", "BERuntime"),
    ("be/src/olap/", "StorageEngine"),
    ("be/", "BE"),
    ("cloud/", "Cloud"),
    ("gensrc/", "Gensrc"),
    ("regression-test/", "RegressionTest"),
    ("docs/", "Docs"),
]

QUERY_MODULE_HINTS: Dict[str, List[str]] = {
    "SchemaChange": ["alter table", "modify column", "schema change"],
    "Nereids": ["nereids", "optimizer", "rewrite", "plan", "cascades", "memo"],
    "SQLAnalysis": [
        "analyze", "analyzer", "analysis", "bind", "binder", "column", "qualifier",
        "cte", "view", "star", "sql",
    ],
    "SQLCorrectness": ["wrong", "result", "query", "count", "distinct", "aggregate", "join", "null"],
    "BEExecution": ["be", "execution", "pipeline", "runtime", "exchange"],
    "BEVectorizedFunctions": [
        "vectorized", "split_by_string", "functionsplitbystring", "json_extract",
        "json function", "scalar function",
    ],
    "StorageEngine": ["storage", "tablet", "rowset", "segment", "compaction"],
    "Load": [
        "load", "stream", "routine", "broker", "insert", "infile",
        "local_infile", "导入", "加载",
    ],
    "Catalog": ["catalog", "metadata", "schema", "partition"],
    "Auth": ["auth", "privilege", "grant", "role", "user"],
    "Cloud": ["cloud", "meta", "recycler"],
    "BackupRestore": ["backup", "restore", "snapshot", "reserve_replica", "reservereplica"],
}


@dataclass
class EvidenceItem:
    id: str
    status: str  # available, missing, weak, failed, passed, unknown
    detail: str
    source: str = ""


@dataclass
class RootCauseHypothesis:
    id: str
    layer: str
    confidence: str
    reason: str
    required_next_evidence: List[str] = field(default_factory=list)
    suggested_context: List[str] = field(default_factory=list)
    production_candidates: List[str] = field(default_factory=list)
    review_context: List[str] = field(default_factory=list)
    test_candidates: List[str] = field(default_factory=list)

    @classmethod
    def from_rule(cls, rule: Dict[str, Any]) -> "RootCauseHypothesis":
        hypothesis = rule["hypothesis"]
        production = [str(item["path"]) for item in rule.get("production_candidates") or []]
        tests = [str(item["path"]) for item in rule.get("test_candidates") or []]
        return cls(
            id=str(rule["id"]),
            layer=str(hypothesis["layer"]),
            confidence=str(hypothesis["confidence"]),
            reason=str(hypothesis["reason"]),
            required_next_evidence=list(hypothesis.get("required_next_evidence") or []),
            suggested_context=production + list(rule.get("review_context") or []) + tests,
            production_candidates=production,
            review_context=list(rule.get("review_context") or []),
            test_candidates=tests,
        )


@dataclass
class ContextItem:
    path: str
    reason: str
    priority: str = "medium"  # high, medium, low
    source: str = "heuristic"


@dataclass
class PatchPermission:
    status: str  # blocked, investigation_only, patch_allowed, human_required
    reason: str
    required_before_patch: List[str] = field(default_factory=list)
    required_after_patch: List[str] = field(default_factory=list)
    patch_phase: str = "pre_patch"
    human_review_required: bool = True


@dataclass
class PatchPlan:
    version: str
    task: Dict[str, Any]
    evidence: Dict[str, List[Dict[str, Any]]]
    candidate_root_causes: List[Dict[str, Any]]
    context_to_read: Dict[str, List[Dict[str, Any]]]
    recommended_actions: List[str]
    validation_plan: Dict[str, Any]
    patch_permission: Dict[str, Any]
    warnings: List[str] = field(default_factory=list)
    inputs: Dict[str, Any] = field(default_factory=dict)


def read_text(path: Optional[str]) -> str:
    if not path:
        return ""
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace")


def read_json(path: Optional[str]) -> Dict[str, Any]:
    """Read a JSON object from path.

    Missing files, empty files, non-JSON files, and non-object JSON all return {}.
    This is intentionally tolerant because patch_planner.py can accept either
    JSON reports or Markdown reports generated by earlier Makefile targets.
    """
    if not path:
        return {}
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def read_yaml(path: Path) -> Dict[str, Any]:
    if yaml is None or not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def read_data_file(path: Optional[str]) -> Dict[str, Any]:
    """Read JSON/YAML evidence-like files. Missing files return {}."""
    if not path:
        return {}
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return {}
    if p.suffix.lower() == ".json":
        try:
            data = json.loads(text)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    if yaml is not None:
        try:
            data = yaml.safe_load(text)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def nested_get(data: Dict[str, Any], paths: Sequence[Sequence[str]]) -> Any:
    """Return the first truthy value from a list of key paths."""
    for path in paths:
        cur: Any = data
        ok = True
        for key in path:
            if isinstance(cur, dict) and key in cur:
                cur = cur.get(key)
            else:
                ok = False
                break
        if ok and cur not in (None, "", [], {}):
            return cur
    return None



def evidence_root(evidence_data: Dict[str, Any]) -> Dict[str, Any]:
    if not evidence_data:
        return {}
    evidence = evidence_data.get("evidence") if isinstance(evidence_data.get("evidence"), dict) else evidence_data
    return evidence if isinstance(evidence, dict) else {}

def reproduction_status(evidence_data: Dict[str, Any]) -> str:
    """Return normalized reproduction.status from evidence.yaml, if present.

    Status is intentionally a hard safety gate for wrong-result bugs:
    - reproduced / imported_from_issue can support patching when required fields exist.
    - not_reproduced / pending_execution / environment_missing keep patching blocked.
    - missing status preserves compatibility with older manually-filled evidence files.
    """
    evidence = evidence_root(evidence_data)
    repro = evidence.get("reproduction")
    if isinstance(repro, dict):
        return str(repro.get("status") or "").strip().lower()
    return ""

def reproduction_comparison(evidence_data: Dict[str, Any]) -> str:
    evidence = evidence_root(evidence_data)
    repro = evidence.get("reproduction")
    if isinstance(repro, dict):
        return str(repro.get("result_comparison") or "").strip().lower()
    return ""

def reproduction_allows_patch(evidence_data: Dict[str, Any]) -> Tuple[bool, str, List[str]]:
    status = reproduction_status(evidence_data)
    comparison = reproduction_comparison(evidence_data)
    if not status:
        return True, "No reproduction.status provided; using legacy evidence gate.", []
    if status == "reproduced":
        if comparison and comparison not in {"nereids_on_differs_from_off", "wrong_result_reproduced", "differs"}:
            return False, f"reproduction.status is reproduced but result_comparison={comparison!r} does not prove a wrong-result difference.", ["reproduction.result_comparison"]
        return True, "Wrong-result reproduction is confirmed.", []
    if status == "imported_from_issue":
        return True, "Wrong-result evidence was imported from an external issue/CI source; human review remains required.", []
    if status == "not_reproduced":
        return False, "Current environment did not reproduce the wrong result; keep patching blocked.", ["reproduction.status=reproduced or imported_from_issue"]
    if status == "pending_execution":
        return False, "Evidence SQL was extracted but has not been executed yet.", ["execute evidence SQL and update reproduction.status"]
    if status == "environment_missing":
        return False, "Evidence execution failed or environment is incomplete; collect a valid reproduction or import issue/CI evidence.", ["working Doris execution environment or imported evidence"]
    if status in {"partial", "unknown"}:
        return False, f"Reproduction status is {status}; evidence is not strong enough for patching.", ["complete reproduction evidence"]
    return False, f"Unknown reproduction.status={status!r}; keep patching blocked.", ["valid reproduction.status"]

def evidence_has(evidence_data: Dict[str, Any], evidence_id: str) -> bool:
    """Generic evidence schema adapter for wrong-result, crash, and performance gates."""
    if not evidence_data:
        return False
    evidence = evidence_root(evidence_data)
    aliases: Dict[str, List[List[str]]] = {
        "minimal_reproduction_sql": [
            ["minimal_reproduction_sql"], ["reproduction_sql"], ["repro_sql"], ["sql", "reproduction"],
            ["wrong_result", "minimal_reproduction_sql"], ["wrong_result", "reproduction_sql"],
        ],
        "expected_result": [["expected_result"], ["expected"], ["result", "expected"], ["wrong_result", "expected_result"]],
        "actual_result": [["actual_result"], ["actual"], ["result", "actual"], ["wrong_result", "actual_result"]],
        "explain_nereids_on": [
            ["explain_nereids_on"], ["explain", "nereids_on"], ["explain", "enable_nereids_planner_true"],
            ["plans", "nereids_on"], ["wrong_result", "explain_nereids_on"],
        ],
        "explain_nereids_off": [
            ["explain_nereids_off"], ["explain", "nereids_off"], ["explain", "enable_nereids_planner_false"],
            ["plans", "nereids_off"], ["plans", "legacy"], ["wrong_result", "explain_nereids_off"],
        ],
        "crash_stack_or_sanitizer": [
            ["crash_stack_or_sanitizer"], ["asan_log"], ["tsan_log"], ["gdb_backtrace"],
            ["crash", "top_user_frame"], ["crash", "stack"],
        ],
        "profile_or_benchmark": [
            ["profile_or_benchmark"], ["profile"], ["benchmark"], ["performance", "profile"],
            ["performance", "baseline"], ["performance", "current"],
        ],
    }
    return bool(nested_get(evidence, aliases.get(evidence_id, [[evidence_id]])))


def evidence_schema_markdown() -> str:
    return """```yaml
# Generic evidence file schema. Fill only fields relevant to the task type.
evidence:
  minimal_reproduction_sql: |
    CREATE TABLE ...;
    INSERT INTO ...;
    SELECT count(distinct ...) FROM ...;
  expected_result: |
    ...
  actual_result: |
    ...
  explain:
    nereids_on: |
      EXPLAIN ... with enable_nereids_planner=true
    nereids_off: |
      EXPLAIN ... with enable_nereids_planner=false or legacy planner
  crash:
    top_user_frame: "be/src/...:123"
    stack: |
      ...
  performance:
    baseline: "..."
    current: "..."
    profile: |
      ...
```"""


def read_lines(path: Optional[str]) -> List[str]:
    if not path:
        return []
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return []
    return [line.strip() for line in p.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]


def unique(items: Iterable[Any]) -> List[Any]:
    seen: Set[str] = set()
    out: List[Any] = []
    for item in items:
        key = json.dumps(item, sort_keys=True, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def run_git(repo_dir: Optional[str], args: Sequence[str]) -> str:
    if not repo_dir:
        return ""
    proc = subprocess.run(
        ["git", *args], cwd=str(Path(repo_dir).expanduser().resolve()),
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        return ""
    return proc.stdout


def parse_changed_files_from_diff(diff_text: str) -> List[str]:
    files: List[str] = []
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                candidate = parts[3]
                files.append(candidate[2:] if candidate.startswith("b/") else candidate)
        elif line.startswith("+++ b/"):
            files.append(line[len("+++ b/"):].strip())
    return unique(files)


def load_changed_files(args: argparse.Namespace) -> Tuple[List[str], str]:
    changed: List[str] = []
    diff_text = read_text(args.diff_file)
    changed.extend(args.changed_files or [])
    changed.extend(read_lines(args.changed_files_file))
    if diff_text:
        changed.extend(parse_changed_files_from_diff(diff_text))
    if args.repo_dir and args.base_ref and not changed:
        changed_text = run_git(args.repo_dir, ["diff", "--name-only", f"{args.base_ref}...HEAD"])
        changed.extend([line.strip() for line in changed_text.splitlines() if line.strip()])
        if not diff_text:
            diff_text = run_git(args.repo_dir, ["diff", f"{args.base_ref}...HEAD"])
    if args.repo_dir and args.staged and not changed:
        changed_text = run_git(args.repo_dir, ["diff", "--cached", "--name-only"])
        changed.extend([line.strip() for line in changed_text.splitlines() if line.strip()])
        if not diff_text:
            diff_text = run_git(args.repo_dir, ["diff", "--cached"])
    return unique([p for p in changed if p]), diff_text


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def has_any(text: str, words: Iterable[str]) -> bool:
    lower = normalize_text(text)
    return any(str(w).lower() in lower for w in words)


def tokenize(text: str) -> Set[str]:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text or "")
    text = text.replace("-", "_").replace("/", "_")
    raw = re.split(r"[^A-Za-z0-9_\u4e00-\u9fff]+", text)
    out: Set[str] = set()
    for token in raw:
        if not token:
            continue
        token = token.lower()
        if len(token) >= 2:
            out.add(token)
        for part in token.split("_"):
            if len(part) >= 2:
                out.add(part)
    cn = {
        "查询": "query",
        "结果": "result",
        "错误": "wrong",
        "聚合": "aggregate",
        "执行": "execution",
        "存储": "storage",
        "导入": "load",
        "加载": "load",
        "连接": "connection",
        "断开": "disconnect",
        "分区": "partition",
    }
    for k, v in cn.items():
        if k in text:
            out.add(v)
    return out


def infer_task_type(query: str, diff_text: str, changed_files: List[str], test_exec: Dict[str, Any]) -> Tuple[str, List[str]]:
    blob = "\n".join([query or "", diff_text or "", "\n".join(changed_files)])
    reasons: List[str] = []
    failure_types = ((test_exec.get("summary") or {}).get("failure_types") or {}) if test_exec else {}
    return_mismatch = bool(re.search(r"\breturns?\b[^\n]{0,160}\binstead of\b", blob, re.IGNORECASE))
    null_contract_mismatch = bool(re.search(
        r"\breturns?\b[^\n]{0,80}\bnon[- ]?null\b[^\n]{0,160}"
        r"\b(?:when|while)\b[^\n]{0,160}\bnull\b",
        blob,
        re.IGNORECASE,
    ))
    if has_any(blob, WRONG_RESULT_WORDS) or return_mismatch or null_contract_mismatch:
        reasons.append("query mentions wrong-result / result mismatch")
        return "wrong_result_bugfix", reasons
    if has_any(blob, CRASH_WORDS) or any(k in failure_types for k in ("segmentation_fault", "asan_error", "tsan_error")):
        reasons.append("crash/sanitizer signal detected")
        return "crash_or_memory_bugfix", reasons
    if has_any(blob, PERF_WORDS):
        reasons.append("performance/profile keywords detected")
        return "performance_regression", reasons
    if has_any(blob, BUGFIX_WORDS):
        reasons.append("bugfix keywords detected")
        return "bugfix", reasons
    if has_any(blob, FEATURE_WORDS):
        reasons.append("feature keywords detected")
        return "feature_development", reasons
    if has_any(blob, DOC_WORDS) or any(p.startswith("docs/") for p in changed_files):
        reasons.append("documentation keywords or docs path detected")
        return "documentation", reasons
    reasons.append("default classification")
    return "general_change", reasons


def infer_modules(query: str, changed_files: List[str]) -> List[str]:
    mods: List[str] = []
    qtokens = tokenize(query)
    query_lower = normalize_text(query)
    mysql_local_load_signal = any(signal in query_lower for signal in (
        "load data local",
        "load data infile",
        "local load",
        "local infile",
        "local_infile",
        "mysql load",
        "mysql local",
    ))
    named_function_value_signal = (
        not mysql_local_load_signal
        and bool(re.search(r"\b[a-z][a-z0-9]*_[a-z][a-z0-9_]*\b", query_lower))
        and bool(qtokens.intersection({"return", "returns", "result", "null", "nullable", "value"}))
        and not qtokens.intersection({
            "analyze", "analyzer", "analysis", "bind", "binder", "qualifier",
            "cte", "view", "star", "rewrite", "plan",
        })
    )
    for module, hints in QUERY_MODULE_HINTS.items():
        if qtokens.intersection(set(hints)):
            mods.append(module)
    if named_function_value_signal:
        mods.extend(["BEExecution", "BEVectorizedFunctions"])
    if mysql_local_load_signal:
        mods.extend(["Load", "FE"])
    for path in changed_files:
        for prefix, module in MODULE_PATH_RULES:
            if path.startswith(prefix):
                mods.append(module)
    mods = unique(mods)
    schema_change_signal = any(signal in query_lower for signal in (
        "alter table", "modify column", "schema change",
    ))
    if schema_change_signal:
        mods.append("SchemaChange")
        mods = [module for module in unique(mods) if module not in {
            "SQLAnalysis", "SQLCorrectness", "Nereids", "BEExecution",
        }]
    view_analysis_signal = (
        "SQLAnalysis" in mods
        and "view" in qtokens
        and qtokens.intersection({"cte", "qualifier", "column", "star"})
    )
    if view_analysis_signal:
        mods = [module for module in mods if module != "BEExecution"]
        if not qtokens.intersection({"wrong", "result", "incorrect", "correctness"}):
            mods = [module for module in mods if module != "SQLCorrectness"]
    if mysql_local_load_signal and not qtokens.intersection({
        "analyze", "analyzer", "analysis", "bind", "binder", "column",
        "qualifier", "cte", "view", "star",
    }):
        # Camel-case tokenization expands MySQL to my_sql. The resulting generic
        # "sql" token must not route LOCAL INFILE transport failures into the
        # SQL analyzer merely because the protocol name contains "SQL".
        mods = [module for module in mods if module not in {"SQLAnalysis", "SQLCorrectness"}]
    function_value_semantics = (
        not mysql_local_load_signal
        and "BEVectorizedFunctions" in mods
        and bool(qtokens.intersection({"return", "returns", "result", "null", "nullable", "value"}))
        and not qtokens.intersection({
            "analyze", "analyzer", "analysis", "bind", "binder", "qualifier",
            "cte", "view", "star", "rewrite", "plan",
        })
    )
    if function_value_semantics:
        # SQL names the observable contract here; it is not evidence that the
        # defect belongs to FE parsing/name resolution, catalog metadata, or
        # ingestion merely because the reproduction mentions a column/table.
        mods = [module for module in mods if module not in {"SQLAnalysis", "Catalog", "Load"}]
    return mods


def load_pr_check_data(path: Optional[str]) -> Dict[str, Any]:
    data = read_json(path)
    if data:
        return data
    text = read_text(path)
    return {"markdown": text} if text else {}


def selected_tests_from_pr_check(pr_data: Dict[str, Any]) -> Dict[str, Any]:
    if not pr_data:
        return {}
    if isinstance(pr_data.get("dynamic_test_plan"), dict):
        return pr_data["dynamic_test_plan"]
    sections = pr_data.get("suggested_pr_sections") or {}
    tests = sections.get("tests") if isinstance(sections, dict) else {}
    if isinstance(tests, dict):
        dyn = tests.get("dynamic_selected_tests")
        if dyn:
            return {"available": True, "selected_tests": dyn}
    return {}


def build_evidence(
    task_type: str,
    query: str,
    changed_files: List[str],
    route_data: Dict[str, Any],
    pr_data: Dict[str, Any],
    selected_tests: Dict[str, Any],
    test_exec: Dict[str, Any],
    pr_desc_text: str,
    issue_text: str,
    evidence_data: Dict[str, Any],
) -> Tuple[List[EvidenceItem], List[EvidenceItem]]:
    available: List[EvidenceItem] = []
    missing: List[EvidenceItem] = []

    if query.strip() or issue_text.strip():
        available.append(EvidenceItem("task_description", "available", "Task description or issue text is available.", "query/issue"))
    else:
        missing.append(EvidenceItem("task_description", "missing", "No task description or issue text was provided."))

    if evidence_data:
        available.append(EvidenceItem("evidence_file", "available", "Structured evidence file is available.", "evidence-file"))
        repro_status = reproduction_status(evidence_data)
        if repro_status:
            cmp = reproduction_comparison(evidence_data)
            detail = f"reproduction.status={repro_status}" + (f", result_comparison={cmp}" if cmp else "")
            status_kind = "available" if repro_status in {"reproduced", "imported_from_issue"} else "weak"
            available.append(EvidenceItem("reproduction_status", status_kind, detail, "evidence-file"))

    if changed_files:
        available.append(EvidenceItem("changed_files", "available", f"{len(changed_files)} changed file(s) available.", "git/diff"))
    else:
        missing.append(EvidenceItem("changed_files", "missing", "No changed files were provided. Planning will be conservative."))

    if route_data:
        available.append(EvidenceItem("route_or_pr_check", "available", "Route or PR check data is available.", "route/pr_check"))
    elif pr_data:
        available.append(EvidenceItem("pr_check", "available", "PR check report is available.", "pr_check"))
    else:
        missing.append(EvidenceItem("route_or_pr_check", "missing", "No route/pr-check JSON was provided."))

    dyn = selected_tests or selected_tests_from_pr_check(pr_data)
    if dyn and (dyn.get("selected_tests") or dyn.get("available")):
        selected = dyn.get("selected_tests") or {}
        count = sum(len(selected.get(t) or []) for t in ("fast", "medium", "heavy")) if isinstance(selected, dict) else 0
        available.append(EvidenceItem("selected_tests", "available", f"Dynamic selected tests available; candidates={count}.", "select_tests/pr_check"))
    else:
        missing.append(EvidenceItem("selected_tests", "missing", "No dynamic selected-tests plan was provided."))

    if test_exec:
        summary = test_exec.get("summary") or {}
        status = str(summary.get("status") or "unknown")
        total = summary.get("total_executed", 0)
        if status == "passed":
            available.append(EvidenceItem("test_execution", "passed", f"Selected tests executed and passed; total_executed={total}.", "run_selected_tests"))
        elif status == "dry_run":
            available.append(EvidenceItem("test_execution", "weak", "Test runner was executed in dry-run mode only.", "run_selected_tests"))
        else:
            available.append(EvidenceItem("test_execution", "failed", f"Selected test execution status={status}; total_executed={total}.", "run_selected_tests"))
    else:
        missing.append(EvidenceItem("test_execution", "missing", "No test-execution-report.json was provided."))

    if pr_desc_text.strip():
        available.append(EvidenceItem("pr_description", "available", "PR description text is available.", "pr-description"))

    if task_type == "wrong_result_bugfix":
        all_text = "\n".join([query, issue_text, pr_desc_text])
        required = [
            ("minimal_reproduction_sql", ["create table", "insert", "select"], "Minimal reproduction SQL is required."),
            ("expected_result", ["expected", "expect", "期望", "正确结果"], "Expected result must be stated."),
            ("actual_result", ["actual", "实际", "错误结果"], "Actual wrong result must be stated."),
            ("explain_nereids_on", ["explain", "nereids on", "enable_nereids_planner=true"], "EXPLAIN with Nereids enabled is required."),
            ("explain_nereids_off", ["nereids off", "enable_nereids_planner=false", "legacy planner"], "Result/plan comparison with Nereids disabled is required."),
        ]
        lower = all_text.lower()
        for eid, hints, detail in required:
            if evidence_has(evidence_data, eid):
                available.append(EvidenceItem(eid, "available", f"{eid} provided by structured evidence file.", "evidence-file"))
            elif any(h.lower() in lower for h in hints):
                available.append(EvidenceItem(eid, "available", f"{eid} appears in provided text.", "query/issue/pr-description"))
            else:
                missing.append(EvidenceItem(eid, "missing", detail))

    if task_type == "crash_or_memory_bugfix":
        summary = (test_exec.get("summary") or {}) if test_exec else {}
        failure_types = summary.get("failure_types") or {}
        if evidence_has(evidence_data, "crash_stack_or_sanitizer"):
            available.append(EvidenceItem("crash_signal", "available", "Crash/sanitizer evidence provided by structured evidence file.", "evidence-file"))
        elif any(k in failure_types for k in ("segmentation_fault", "asan_error", "tsan_error")):
            available.append(EvidenceItem("crash_signal", "available", f"Crash/sanitizer failure type(s): {', '.join(failure_types.keys())}.", "test-execution"))
        else:
            missing.append(EvidenceItem("crash_stack_or_sanitizer", "missing", "Crash tasks require sanitizer log, core stack, or top user frame."))

    if task_type == "performance_regression":
        text = "\n".join([query, issue_text, pr_desc_text]).lower()
        if evidence_has(evidence_data, "profile_or_benchmark"):
            available.append(EvidenceItem("profile_or_benchmark", "available", "Profile/benchmark evidence provided by structured evidence file.", "evidence-file"))
        elif "profile" in text or "benchmark" in text:
            available.append(EvidenceItem("profile_or_benchmark", "available", "Profile/benchmark evidence appears in provided text.", "query/issue"))
        else:
            missing.append(EvidenceItem("profile_or_benchmark", "missing", "Performance tasks require profile or benchmark baseline/current comparison."))

    return available, missing


def selected_tests_counts(plan: Dict[str, Any]) -> Dict[str, int]:
    selected = plan.get("selected_tests") or {}
    if not isinstance(selected, dict):
        return {"fast": 0, "medium": 0, "heavy": 0}
    return {tier: len(selected.get(tier) or []) for tier in ("fast", "medium", "heavy")}


def normalize_target_branch(base_ref: Optional[str]) -> str:
    """Normalize refs such as origin/branch-3.1 to the declarative branch id."""
    if not base_ref:
        return "branch-3.1"
    normalized = str(base_ref).strip().removesuffix("...").removesuffix("..")
    return normalized.rsplit("/", 1)[-1]


def matching_semantic_rules(payload: Dict[str, Any], task_type: str, modules: List[str], query_text: str,
                            semantic_sql: str | None = None) -> List[Dict[str, Any]]:
    """Shared semantic match, without conferring any branch or file authority."""
    rules = payload.get('rules')
    if not isinstance(rules, list):
        raise ValueError(f'invalid localization rule map: {LOCALIZATION_RULES}')
    query_lower = query_text.lower()
    module_set = set(modules)
    matches = []
    features = None
    for rule in sorted(rules, key=lambda item: int(item.get('priority', 0)), reverse=True):
        match = rule.get('match') if isinstance(rule, dict) else {}
        if not isinstance(match, dict) or not isinstance(rule.get('hypothesis'), dict):
            continue
        if match.get('task_types') and task_type not in match['task_types']:
            continue
        if not set(match.get('modules_all') or []).issubset(module_set):
            continue
        if match.get('modules_any') and not set(match['modules_any']).intersection(module_set):
            continue
        if any(str(word).lower() not in query_lower for word in match.get('keywords_all') or []):
            continue
        if match.get('keywords_any') and not any(str(word).lower() in query_lower for word in match['keywords_any']):
            continue
        if any(not any(str(word).lower() in query_lower for word in group)
               for group in match.get('text_groups_all', [])):
            continue
        if match.get('sql_functions_any') or match.get('sql_operations_all'):
            if features is None:
                if str(Path(__file__).resolve().parents[1]) not in sys.path:
                    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
                from cirrodata_skills.sql_problem_features import project_problem
                policy = yaml.safe_load((Path(__file__).resolve().parents[1] / 'knowledge-map/investigation-semantics.yaml').read_text())
                features = project_problem(query_text, policy, [], sql_text=semantic_sql)
            if (match.get('sql_functions_any') and not set(match['sql_functions_any']) & set(features['function_calls'])):
                continue
            if not set(match.get('sql_operations_all', [])) <= {item['id'] for item in features['operations']}:
                continue
        if any(str(word).lower() in query_lower for word in (match.get('exclusions') or {}).get('keywords_any') or []):
            continue
        if str(match.get('planner_path') or 'either') == 'nereids' and any(
                word in query_lower for word in ('legacy planner', 'nereids off', 'disable nereids')):
            continue
        if any(item.get('when_sql_functions_any') for item in rule.get('test_candidates', [])):
            calls = set((features or {}).get('function_calls', []))
            rule = {**rule, 'test_candidates': [item for item in rule['test_candidates']
                    if not item.get('when_sql_functions_any') or calls & set(item['when_sql_functions_any'])]}
        matches.append(rule)
    return matches


def knowledge_map_root_cause(
    task_type: str,
    modules: List[str],
    query_text: str,
    target_branch: str = "branch-3.1",
    source_commit: str | None = None,
    semantic_sql: str | None = None,
) -> Optional[RootCauseHypothesis]:
    """Return the highest-priority declarative localization rule, if one matches."""
    if yaml is None:
        raise RuntimeError("PyYAML is required to load localization rules")
    payload = load_rule_map(LOCALIZATION_RULES, target_branch=target_branch, source_commit=source_commit)
    for rule in matching_semantic_rules(payload, task_type, modules, query_text, semantic_sql):
        if target_branch not in set(rule.get("applies_to_branches") or []):
            continue
        return RootCauseHypothesis.from_rule(rule)
    return None


def validation_plan_from_inputs(route_data: Dict[str, Any], selected_plan: Dict[str, Any], test_exec: Dict[str, Any]) -> Dict[str, Any]:
    selected = (selected_plan or {}).get("selected_tests") or {}
    plan: Dict[str, Any] = {
        "fast": selected.get("fast", []) if isinstance(selected, dict) else [],
        "medium": selected.get("medium", []) if isinstance(selected, dict) else [],
        "heavy": selected.get("heavy", []) if isinstance(selected, dict) else [],
        "knowledge_map_recommended_tests": [],
        "last_execution_summary": (test_exec.get("summary") or {}) if test_exec else {},
    }
    route = route_data.get("route") if "route" in route_data else route_data
    if isinstance(route, dict):
        plan["knowledge_map_recommended_tests"] = route.get("recommended_tests") or []
    return plan


class UnmappedPlanningAttempt(ValueError):
    def __init__(self, message: str, task_type: str):
        super().__init__(message)
        self.task_type = task_type


def build_root_causes(
    task_type: str,
    modules: List[str],
    evidence_available: List[EvidenceItem],
    evidence_missing: List[EvidenceItem],
    query_text: str = "",
    target_branch: str = "branch-3.1",
    source_commit: str | None = None,
    semantic_sql: str | None = None,
) -> List[RootCauseHypothesis]:
    """Build exactly one bounded hypothesis from the declarative rule map."""
    mapped = knowledge_map_root_cause(task_type, modules, query_text, target_branch, source_commit, semantic_sql)
    if mapped is None:
        payload = load_rule_map(LOCALIZATION_RULES, target_branch=target_branch, source_commit=source_commit)
        shared = matching_semantic_rules(payload, task_type, modules, query_text, semantic_sql)
        semantic = [rule['id'] for rule in shared if not rule.get('match', {}).get('fallback')]
        code = 'BRANCH_MAPPING_PENDING' if semantic else 'BRANCH_SEMANTICS_UNMATCHED'
        raise UnmappedPlanningAttempt(
            f"{code}: no authorized semantic mapping for branch {target_branch}; "
            f"shared semantic candidates={semantic}; exact baseline={source_commit or 'unspecified'}. "
            "Use read-only replay investigate and review this branch's mapping/source/test evidence; "
            "do not inherit another branch's editable paths or expand scope.", task_type
        )
    return [mapped]


def dedupe_context_items(items: List[ContextItem]) -> List[Dict[str, Any]]:
    """Dedupe context by path while preserving stronger priority and merged reasons/sources."""
    rank = {"high": 3, "medium": 2, "low": 1}
    merged: Dict[str, Dict[str, Any]] = {}
    for item in items:
        path = item.path.rstrip("/") + ("/" if item.path.endswith("/") else "")
        if path not in merged:
            merged[path] = {
                "path": item.path,
                "reason": item.reason,
                "priority": item.priority,
                "source": item.source,
                "reasons": [item.reason],
                "sources": [item.source],
            }
            continue
        cur = merged[path]
        if rank.get(item.priority, 0) > rank.get(str(cur.get("priority")), 0):
            cur["priority"] = item.priority
        if item.reason not in cur["reasons"]:
            cur["reasons"].append(item.reason)
        if item.source not in cur["sources"]:
            cur["sources"].append(item.source)
        cur["reason"] = " | ".join(cur["reasons"][:3])
        cur["source"] = "+".join(cur["sources"][:3])
    out = list(merged.values())
    for x in out:
        x.pop("reasons", None)
        x.pop("sources", None)
    out.sort(key=lambda x: (-rank.get(str(x.get("priority")), 0), str(x.get("path"))))
    return out


def build_context(modules: List[str], changed_files: List[str], root_causes: List[RootCauseHypothesis]) -> Dict[str, List[ContextItem]]:
    primary: List[ContextItem] = []
    supporting: List[ContextItem] = []
    tests: List[ContextItem] = []

    for p in changed_files:
        if "test" in p or p.startswith("regression-test/"):
            tests.append(ContextItem(p, "Changed test file.", "high", "changed-files"))
        else:
            primary.append(ContextItem(p, "Changed source file.", "high", "changed-files"))

    for rc in root_causes:
        for p in rc.production_candidates:
            primary.append(ContextItem(
                p,
                f"Declarative production candidate from {rc.id}.",
                "high" if rc.confidence == "medium" else "medium",
                "root-cause",
            ))
        for p in rc.review_context:
            supporting.append(ContextItem(
                p,
                f"Read-only declarative review context from {rc.id}.",
                "medium",
                "rule-review-context",
            ))
        for p in rc.test_candidates:
            tests.append(ContextItem(
                p,
                f"Executable declarative test candidate from {rc.id}.",
                "high",
                "rule-test-candidate",
            ))

    if "Nereids" in modules:
        primary.append(ContextItem("fe/fe-core/src/main/java/org/apache/doris/nereids/", "Nereids module inferred.", "high"))
        tests.append(ContextItem("regression-test/suites/", "SQL regression validation is required for optimizer/query correctness.", "high"))
    if "SQLCorrectness" in modules:
        tests.append(ContextItem("regression-test/suites/", "SQL correctness tasks require minimal SQL regression case.", "high"))
    if any(m in modules for m in ["BEExecution", "BEVectorizedFunctions", "BEPipeline"]):
        supporting.append(ContextItem("be/src/", "BE execution/vectorized module inferred.", "medium"))
        tests.append(ContextItem("be/test/", "Prefer fast BE unit tests before heavier regression.", "medium"))
    if "StorageEngine" in modules:
        primary.append(ContextItem("be/src/olap/", "Storage engine module inferred.", "high"))
        tests.append(ContextItem("be/test/olap/", "Storage changes require targeted unit tests.", "medium"))
    if "Load" in modules:
        primary.append(ContextItem(
            "fe/fe-core/src/main/java/org/apache/doris/load/",
            "FE load-ingestion module inferred.",
            "medium",
        ))
        tests.append(ContextItem(
            "fe/fe-core/src/test/java/org/apache/doris/load/",
            "Load-ingestion changes require targeted FE unit tests.",
            "medium",
        ))

    return {
        "primary": dedupe_context_items(primary)[:20],
        "supporting": dedupe_context_items(supporting)[:20],
        "tests": dedupe_context_items(tests)[:20],
    }


def build_recommended_actions(task_type: str, modules: List[str], evidence_missing: List[EvidenceItem], test_exec: Dict[str, Any]) -> List[str]:
    missing_ids = {e.id for e in evidence_missing}
    actions: List[str] = []
    if task_type == "wrong_result_bugfix":
        actions.extend([
            "Create or locate a minimal SQL reproduction before selecting a patch location.",
            "Compare results with Nereids enabled and disabled.",
            "Compare EXPLAIN plans and identify whether the wrong result is caused by FE planning or BE execution.",
            "Do not modify optimizer rules until the wrong plan shape is confirmed.",
            "Add a SQL regression case under regression-test/suites/ that fails before the fix and passes after it.",
        ])
    elif task_type == "crash_or_memory_bugfix":
        actions.extend([
            "Collect the top user-code stack frame from ASan/TSan/GDB before patching.",
            "Prefer a minimal unit test or reproduction command that triggers the crash.",
            "Inspect lifetime, ownership, cancellation, and thread-safety boundaries around the top frame.",
        ])
    elif task_type == "performance_regression":
        actions.extend([
            "Collect baseline and current query profile before changing code.",
            "Identify whether regression is caused by plan change, execution path, IO, or statistics.",
            "Add or update benchmark/profile evidence; do not rely on one-off wall-clock timing only.",
        ])
    elif "BackupRestore" in modules:
        actions.extend([
            "Trace restore properties from statement parsing through job construction and metadata replay.",
            "Verify replica allocation reconstruction separately from restore-job property persistence.",
            "Prefer targeted RestoreJob/CloudRestoreJob unit coverage plus the narrowest backup/restore regression.",
        ])
    elif task_type == "feature_development":
        actions.extend([
            "Write design notes for SQL semantics, compatibility, tests, and documentation before patching.",
            "Start with parser/analyzer/planner/execution impact analysis and identify required regression tests.",
        ])
    else:
        actions.append("Review changed files, selected tests, and risks before generating a patch.")

    summary = test_exec.get("summary") or {}
    if summary:
        if summary.get("failed") or summary.get("timeout") or summary.get("missing_command"):
            actions.append("Resolve the current selected-test execution failure before broadening the patch scope.")
        elif summary.get("status") == "passed":
            actions.append("Selected tests passed; use this as fast feedback but still validate required medium/regression tests for database correctness.")
    if "minimal_reproduction_sql" in missing_ids and task_type == "wrong_result_bugfix":
        actions.insert(0, "Block patching until a minimal reproduction SQL is captured.")
    return unique(actions)


def decide_patch_permission(task_type: str, evidence_available: List[EvidenceItem], evidence_missing: List[EvidenceItem], test_exec: Dict[str, Any], args: argparse.Namespace, evidence_data: Dict[str, Any]) -> PatchPermission:
    """Decide whether patching can start.

    v1.4 splits the gate into two phases:
    - pre_patch: used before any source edit exists. Missing changed_files / selected_tests
      are warnings or post-patch requirements, not blockers.
    - post_patch: used after an edit exists. Changed files and selected/test execution
      evidence are required again for review safety.
    """
    missing_ids = {e.id for e in evidence_missing}
    available_ids = {e.id for e in evidence_available}
    phase = getattr(args, "patch_phase", "pre_patch") or "pre_patch"
    post_patch_requirements = ["changed_files", "selected_tests", "test_execution"]
    test_summary = test_exec.get("summary") or {}
    failed_execution = bool(test_summary.get("failed") or test_summary.get("timeout") or test_summary.get("missing_command"))

    def perm(status: str, reason: str, before: Optional[List[str]] = None, after: Optional[List[str]] = None) -> PatchPermission:
        return PatchPermission(
            status=status,
            reason=reason,
            required_before_patch=before or [],
            required_after_patch=after or [],
            patch_phase=phase,
            human_review_required=True,
        )

    if args.force_investigation_only:
        return perm("investigation_only", "Forced by --force-investigation-only.")

    if phase == "post_patch":
        lacking_post = [x for x in ("changed_files", "selected_tests") if x in missing_ids]
        if lacking_post:
            return perm(
                "investigation_only",
                "Post-patch review requires changed-file and selected-test evidence.",
                lacking_post,
            )

    if task_type == "wrong_result_bugfix":
        repro_ok, repro_reason, repro_required = reproduction_allows_patch(evidence_data)
        if not repro_ok:
            return perm("investigation_only", repro_reason, repro_required)

        # Core behavioral evidence should exist before patching. Plan comparison is
        # still required, but imported issue/CI evidence may be enough to start a
        # constrained human-reviewed patch loop. Missing EXPLAIN evidence is carried
        # as a post-patch / validation requirement rather than causing a deadlock.
        core_required = ["minimal_reproduction_sql", "expected_result", "actual_result"]
        plan_required = ["explain_nereids_on", "explain_nereids_off"]
        lacking_core = [x for x in core_required if x not in available_ids]
        lacking_plan = [x for x in plan_required if x not in available_ids]
        if lacking_core:
            return perm(
                "investigation_only",
                "Wrong-result database bugs require reproduction SQL plus expected/actual result before patching.",
                lacking_core,
            )
        after = unique(lacking_plan + ([x for x in post_patch_requirements if x in missing_ids] if phase == "pre_patch" else []))
        return perm(
            "patch_allowed",
            repro_reason + " Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.",
            [],
            after,
        )

    if task_type == "crash_or_memory_bugfix":
        if "crash_signal" not in available_ids:
            return perm("investigation_only", "Crash/memory bug lacks sanitizer/core stack evidence.", ["crash_stack_or_sanitizer"])
        after = [x for x in post_patch_requirements if x in missing_ids] if phase == "pre_patch" else []
        return perm("patch_allowed", "Crash evidence is available; a constrained patch can be attempted with strict validation.", [], after)

    if task_type == "performance_regression":
        if "profile_or_benchmark" not in available_ids:
            return perm("investigation_only", "Performance regression lacks profile or benchmark comparison.", ["profile_or_benchmark"])
        return perm("human_required", "Performance patches require human review even when profile evidence is present.", [], [x for x in post_patch_requirements if x in missing_ids])

    if failed_execution and args.block_on_failed_selected_tests:
        return perm("blocked", "Selected test execution currently fails; fix or classify the failure before automated patching.", ["passing_fast_selected_tests"])

    if task_type in {"feature_development"}:
        return perm("human_required", "Feature development requires design/compatibility review before automated patching.", ["design_or_impact_notes"])

    repro_status = reproduction_status(evidence_data)
    if phase == "pre_patch" and repro_status in {"reproduced", "imported_from_issue"}:
        after = [x for x in post_patch_requirements if x in missing_ids]
        return perm(
            "patch_allowed",
            f"reproduction.status={repro_status} is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.",
            [],
            after,
        )

    if changed_evidence_sufficient(evidence_available):
        return perm("patch_allowed", "Basic changed-file and selected-test evidence is available.")
    return perm("investigation_only", "Insufficient evidence for safe automated patching.", ["changed_files", "selected_tests"])


def changed_evidence_sufficient(items: List[EvidenceItem]) -> bool:
    ids = {i.id for i in items}
    return "changed_files" in ids and ("selected_tests" in ids or "test_execution" in ids)


def build_plan(args: argparse.Namespace) -> PatchPlan:
    changed_files, diff_text = load_changed_files(args)
    issue_text = read_text(args.issue_file)
    pr_desc_text = read_text(args.pr_description_file)
    evidence_data = read_data_file(args.evidence_file)
    route_data = read_json(args.route_report) or read_json(args.route_report_json)
    pr_data = load_pr_check_data(args.pr_check_report)
    selected_tests = read_json(args.selected_tests_file)
    if not selected_tests:
        selected_tests = selected_tests_from_pr_check(pr_data)
    test_exec = read_json(args.test_execution_report)

    query = args.query or ""
    task_type, classification_reasons = infer_task_type(query + "\n" + issue_text, diff_text, changed_files, test_exec)
    explicit_task_type = getattr(args, "task_type", None)
    scope_review = getattr(args, "scope_review", None)
    if scope_review:
        try:
            from cirrodata_skills import scope_resume
        except ModuleNotFoundError:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from cirrodata_skills import scope_resume
        root = Path(__file__).resolve().parents[1]
        run, contract, proposal = scope_resume.approved(
            root, scope_review, args.repo_dir
        )
        if proposal["origin"] == scope_resume.KIND:
            from cirrodata_skills.scope_publication import require_writer

            require_writer(run)
        failure = read_json(str(run / "patch-planning-failure.json"))
        original_type = failure.get("task_type")
        if original_type:
            if explicit_task_type and explicit_task_type != original_type:
                raise ValueError(
                    "task type differs from the original reviewed planning attempt"
                )
            task_type = original_type
            classification_reasons = [f"reviewed original task_type={task_type}", *classification_reasons]
    if explicit_task_type:
        task_type = explicit_task_type
        classification_reasons = [f"explicit task_type={task_type}", *classification_reasons]
    modules = infer_modules(query + "\n" + issue_text + "\n" + diff_text, changed_files)
    risk_level = infer_risk(task_type, modules)

    available, missing = build_evidence(
        task_type=task_type,
        query=query,
        changed_files=changed_files,
        route_data=route_data,
        pr_data=pr_data,
        selected_tests=selected_tests,
        test_exec=test_exec,
        pr_desc_text=pr_desc_text,
        issue_text=issue_text,
        evidence_data=evidence_data,
    )
    target_branch = normalize_target_branch(getattr(args, "target_branch", None) or args.base_ref)
    source_commit = (run_git(args.repo_dir, ["rev-parse", "--verify", f"{args.base_ref}^{{commit}}"])
                     .strip() if args.repo_dir and args.base_ref else None)
    try:
        root_causes = build_root_causes(
            task_type,
            modules,
            available,
            missing,
            query + "\n" + issue_text + "\n" + pr_desc_text,
            target_branch,
            source_commit,
            (evidence_data.get("evidence", {}).get("minimal_reproduction_sql") or None),
        )
    except ValueError as exc:
        if not scope_review or not str(exc).startswith(
            ("BRANCH_MAPPING_PENDING:", "BRANCH_SEMANTICS_UNMATCHED:")
        ):
            raise
        if (
            str(exc) != failure["message"]
            or query != contract["query"]
            or args.patch_phase != "pre_patch"
            or source_commit != proposal["baseline_commit"]
            or Path(args.output_json).resolve() != run / "patch-plan.json"
            or Path(args.evidence_file).resolve() != run / "evidence.yaml"
        ):
            raise ValueError(
                "reviewed planning attempt differs from the frozen run, branch or evidence"
            )
        root_causes = [RootCauseHypothesis.from_rule(scope_resume.case_mapping(proposal))]
    else:
        if scope_review:
            raise ValueError("case scope cannot replace an existing rule mapping")
    if args.repo_dir or target_branch != "branch-3.1" or any(
        cause.production_candidates or cause.test_candidates for cause in root_causes
    ):
        if not args.repo_dir:
            raise ValueError("BRANCH_REPOSITORY_REQUIRED: provide --repo-dir for branch-specific path validation")
        try:
            from scripts.localization_rules import require_rule_paths
        except ImportError:
            from localization_rules import require_rule_paths
        require_rule_paths(load_rule_map(LOCALIZATION_RULES, target_branch=target_branch, source_commit=source_commit),
                           {cause.id for cause in root_causes}, Path(args.repo_dir))
    context = build_context(modules, changed_files, root_causes)
    actions = build_recommended_actions(task_type, modules, missing, test_exec)
    validation = validation_plan_from_inputs(route_data or pr_data, selected_tests, test_exec)
    permission = decide_patch_permission(task_type, available, missing, test_exec, args, evidence_data)

    warnings: List[str] = []
    if task_type == "wrong_result_bugfix" and not any(item.path.startswith("regression-test/") for item in [ContextItem(**x) for x in context.get("tests", []) if isinstance(x, dict)]):
        warnings.append("Wrong-result task should include SQL regression context under regression-test/suites/.")
    if not selected_tests:
        warnings.append("No selected-tests JSON was available; run select_tests.py before patch planning.")
    if not test_exec:
        warnings.append("No test-execution-report JSON was available; run selected tests before patching when possible.")

    return PatchPlan(
        version=VERSION,
        task={
            "query": query,
            "task_type": task_type,
            "classification_reasons": classification_reasons,
            "risk_level": risk_level,
            "inferred_modules": modules,
            "changed_files_count": len(changed_files),
            "target_branch": target_branch,
        },
        evidence={
            "available": [asdict(x) for x in available],
            "missing": [asdict(x) for x in missing],
        },
        candidate_root_causes=[asdict(x) for x in root_causes],
        context_to_read=context,
        recommended_actions=actions,
        validation_plan=validation,
        patch_permission=asdict(permission),
        warnings=warnings,
        inputs={
            "route_report": args.route_report or args.route_report_json or "",
            "pr_check_report": args.pr_check_report or "",
            "selected_tests_file": args.selected_tests_file or "",
            "test_execution_report": args.test_execution_report or "",
            "evidence_file": args.evidence_file or "",
            "repo_dir": args.repo_dir or "",
            "base_ref": args.base_ref or "",
            "source_commit": source_commit or "",
            **({"scope_review":str(Path(scope_review).resolve())} if scope_review else {}),
            "target_branch": target_branch,
        },
    )


def infer_risk(task_type: str, modules: List[str]) -> str:
    if task_type in {"wrong_result_bugfix", "crash_or_memory_bugfix"}:
        return "high"
    if task_type == "performance_regression":
        return "high"
    if any(m in modules for m in ["StorageEngine", "BEExecution", "BEVectorizedFunctions", "Cloud", "Auth"]):
        return "high"
    if any(m in modules for m in ["Nereids", "Catalog", "Load"]):
        return "medium_high"
    if task_type == "documentation":
        return "low"
    return "medium"


def render_markdown(plan: PatchPlan) -> str:
    p = asdict(plan)
    lines: List[str] = [
        "# Doris Patch Plan",
        "",
        f"- Planner version: `{p['version']}`",
        f"- Task type: `{p['task']['task_type']}`",
        f"- Risk level: `{p['task']['risk_level']}`",
        f"- Patch permission: **{p['patch_permission']['status']}**",
        f"- Changed files: {p['task']['changed_files_count']}",
        "",
        "## Task",
        "",
        f"Query: {p['task'].get('query') or '(none)'}",
        "",
        "Classification reasons:",
    ]
    for item in p["task"].get("classification_reasons") or []:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("Inferred modules: " + (", ".join(f"`{m}`" for m in p["task"].get("inferred_modules") or []) or "none"))
    lines.append("")

    lines += ["## Evidence", "", "### Available", ""]
    if p["evidence"]["available"]:
        for item in p["evidence"]["available"]:
            lines.append(f"- `{item['id']}` status=`{item['status']}` source=`{item.get('source','')}`")
            lines.append(f"  - {item['detail']}")
    else:
        lines.append("- None")
    lines += ["", "### Missing / weak evidence", ""]
    if p["evidence"]["missing"]:
        for item in p["evidence"]["missing"]:
            lines.append(f"- `{item['id']}` status=`{item['status']}`")
            lines.append(f"  - {item['detail']}")
    else:
        lines.append("- None")
    lines.append("")

    lines += ["## Candidate root causes", ""]
    for rc in p["candidate_root_causes"]:
        lines.append(f"- **{rc['id']}** layer=`{rc['layer']}` confidence=`{rc['confidence']}`")
        lines.append(f"  - Reason: {rc['reason']}")
        if rc.get("required_next_evidence"):
            lines.append("  - Required next evidence: " + "; ".join(rc["required_next_evidence"]))
    lines.append("")

    lines += ["## Context to read", ""]
    for group in ["primary", "supporting", "tests"]:
        lines.append(f"### {group.title()}")
        items = p["context_to_read"].get(group) or []
        if not items:
            lines.append("- None")
        for item in items:
            lines.append(f"- `{item['path']}` priority=`{item['priority']}` source=`{item['source']}`")
            lines.append(f"  - {item['reason']}")
        lines.append("")

    lines += ["## Recommended actions", ""]
    for idx, action in enumerate(p["recommended_actions"], start=1):
        lines.append(f"{idx}. {action}")
    lines.append("")

    lines += ["## Validation plan", ""]
    for tier in ["fast", "medium", "heavy"]:
        items = p["validation_plan"].get(tier) or []
        lines.append(f"### {tier.title()}")
        if not items:
            lines.append("- None")
        for item in items[:10]:
            if isinstance(item, dict):
                lines.append(f"- `{item.get('path')}` score={item.get('score')} confidence={item.get('confidence')}")
                if item.get("suggested_command"):
                    lines.append(f"  - Command: `{item.get('suggested_command')}`")
            else:
                lines.append(f"- {item}")
        lines.append("")
    if p["validation_plan"].get("last_execution_summary"):
        lines.append("### Last execution summary")
        for key, value in p["validation_plan"]["last_execution_summary"].items():
            lines.append(f"- {key}: `{value}`")
        lines.append("")

    lines += ["## Patch permission", ""]
    perm = p["patch_permission"]
    lines.append(f"- Status: **{perm['status']}**")
    lines.append(f"- Reason: {perm['reason']}")
    if perm.get("required_before_patch"):
        lines.append("- Required before patch:")
        for item in perm["required_before_patch"]:
            lines.append(f"  - `{item}`")
    lines.append("")

    if perm.get("status") == "investigation_only" and perm.get("required_before_patch"):
        lines += ["## Evidence file schema", "", evidence_schema_markdown(), ""]

    if p.get("warnings"):
        lines += ["## Warnings", ""]
        for warning in p["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")
    return "\n".join(lines)


def plan_to_artifact(plan: PatchPlan, args: argparse.Namespace, output_path: Path) -> Dict[str, Any]:
    return attach_artifact_metadata(
        asdict(plan),
        schema_version=SCHEMA_VERSION,
        artifact_type="patch_plan",
        producer_name="patch_planner.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=[
            getattr(args,"scope_review",None),
            args.route_report,
            args.route_report_json,
            args.pr_check_report,
            args.selected_tests_file,
            args.test_execution_report,
            args.evidence_file,
            args.changed_files_file,
            args.diff_file,
        ],
    )


def write_outputs(plan: PatchPlan, args: argparse.Namespace, output_json: str, output_md: str) -> None:
    json_path = Path(output_json).expanduser().resolve()
    md_path = Path(output_md).expanduser().resolve()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(json_path, plan_to_artifact(plan, args, json_path))
    md_path.write_text(render_markdown(plan), encoding="utf-8")
    print(f"Patch permission: {plan.patch_permission['status']}")
    print(f"JSON plan written to: {json_path}")
    print(f"Markdown plan written to: {md_path}")


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a conservative patch plan for Doris/CirroData development tasks.")
    parser.add_argument("--query", default="", help="Natural-language task, issue title/body, or PR intent.")
    parser.add_argument(
        "--task-type",
        choices=("bugfix", "wrong_result_bugfix", "crash_or_memory_bugfix", "performance_regression", "feature_development", "general_change"),
        default=None,
        help="Explicit frozen task classification; otherwise infer it from issue text.",
    )
    parser.add_argument("--issue-file", default=None, help="Optional issue body / reproduction text file.")
    parser.add_argument("--repo-dir", default=None, help="Optional Doris/CirroData checkout used to infer changed files from git.")
    parser.add_argument("--base-ref", default=None, help="Git base ref, e.g. origin/branch-3.1.")
    parser.add_argument(
        "--target-branch",
        default=None,
        help="Logical compatibility branch for declarative routing; defaults to normalized --base-ref.",
    )
    parser.add_argument("--staged", action="store_true", help="Use staged changes from --repo-dir.")
    parser.add_argument("--changed-files", nargs="*", default=[], help="Changed repo-relative paths.")
    parser.add_argument("--changed-files-file", default=None, help="File with changed repo-relative paths.")
    parser.add_argument("--diff-file", default=None, help="Patch/diff file to inspect.")
    parser.add_argument("--route-report", default=None, help="Optional route report JSON. Markdown is ignored except for existence.")
    parser.add_argument("--route-report-json", default=None, help="Optional route report JSON path.")
    parser.add_argument("--pr-check-report", default=None, help="Optional pr-check JSON or markdown report.")
    parser.add_argument("--selected-tests-file", default=f"{DEFAULT_RUN_DIR}/selected-tests.json", help="select_tests.py JSON output.")
    parser.add_argument("--test-execution-report", default=f"{DEFAULT_RUN_DIR}/test-runs/test-execution-report.json", help="run_selected_tests.py JSON report.")
    parser.add_argument("--evidence-file", default=None, help="Optional structured JSON/YAML evidence file, e.g. reproduction SQL, expected/actual result, EXPLAIN plans, sanitizer/profile evidence.")
    parser.add_argument("--pr-description-file", default=None, help="Optional PR description text/markdown.")
    parser.add_argument("--index-dir", default=DEFAULT_INDEX_DIR, help="Deprecated compatibility option; not consumed by Patch Plan. Context Pack consumes the index.")
    parser.add_argument("--output-json", default=DEFAULT_OUTPUT_JSON, help="Output JSON patch plan path.")
    parser.add_argument("--output-md", default=DEFAULT_OUTPUT_MD, help="Output markdown patch plan path.")
    parser.add_argument("--format", choices=["both", "json", "markdown"], default="both", help="Which outputs to generate.")
    parser.add_argument("--scope-review", help="Independent approval for this exact unmapped attempt")
    parser.add_argument("--force-investigation-only", action="store_true", help="Always mark permission as investigation_only.")
    parser.add_argument("--block-on-failed-selected-tests", action="store_true", help="Block patching when selected test execution is failing.")
    parser.add_argument("--patch-phase", choices=["pre_patch", "post_patch"], default="pre_patch", help="Gate phase. pre_patch allows patch instructions before changed files exist; post_patch requires changed/test evidence.")
    parser.add_argument("--print-version", action="store_true", help="Print version and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    try:
        plan = build_plan(args)
    except Exception as exc:
        output = Path(args.output_json).expanduser().resolve().with_name("reviewed-planning-failure.json" if getattr(args,"scope_review",None) else "patch-planning-failure.json")
        message = str(exc)
        match = re.search(r"\b(BRANCH_[A-Z_]+):", message)
        failure = attach_artifact_metadata(
            {"status": "blocked", "code": match.group(1) if match else "PLANNING_FAILED",
             "message": message,
             **({"task_type":exc.task_type} if isinstance(exc,UnmappedPlanningAttempt) else {}),
             "action": "Review the bound task classification, exact baseline and declared mappings. Use cirrodata-skills replay scope-intake --workspace WS --run-id RUN --investigation REPORT for read-only evidence intake; this grants no edit permissions.",
             "repository": str(args.repo_dir or ""), "base_ref": str(args.base_ref or "")},
            schema_version="cirrodata.planning-failure/v1", artifact_type="planning_failure",
            producer_name="patch_planner.py", producer_version=VERSION, output_path=output,
            parent_paths=[args.evidence_file],
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(output, failure)
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        output = Path(args.output_json).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(output, plan_to_artifact(plan, args, output))
        print(f"Patch permission: {plan.patch_permission['status']}")
        print(f"JSON plan written to: {output}")
    elif args.format == "markdown":
        output = Path(args.output_md).expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_markdown(plan), encoding="utf-8")
        print(f"Patch permission: {plan.patch_permission['status']}")
        print(f"Markdown plan written to: {output}")
    else:
        write_outputs(plan, args, args.output_json, args.output_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
