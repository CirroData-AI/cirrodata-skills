#!/usr/bin/env python3
"""
Extract SQL evidence candidates from Doris regression tests and generate evidence.yaml skeleton.

This tool does not modify Doris source code and does not require a running Doris cluster
in its default extract mode. It reads a context-pack.json, finds the most relevant
regression test from the recommended reading order, extracts SQL blocks from the Groovy
suite, generates a disposable database bootstrap, and writes:

In --execute mode it also runs the generated SQL through mysql client, captures
Nereids on/off results and EXPLAIN output, compares result outputs, and writes
evidence.yaml with reproduction.status.

- candidate.sql
- nereids-on.sql
- nereids-off.sql
- explain-nereids-on.sql
- explain-nereids-off.sql
- evidence.yaml skeleton with reproduction.status=pending_execution

The generated evidence.yaml is a standard handoff artifact for patch_planner.py.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "2026-07-03-v1.4.4-plan-query-mode-and-diagnostics"
DEFAULT_CONTEXT_PACK = ".skill-runs/context-pack/context-pack.json"
DEFAULT_OUTPUT_DIR = ".skill-runs/evidence-candidates"
DEFAULT_OUTPUT_EVIDENCE = ".skill-runs/evidence.yaml"

SQL_COMMANDS = r"(?:sql|qt_[A-Za-z0-9_]+|order_qt_[A-Za-z0-9_]+|test_[A-Za-z0-9_]+)"
GROOVY_QUOTE = r"(?:\"\"\"|\'\'\'|\"|\')"
# Command forms supported:
#   sql "select ..."
#   sql triple-quoted select block
#   sql("select ...")
#   qt_xxx triple-quoted select block
#   qt_xxx(sql_var)
SQL_START_RE = re.compile(
    r"^\s*(?P<cmd>" + SQL_COMMANDS + r")\s*(?:\(\s*)?(?P<quote>" + GROOVY_QUOTE + r")(?P<rest>.*)$"
)
SQL_VAR_CALL_RE = re.compile(
    r"^\s*(?P<cmd>" + SQL_COMMANDS + r")\s*(?:\(\s*)?(?P<var>[A-Za-z_][A-Za-z0-9_]*)\s*\)?\s*$"
)
GROOVY_STRING_ASSIGN_RE = re.compile(
    r"^\s*(?:def\s+|String\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<quote>" + GROOVY_QUOTE + r")(?P<rest>.*)$"
)
SUITE_RE = re.compile(r"\bsuite\s*\(\s*[\"']([^\"']+)[\"']")
CBO_RULE_RE = re.compile(r"use_cbo_rule\s*\(\s*([A-Za-z0-9_]+)\s*\)", re.IGNORECASE)
HINT_RE = re.compile(r"/\*\+\s*([^*]+?)\s*\*/")


@dataclass
class ExtractedSQL:
    source_test: str
    suite_name: str
    statements: List[str]
    setup_statements: List[str]
    query_statements: List[str]
    main_query: str
    sql_hints: List[str]


@dataclass
class EvidenceExtractionReport:
    version: str
    source_test: str
    suite_name: str
    statements_count: int
    setup_statements_count: int
    query_statements_count: int
    main_query: str
    output_dir: str
    output_evidence: str
    reproduction_status: str
    notes: List[str]


def read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(str(path))
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return data


def unique(items: Iterable[Any]) -> List[Any]:
    seen = set()
    out = []
    for item in items:
        if item is None:
            continue
        key = str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def norm_token(text: Any) -> str:
    s = str(text or "")
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9_]+", "_", s).strip("_").lower()
    return s


def test_path_score(path: str, context: Dict[str, Any]) -> int:
    p = path.lower()
    toks = set(norm_token(path).split("_"))
    score = 0
    if path.endswith(".groovy"):
        score += 10
    if "regression-test/" in p:
        score += 20
    if "nereids_rules" in p or "eager_aggregate" in p:
        score += 30
    if "count" in toks and "distinct" in toks:
        score += 50
    if "approx" in toks:
        score -= 80
    hints = " ".join(str(h).lower() for h in ((context.get("production_expansion") or {}).get("sql_hints") or []))
    if "push_down_agg_with_distinct_through_join_one_side" in hints and "push_down_count_distinct_through_join_one_side" in p:
        score += 100
    return score


def context_reading_order_paths(context: Dict[str, Any]) -> List[str]:
    expansion = context.get("production_expansion") or {}
    out: List[str] = []
    for item in expansion.get("recommended_reading_order") or []:
        if isinstance(item, dict) and item.get("path"):
            out.append(str(item.get("path")))
        elif isinstance(item, str):
            out.append(item)
    return unique(out)


def context_test_paths(context: Dict[str, Any]) -> List[str]:
    out = []
    out.extend(context_reading_order_paths(context))
    for tier_items in (context.get("selected_tests") or {}).values():
        if isinstance(tier_items, list):
            for item in tier_items:
                if isinstance(item, dict) and item.get("path"):
                    out.append(str(item.get("path")))
    for cf in context.get("context_files") or []:
        if isinstance(cf, dict) and cf.get("path"):
            p = str(cf.get("path"))
            if p.endswith(".groovy") or "regression-test/" in p:
                out.append(p)
    return unique(out)


def choose_source_test(context: Dict[str, Any], explicit: Optional[str]) -> str:
    if explicit:
        return explicit
    candidates = [p for p in context_test_paths(context) if p.endswith(".groovy") or "regression-test/" in p]
    if not candidates:
        raise ValueError("No regression Groovy test path found in context pack. Pass --source-test explicitly.")
    candidates.sort(key=lambda p: (-test_path_score(p, context), p))
    return candidates[0]

def choose_source_tests(context: Dict[str, Any], explicit: Optional[str], max_candidates: int) -> List[str]:
    """Return ranked regression candidates for batch evidence execution."""
    if explicit:
        return [explicit]
    candidates = [p for p in context_test_paths(context) if p.endswith(".groovy") or "regression-test/" in p]
    if not candidates:
        raise ValueError("No regression Groovy test path found in context pack. Pass --source-test explicitly.")
    candidates = unique(candidates)
    candidates.sort(key=lambda p: (-test_path_score(p, context), p))
    return candidates[:max(1, max_candidates)]


def safe_candidate_dir_name(index: int, source_test: str) -> str:
    stem = Path(source_test).stem or "candidate"
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", stem).strip("_")
    if not safe:
        safe = "candidate"
    return f"{index:02d}_{safe[:96]}"


def strip_sql_text(text: str) -> str:
    # Keep SQL comments because hints may be important, but normalize whitespace edges.
    lines = [ln.rstrip() for ln in text.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines).strip()


def read_groovy_quoted_block(lines: List[str], start_index: int, quote: str, rest: str) -> Tuple[str, int]:
    """Read a Groovy quoted string starting at lines[start_index]."""
    if quote in ('"', "'"):
        end_idx = rest.rfind(quote)
        value = rest[:end_idx] if end_idx >= 0 else rest
        value = re.sub(r"\)\s*$", "", value)
        return strip_sql_text(value), start_index + 1

    block_lines: List[str] = []
    if rest:
        end_pos = rest.find(quote)
        if end_pos >= 0:
            block_lines.append(rest[:end_pos])
            return strip_sql_text("\n".join(block_lines)), start_index + 1
        block_lines.append(rest)
    i = start_index + 1
    while i < len(lines):
        cur = lines[i]
        end_pos = cur.find(quote)
        if end_pos >= 0:
            block_lines.append(cur[:end_pos])
            i += 1
            break
        block_lines.append(cur)
        i += 1
    return strip_sql_text("\n".join(block_lines)), i



def unescape_groovy_string_fragment(value: str) -> str:
    """Best-effort unescape for simple Groovy string literals used in regression SQL."""
    return (value
            .replace('\\n', '\n')
            .replace('\\t', '\t')
            .replace('\\"', '"')
            .replace("\\'", "'")
            .replace('\\\\', '\\'))


def extract_groovy_string_literals(expr: str) -> List[str]:
    """Extract and concatenate literal string fragments from a Groovy expression."""
    fragments: List[str] = []
    i = 0
    triple_double = chr(34) * 3
    triple_single = chr(39) * 3
    while i < len(expr):
        if expr.startswith(triple_double, i) or expr.startswith(triple_single, i):
            q = expr[i:i+3]
            j = expr.find(q, i + 3)
            if j < 0:
                break
            fragments.append(expr[i+3:j])
            i = j + 3
            continue
        ch = expr[i]
        if ch in {chr(34), chr(39)}:
            q = ch
            j = i + 1
            buf: List[str] = []
            escaped = False
            while j < len(expr):
                c = expr[j]
                if escaped:
                    buf.append('\\' + c)
                    escaped = False
                elif c == '\\':
                    escaped = True
                elif c == q:
                    break
                else:
                    buf.append(c)
                j += 1
            if j < len(expr) and expr[j] == q:
                fragments.append(unescape_groovy_string_fragment(''.join(buf)))
                i = j + 1
                continue
        i += 1
    return fragments


def read_groovy_concatenated_string_expr(lines: List[str], start_index: int, match: re.Match[str]) -> Tuple[str, int]:
    """Read sql("..." + "...") or qt_xxx("..." + "...") style calls."""
    expr_lines = [lines[start_index][match.start('quote'):]]
    i = start_index + 1
    while i < len(lines) and i < start_index + 120:
        prev = expr_lines[-1].rstrip()
        if ';' in prev or (re.search(r"\)\s*$", prev) and not prev.endswith('+')):
            break
        expr_lines.append(lines[i])
        if ';' in lines[i]:
            i += 1
            break
        i += 1
    expr = "\n".join(expr_lines)
    fragments = extract_groovy_string_literals(expr)
    return strip_sql_text("".join(fragments)), i


def normalize_regression_dsl_sql(sql: str, cmd: str = "") -> str:
    """Normalize Doris regression DSL SQL.

    Important distinction:
      * sql("physical PLAN SELECT ...") inside explain { ... } is usually a
        generated physical-plan assertion around a real query; for result
        evidence we normalize it to SELECT.
      * qt_xxx triple-quoted explain shape plan select ... is a plan-only regression
        assertion.  Running the underlying SELECT can fail or change semantics,
        so keep it as EXPLAIN SHAPE PLAN and compare plan outputs instead.
    """
    s = strip_sql_text(sql)
    cmd_l = (cmd or "").lower()

    # Plan-only regression assertions: keep as an executable EXPLAIN statement.
    if cmd_l.startswith(("qt_", "order_qt_", "test_")):
        if re.match(r"^\s*explain\s+", s, flags=re.IGNORECASE):
            return strip_sql_text(s)

    # Normalize common regression DSL prefixes before the underlying query.
    patterns = [
        r"^\s*explain\s+shape\s+plan\s+",
        r"^\s*explain\s+(?:physical|logical|parsed|analyzed|optimized)\s+plan\s+",
        r"^\s*explain\s+plan\s+",
        r"^\s*(?:physical|logical|parsed|analyzed|optimized|shape)\s+plan\s+",
    ]
    changed = True
    while changed:
        changed = False
        for pat in patterns:
            new_s = re.sub(pat, "", s, flags=re.IGNORECASE)
            if new_s != s:
                s = new_s
                changed = True
    return strip_sql_text(s)

def statement_has_unresolved_interpolation(sql: str) -> bool:
    return "${" in sql or re.search(r"\$[A-Za-z_][A-Za-z0-9_]*", sql) is not None


def parse_groovy_sql(groovy_text: str) -> Tuple[str, List[str]]:
    suite_match = SUITE_RE.search(groovy_text)
    suite_name = suite_match.group(1) if suite_match else ""
    lines = groovy_text.splitlines()
    statements: List[str] = []
    string_vars: Dict[str, str] = {}
    i = 0
    while i < len(lines):
        line = lines[i]

        assign = GROOVY_STRING_ASSIGN_RE.match(line)
        if assign:
            # Support simple concatenated variable SQL, e.g. def q = "select " + "..."
            if assign.group("quote") in ('"', "'") and ("+" in line or line.rstrip().endswith("+")):
                value, next_i = read_groovy_concatenated_string_expr(lines, i, assign)
            else:
                value, next_i = read_groovy_quoted_block(lines, i, assign.group("quote"), assign.group("rest"))
            if value:
                string_vars[assign.group("name")] = normalize_regression_dsl_sql(value)
            i = next_i
            continue

        match = SQL_START_RE.match(line)
        if match:
            # Support sql("select " + "...") and explain { sql("physical PLAN SELECT " + "...") }
            if match.group("quote") in ('"', "'") and ("+" in line or line.rstrip().endswith("+")):
                sql, next_i = read_groovy_concatenated_string_expr(lines, i, match)
            else:
                sql, next_i = read_groovy_quoted_block(lines, i, match.group("quote"), match.group("rest"))
            sql = normalize_regression_dsl_sql(sql, match.group("cmd"))
            if sql:
                statements.append(sql)
            i = next_i
            continue

        var_call = SQL_VAR_CALL_RE.match(line)
        if var_call:
            value = string_vars.get(var_call.group("var"))
            if value:
                statements.append(normalize_regression_dsl_sql(value, var_call.group("cmd")))
            i += 1
            continue

        i += 1
    return suite_name, statements

def statement_kind(sql: str) -> str:
    s = sql.strip().lstrip("(").strip().lower()
    if not s:
        return "empty"
    if s.startswith("set ") or s.startswith("admin set"):
        return "session"
    if s.startswith("drop ") or s.startswith("create ") or s.startswith("insert ") or s.startswith("truncate ") or s.startswith("delete "):
        return "setup"
    if s.startswith("select ") or s.startswith("with ") or s.startswith("explain "):
        return "query"
    return "other"


def ensure_semicolon(sql: str) -> str:
    s = sql.strip()
    if not s:
        return s
    return s if s.endswith(";") else s + ";"


def sql_ident(name: str) -> str:
    """Return a conservative SQL identifier quoted with backticks."""
    clean = re.sub(r"[^A-Za-z0-9_]", "_", str(name or "").strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    if not clean:
        clean = "agent_evidence"
    return "`" + clean[:60] + "`"


def default_database_name(extracted: "ExtractedSQL") -> str:
    base = extracted.suite_name or Path(extracted.source_test).stem or "agent_evidence"
    clean = re.sub(r"[^A-Za-z0-9_]", "_", norm_token(base))
    clean = re.sub(r"_+", "_", clean).strip("_")
    if not clean:
        clean = "agent_evidence"
    return ("agent_evidence_" + clean)[:60]


def database_bootstrap(database: str, drop_database: bool = True) -> List[str]:
    db = sql_ident(database)
    stmts: List[str] = []
    if drop_database:
        # FORCE is Doris-specific and avoids stale objects from previous evidence runs.
        stmts.append(f"DROP DATABASE IF EXISTS {db} FORCE")
    stmts.append(f"CREATE DATABASE IF NOT EXISTS {db}")
    stmts.append(f"USE {db}")
    return stmts


def extract_hints(statements: Iterable[str]) -> List[str]:
    hints: List[str] = []
    for sql in statements:
        for match in HINT_RE.finditer(sql):
            body = match.group(1).strip()
            if body:
                hints.append(body)
            for rm in CBO_RULE_RE.finditer(body):
                hints.append(rm.group(1))
        for rm in CBO_RULE_RE.finditer(sql):
            hints.append(rm.group(1))
    return unique(hints)


def split_sql(statements: List[str]) -> Tuple[List[str], List[str], str]:
    setup: List[str] = []
    queries: List[str] = []
    for sql in statements:
        kind = statement_kind(sql)
        if kind in {"setup", "other"}:
            setup.append(sql)
        elif kind == "query":
            queries.append(sql)
    # Prefer exact count distinct queries, then any count/distinct query, then last query.
    main = ""
    for q in queries:
        qn = norm_token(q)
        if "count" in qn and "distinct" in qn and "approx" not in qn:
            main = q
    if not main:
        for q in queries:
            qn = norm_token(q)
            if ("count" in qn or "distinct" in qn) and not statement_has_unresolved_interpolation(q):
                main = q
    if not main:
        for q in queries:
            qn = norm_token(q)
            if "count" in qn or "distinct" in qn:
                main = q
    if not main and queries:
        concrete = [q for q in queries if not statement_has_unresolved_interpolation(q)]
        main = concrete[-1] if concrete else queries[-1]
    return setup, queries, main




def query_rank_score(sql: str, source_test: str = "") -> int:
    """Rank query candidates inside one Groovy file.

    Higher is better.  Batch evidence collection will try higher-ranked queries
    first, but will fall back to lower-ranked queries when the first query only
    proves that the extracted SQL is not executable in the current environment.
    """
    qn = norm_token(sql)
    raw = sql.lower()
    score = 0
    if not statement_has_unresolved_interpolation(sql):
        score += 100
    else:
        score -= 100
    if "count" in qn and "distinct" in qn and "approx" not in qn:
        score += 90
    elif "count" in qn or "distinct" in qn:
        score += 45
    if raw.lstrip().startswith("explain"):
        score += 12
    if "use_cbo_rule" in raw or "push_down_agg" in qn or "push_down_count" in qn:
        score += 35
    if "join" in qn:
        score += 20
    if "group_by" in qn or "group by" in raw:
        score += 20
    if "left_join" in qn or "left join" in raw or "right join" in raw or "full join" in raw:
        score += 8
    if "approx" in qn:
        score -= 30
    # For count-distinct bug hunts, prefer count distinct over plain count.
    if "count_distinct" in norm_token(source_test) and "distinct" not in qn:
        score -= 20
    return score


def ranked_query_candidates(extracted: ExtractedSQL, limit: int = 8) -> List[str]:
    """Return de-duplicated query candidates for fallback execution."""
    candidates = unique(extracted.query_statements)
    candidates = [q for q in candidates if statement_kind(q) == "query"]
    candidates.sort(key=lambda q: query_rank_score(q, extracted.source_test), reverse=True)
    if extracted.main_query and extracted.main_query in candidates:
        # Keep the existing main query first when it ties closely with other candidates.
        candidates.remove(extracted.main_query)
        candidates.insert(0, extracted.main_query)
    return candidates[:max(1, limit)]


def extracted_with_main_query(extracted: ExtractedSQL, main_query: str) -> ExtractedSQL:
    return ExtractedSQL(
        source_test=extracted.source_test,
        suite_name=extracted.suite_name,
        statements=extracted.statements,
        setup_statements=extracted.setup_statements,
        query_statements=extracted.query_statements,
        main_query=main_query,
        sql_hints=extracted.sql_hints,
    )

def extract_sql_from_test(repo_dir: Path, rel_test: str) -> ExtractedSQL:
    path = repo_dir / rel_test
    if not path.exists():
        raise FileNotFoundError(f"Source regression test not found: {path}")
    text = path.read_text(encoding="utf-8", errors="replace")
    suite_name, statements = parse_groovy_sql(text)
    if not statements:
        raise ValueError(f"No SQL statements extracted from {rel_test}")
    setup, queries, main = split_sql(statements)
    if not main:
        raise ValueError(f"No query statement extracted from {rel_test}")
    return ExtractedSQL(
        source_test=rel_test,
        suite_name=suite_name,
        statements=statements,
        setup_statements=setup,
        query_statements=queries,
        main_query=main,
        sql_hints=extract_hints(statements),
    )


def write_sql_file(path: Path, statements: List[str], header: Optional[str] = None) -> None:
    chunks: List[str] = []
    if header:
        chunks.append(header.rstrip())
        chunks.append("")
    for stmt in statements:
        if not stmt or not stmt.strip():
            continue
        chunks.append(ensure_semicolon(stmt))
        chunks.append("")
    path.write_text("\n".join(chunks).rstrip() + "\n", encoding="utf-8")


def maybe_setup_for_rerun(extracted: ExtractedSQL) -> List[str]:
    # Keep DDL/DML and non-session setup. Session settings are injected per mode.
    return [s for s in extracted.setup_statements if statement_kind(s) != "session"]


def is_explain_statement(sql: str) -> bool:
    return sql.strip().lower().startswith("explain ")


def build_mode_sql(extracted: ExtractedSQL, mode: str, include_setup: bool = True, database: str = "", drop_database: bool = True) -> List[str]:
    db_prefix = database_bootstrap(database or default_database_name(extracted), drop_database)
    if mode == "nereids_on":
        prefix = db_prefix + [
            "SET enable_nereids_planner=true",
            "SET enable_fallback_to_original_planner=false",
            "SET runtime_filter_mode=OFF",
            "SET be_number_for_test=1",
        ]
        body = maybe_setup_for_rerun(extracted) if include_setup else []
        return prefix + body + [extracted.main_query]
    if mode == "nereids_off":
        prefix = db_prefix + [
            "SET enable_nereids_planner=false",
            "SET enable_fallback_to_original_planner=true",
            "SET runtime_filter_mode=OFF",
            "SET be_number_for_test=1",
        ]
        body = maybe_setup_for_rerun(extracted) if include_setup else []
        return prefix + body + [extracted.main_query]
    if mode == "explain_on":
        base = build_mode_sql(extracted, "nereids_on", include_setup, database, drop_database)[:-1]
        return base + ([extracted.main_query] if is_explain_statement(extracted.main_query) else ["EXPLAIN " + extracted.main_query])
    if mode == "explain_off":
        base = build_mode_sql(extracted, "nereids_off", include_setup, database, drop_database)[:-1]
        return base + ([extracted.main_query] if is_explain_statement(extracted.main_query) else ["EXPLAIN " + extracted.main_query])
    raise ValueError(mode)


def yaml_block(value: str, indent: int) -> str:
    pad = " " * indent
    if not value.strip():
        return pad + "-- TODO\n"
    return "".join(pad + line + "\n" for line in value.splitlines())


def shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def context_task(context: Dict[str, Any]) -> Dict[str, Any]:
    task = context.get("task") or {}
    return task if isinstance(task, dict) else {}


def infer_suspected_rule(context: Dict[str, Any], extracted: ExtractedSQL) -> str:
    hints = extracted.sql_hints + ((context.get("production_expansion") or {}).get("sql_hints") or [])
    for hint in hints:
        h = str(hint).strip()
        m = CBO_RULE_RE.search(h)
        if m:
            return m.group(1)
        if h.isupper() and "_" in h and not h.startswith("PREAGG"):
            return h
    return "TODO"


def classify_suspected_files(context: Dict[str, Any]) -> Dict[str, List[str]]:
    primary: List[str] = []
    supporting: List[str] = []
    deferred_be: List[str] = []
    expansion = context.get("production_expansion") or {}
    for p in expansion.get("selected_production_paths") or []:
        ps = str(p)
        if ps.startswith("be/src/"):
            supporting.append(ps)
        else:
            primary.append(ps)
    for item in expansion.get("deferred_be_candidates") or []:
        if isinstance(item, dict) and item.get("path"):
            deferred_be.append(str(item.get("path")))
        elif isinstance(item, str):
            deferred_be.append(item)
    # Fallback from context files.
    for cf in context.get("context_files") or []:
        if not isinstance(cf, dict) or not cf.get("path"):
            continue
        p = str(cf.get("path"))
        if cf.get("bucket") == "primary" and not p.startswith("be/src/"):
            primary.append(p)
        elif p.startswith("be/src/"):
            if "reader" in p or "runtime_state" in p or "vexpr" in p or "/block" in p:
                deferred_be.append(p)
            else:
                supporting.append(p)
    return {
        "primary": unique(primary)[:8],
        "supporting": unique(supporting)[:8],
        "deferred_be": unique(deferred_be)[:8],
    }


def write_evidence_yaml(path: Path, context: Dict[str, Any], extracted: ExtractedSQL, output_dir: Path, overwrite: bool, database: str, drop_database: bool) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"Evidence file already exists: {path}. Use --force to overwrite.")
    task = context_task(context)
    suspected_rule = infer_suspected_rule(context, extracted)
    files = classify_suspected_files(context)
    lines: List[str] = []
    lines.append("evidence:")
    lines.append("  reproduction:")
    lines.append("    status: pending_execution")
    lines.append("    source: extracted_from_regression_test")
    lines.append(f"    source_test: \"{extracted.source_test}\"")
    lines.append(f"    database: \"{database}\"")
    lines.append(f"    drop_database_before_run: {str(drop_database).lower()}")
    if extracted.suite_name:
        lines.append(f"    suite: \"{extracted.suite_name}\"")
    lines.append("    candidate_sql: \"" + str((output_dir / "candidate.sql")).replace("\\", "/") + "\"")
    lines.append("    nereids_on_sql: \"" + str((output_dir / "nereids-on.sql")).replace("\\", "/") + "\"")
    lines.append("    nereids_off_sql: \"" + str((output_dir / "nereids-off.sql")).replace("\\", "/") + "\"")
    lines.append("    note: \"Run the generated SQL scripts or import issue/CI evidence before patching.\"")
    lines.append("  minimal_reproduction_sql: |")
    lines.append(yaml_block("\n\n".join(ensure_semicolon(s) for s in build_mode_sql(extracted, "nereids_on", database=database, drop_database=drop_database)), 4).rstrip())
    lines.append("  expected_result: |")
    lines.append("    -- TODO: run nereids-off.sql or import expected result")
    lines.append("  actual_result: |")
    lines.append("    -- TODO: run nereids-on.sql or import actual wrong result")
    lines.append("  explain:")
    lines.append("    nereids_on: |")
    lines.append("      -- TODO: run explain-nereids-on.sql and paste output")
    lines.append("    nereids_off: |")
    lines.append("      -- TODO: run explain-nereids-off.sql and paste output")
    lines.append("  investigation:")
    lines.append(f"    suspected_rule: \"{suspected_rule}\"")
    lines.append("    suspected_files:")
    for layer in ("primary", "supporting", "deferred_be"):
        lines.append(f"      {layer}:")
        if files[layer]:
            for p in files[layer]:
                lines.append(f"        - \"{p}\"")
        else:
            lines.append("        []")
    lines.append("    notes: |")
    lines.append("      TODO: after execution, summarize whether Nereids-on differs from Nereids-off and whether EXPLAIN proves FE planner involvement.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_report(report: EvidenceExtractionReport, extracted: ExtractedSQL) -> str:
    lines = [
        "# SQL Evidence Candidate Report",
        "",
        f"- Version: `{report.version}`",
        f"- Reproduction status: `{report.reproduction_status}`",
        f"- Source test: `{report.source_test}`",
    ]
    if report.suite_name:
        lines.append(f"- Suite: `{report.suite_name}`")
    lines += [
        f"- Statements extracted: {report.statements_count}",
        f"- Setup statements: {report.setup_statements_count}",
        f"- Query statements: {report.query_statements_count}",
        f"- Output dir: `{report.output_dir}`",
        f"- Evidence file: `{report.output_evidence}`",
        "",
        "## Generated files",
        "",
        "- `candidate.sql`: extracted SQL sequence from the regression case with database bootstrap",
        "- `database-bootstrap.sql`: disposable database create/use statements",
        "- `nereids-on.sql`: run this to collect actual result on Nereids path",
        "- `nereids-off.sql`: run this to collect expected/baseline result",
        "- `explain-nereids-on.sql`: run this to collect Nereids-on plan",
        "- `explain-nereids-off.sql`: run this to collect Nereids-off plan",
        "",
        "## Main query candidate",
        "",
        "```sql",
        extracted.main_query.strip(),
        "```",
        "",
        "## SQL hints / rule signals",
        "",
    ]
    if extracted.sql_hints:
        for h in extracted.sql_hints:
            lines.append(f"- `{h}`")
    else:
        lines.append("- None")
    lines += [
        "",
        "## Next steps",
        "",
        "1. Run `nereids-on.sql` and paste the result into `evidence.actual_result`.",
        "2. Run `nereids-off.sql` and paste the result into `evidence.expected_result`.",
        "3. Run both EXPLAIN scripts and paste their output into `evidence.explain`.",
        "4. If Nereids on/off results are the same, set `evidence.reproduction.status` to `not_reproduced` and keep patching blocked.",
        "5. If issue/CI evidence is imported instead, set `evidence.reproduction.status` to `imported_from_issue` and keep human review required.",
    ]
    return "\n".join(lines) + "\n"


def collect_git_info(repo_dir: Path) -> Dict[str, str]:
    info: Dict[str, str] = {}
    try:
        branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(repo_dir), text=True).strip()
        info["branch"] = branch
    except Exception:
        pass
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_dir), text=True).strip()
        info["commit"] = commit
    except Exception:
        pass
    return info


@dataclass
class SQLRunResult:
    name: str
    sql_file: str
    output_file: str
    returncode: int
    ok: bool
    error_summary: str = ""


def build_mysql_command(args: argparse.Namespace) -> Tuple[List[str], Dict[str, str]]:
    cmd = [args.mysql_client, "-h", str(args.host), "-P", str(args.port), "-u", str(args.user)]
    if getattr(args, "batch", False):
        cmd.append("--batch")
        cmd.append("--raw")
    for extra in args.mysql_extra_arg or []:
        if extra:
            cmd.append(extra)
    env = os.environ.copy()
    if args.password:
        # Avoid putting the password on the command line where it appears in process listings.
        env["MYSQL_PWD"] = args.password
    return cmd, env


def summarize_error(output_text: str) -> str:
    lines = [line.strip() for line in output_text.splitlines() if line.strip()]
    for line in lines:
        if "ERROR " in line or line.lower().startswith("error"):
            return line[:500]
    return (lines[-1] if lines else "")[:500]


def run_sql_script(args: argparse.Namespace, sql_file: Path, output_file: Path, name: str) -> SQLRunResult:
    cmd, env = build_mysql_command(args)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with sql_file.open("rb") as stdin, output_file.open("wb") as stdout:
        proc = subprocess.run(cmd, stdin=stdin, stdout=stdout, stderr=subprocess.STDOUT, env=env, check=False)
    text = output_file.read_text(encoding="utf-8", errors="replace")
    ok = proc.returncode == 0 and "ERROR " not in text
    return SQLRunResult(
        name=name,
        sql_file=str(sql_file),
        output_file=str(output_file),
        returncode=proc.returncode,
        ok=ok,
        error_summary="" if ok else summarize_error(text),
    )


def normalize_result_for_compare(text: str) -> str:
    # Keep comparison conservative but remove harmless trailing whitespace.
    lines = [line.rstrip() for line in text.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines).strip()


def execute_generated_sql(args: argparse.Namespace, out_dir: Path) -> Tuple[List[SQLRunResult], str, str]:
    run_dir = out_dir / "output"
    scripts = [
        ("nereids_on", out_dir / "nereids-on.sql", run_dir / "nereids-on.out"),
        ("nereids_off", out_dir / "nereids-off.sql", run_dir / "nereids-off.out"),
        ("explain_nereids_on", out_dir / "explain-nereids-on.sql", run_dir / "explain-nereids-on.out"),
        ("explain_nereids_off", out_dir / "explain-nereids-off.sql", run_dir / "explain-nereids-off.out"),
    ]
    results: List[SQLRunResult] = []
    for name, sql_file, output_file in scripts:
        results.append(run_sql_script(args, sql_file, output_file, name))
    if not all(r.ok for r in results):
        return results, "environment_missing", "unknown"
    on_text = (run_dir / "nereids-on.out").read_text(encoding="utf-8", errors="replace")
    off_text = (run_dir / "nereids-off.out").read_text(encoding="utf-8", errors="replace")
    if normalize_result_for_compare(on_text) == normalize_result_for_compare(off_text):
        return results, "not_reproduced", "nereids_on_same_as_off"
    return results, "reproduced", "nereids_on_differs_from_off"


def read_optional_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def write_executed_evidence_yaml(
    path: Path,
    context: Dict[str, Any],
    extracted: ExtractedSQL,
    output_dir: Path,
    overwrite: bool,
    database: str,
    drop_database: bool,
    repo_dir: Path,
    args: argparse.Namespace,
    run_results: List[SQLRunResult],
    reproduction_status: str,
    result_comparison: str,
) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"Evidence file already exists: {path}. Use --force to overwrite.")
    suspected_rule = infer_suspected_rule(context, extracted)
    files = classify_suspected_files(context)
    git_info = collect_git_info(repo_dir)
    run_dir = output_dir / "output"
    on_result = read_optional_text(run_dir / "nereids-on.out")
    off_result = read_optional_text(run_dir / "nereids-off.out")
    explain_on = read_optional_text(run_dir / "explain-nereids-on.out")
    explain_off = read_optional_text(run_dir / "explain-nereids-off.out")
    failed = [r for r in run_results if not r.ok]

    lines: List[str] = []
    lines.append("evidence:")
    lines.append("  reproduction:")
    lines.append(f"    status: {reproduction_status}")
    lines.append("    source: executed_generated_sql")
    lines.append(f"    source_test: \"{extracted.source_test}\"")
    lines.append(f"    result_comparison: {result_comparison}")
    lines.append(f"    database: \"{database}\"")
    lines.append(f"    drop_database_before_run: {str(drop_database).lower()}")
    lines.append("    environment:")
    lines.append(f"      host: \"{args.host}\"")
    lines.append(f"      port: {args.port}")
    lines.append(f"      user: \"{args.user}\"")
    if git_info.get("branch"):
        lines.append(f"      branch: \"{git_info['branch']}\"")
    if git_info.get("commit"):
        lines.append(f"      commit: \"{git_info['commit']}\"")
    if reproduction_status == "reproduced":
        lines.append("    note: |")
        lines.append("      Nereids-on and Nereids-off results differ in this environment. Verify EXPLAIN before patching.")
    elif reproduction_status == "not_reproduced":
        lines.append("    note: |")
        lines.append("      Generated candidate SQL did not reproduce a wrong-result difference in this environment.")
    else:
        lines.append("    note: |")
        lines.append("      SQL execution failed or the current environment is not suitable. See execution_logs below.")
    if failed:
        lines.append("    failures:")
        for r in failed:
            lines.append(f"      - name: {r.name}")
            lines.append(f"        returncode: {r.returncode}")
            lines.append(f"        error: \"{r.error_summary.replace(chr(34), chr(39))}\"")
    lines.append("  execution_logs:")
    for r in run_results:
        lines.append(f"    {r.name}: \"{r.output_file}\"")
    lines.append("  minimal_reproduction_sql: |")
    lines.append(yaml_block("\n\n".join(ensure_semicolon(s) for s in build_mode_sql(extracted, "nereids_on", database=database, drop_database=drop_database)), 4).rstrip())
    lines.append("  expected_result: |")
    lines.append(yaml_block(off_result if off_result.strip() else "-- no output captured", 4).rstrip())
    lines.append("  actual_result: |")
    lines.append(yaml_block(on_result if on_result.strip() else "-- no output captured", 4).rstrip())
    lines.append("  explain:")
    lines.append("    nereids_on: |")
    lines.append(yaml_block(explain_on if explain_on.strip() else "-- no output captured", 6).rstrip())
    lines.append("    nereids_off: |")
    lines.append(yaml_block(explain_off if explain_off.strip() else "-- no output captured", 6).rstrip())
    lines.append("  investigation:")
    lines.append(f"    suspected_rule: \"{suspected_rule}\"")
    lines.append("    suspected_files:")
    for layer in ("primary", "supporting", "deferred_be"):
        lines.append(f"      {layer}:")
        if files[layer]:
            for p in files[layer]:
                lines.append(f"        - \"{p}\"")
        else:
            lines.append("        []")
    lines.append("    notes: |")
    if reproduction_status == "reproduced":
        lines.append("      Nereids on/off result outputs differ. Check EXPLAIN output to confirm whether the direct hint rule is involved before patching.")
    elif reproduction_status == "not_reproduced":
        lines.append("      Current environment did not reproduce the wrong result. Keep patching blocked unless issue/CI evidence is imported.")
    else:
        lines.append("      Execution failed in the current environment. Fix environment or import issue/CI evidence before patching.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_execution_report(report: EvidenceExtractionReport, extracted: ExtractedSQL, run_results: List[SQLRunResult], result_comparison: str) -> str:
    lines = [
        "# SQL Evidence Execution Report",
        "",
        f"- Version: `{report.version}`",
        f"- Reproduction status: `{report.reproduction_status}`",
        f"- Result comparison: `{result_comparison}`",
        f"- Source test: `{report.source_test}`",
        f"- Evidence file: `{report.output_evidence}`",
        "",
        "## Executed scripts",
        "",
    ]
    for r in run_results:
        status = "pass" if r.ok else "fail"
        lines.append(f"- `{r.name}` status=`{status}` returncode=`{r.returncode}`")
        lines.append(f"  - SQL: `{r.sql_file}`")
        lines.append(f"  - Output: `{r.output_file}`")
        if r.error_summary:
            lines.append(f"  - Error: {r.error_summary}")
    lines += [
        "",
        "## Interpretation",
        "",
    ]
    if report.reproduction_status == "reproduced":
        lines.append("Nereids-on and Nereids-off outputs differ. This is usable evidence, but EXPLAIN still needs to be reviewed before patching.")
    elif report.reproduction_status == "not_reproduced":
        lines.append("Nereids-on and Nereids-off outputs are the same in this environment. Keep patching blocked unless stronger external evidence is imported.")
    else:
        lines.append("At least one SQL script failed. The evidence file records environment_missing and points to the output logs.")
    return "\n".join(lines) + "\n"


@dataclass
class BatchCandidateResult:
    index: int
    source_test: str
    suite_name: str
    candidate_dir: str
    reproduction_status: str
    result_comparison: str
    main_query: str
    runs: List[SQLRunResult]
    query_attempts: List[Dict[str, Any]]


def prepare_sql_artifacts(extracted: ExtractedSQL, out_dir: Path, database: str, drop_database: bool) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    write_sql_file(out_dir / "candidate.sql", database_bootstrap(database, drop_database) + extracted.statements, f"-- Extracted from {extracted.source_test}\n-- Database: {database}")
    write_sql_file(out_dir / "database-bootstrap.sql", database_bootstrap(database, drop_database), f"-- Disposable database bootstrap for evidence collection\n-- Database: {database}")
    write_sql_file(out_dir / "nereids-on.sql", build_mode_sql(extracted, "nereids_on", database=database, drop_database=drop_database), "-- Collect actual result with Nereids enabled")
    write_sql_file(out_dir / "nereids-off.sql", build_mode_sql(extracted, "nereids_off", database=database, drop_database=drop_database), "-- Collect expected/baseline result with Nereids disabled")
    write_sql_file(out_dir / "explain-nereids-on.sql", build_mode_sql(extracted, "explain_on", database=database, drop_database=drop_database), "-- Collect EXPLAIN with Nereids enabled")
    write_sql_file(out_dir / "explain-nereids-off.sql", build_mode_sql(extracted, "explain_off", database=database, drop_database=drop_database), "-- Collect EXPLAIN with Nereids disabled")


def render_batch_execution_report(results: List[BatchCandidateResult], chosen: Optional[BatchCandidateResult], evidence_path: Path) -> str:
    lines = [
        "# SQL Evidence Batch Execution Report",
        "",
        f"- Version: `{VERSION}`",
        f"- Candidates executed: {len(results)}",
        f"- Evidence file: `{evidence_path}`",
        "",
        "## Reproduction matrix",
        "",
        "| # | status | comparison | source test |",
        "|---:|---|---|---|",
    ]
    for r in results:
        lines.append(f"| {r.index} | `{r.reproduction_status}` | `{r.result_comparison}` | `{r.source_test}` |")
    lines.append("")
    lines.append("## Decision")
    lines.append("")
    if chosen and chosen.reproduction_status == "reproduced":
        lines.append(f"Selected first reproduced candidate: `{chosen.source_test}`. Evidence YAML was written from this candidate.")
    elif chosen and chosen.reproduction_status == "not_reproduced":
        lines.append("No candidate reproduced the wrong result in this environment. Evidence YAML records `not_reproduced` from the highest-ranked executable non-environment-missing candidate; import issue/CI evidence before patching.")
    elif chosen:
        lines.append("No candidate reproduced the wrong result in this environment. Evidence YAML records the best available executable candidate, but it is not sufficient to patch; import issue/CI evidence before patching.")
    else:
        lines.append("No executable candidate result was produced.")
    lines.append("")
    lines.append("## Executed candidates")
    lines.append("")
    for r in results:
        lines.append(f"### {r.index}. `{r.source_test}`")
        lines.append(f"- Suite: `{r.suite_name or '(unknown)'}`")
        lines.append(f"- Status: `{r.reproduction_status}`")
        lines.append(f"- Result comparison: `{r.result_comparison}`")
        lines.append(f"- Candidate dir: `{r.candidate_dir}`")
        if r.query_attempts:
            lines.append("- Query attempts:")
            for a in r.query_attempts:
                lines.append(f"  - query `{a.get('query_index')}` status=`{a.get('status')}` comparison=`{a.get('comparison')}` score=`{a.get('query_score')}` mode=`{a.get('query_mode') or 'result_query'}`")
                lines.append(f"    - Dir: `{a.get('candidate_dir')}`")
                preview = str(a.get('query_preview') or '')
                if preview:
                    lines.append(f"    - Query: `{preview}`")
                errors = a.get('errors') or []
                if errors:
                    lines.append(f"    - Errors: `{'; '.join(str(e) for e in errors[:2])}`")
        lines.append("- Selected attempt runs:")
        for run in r.runs:
            status = "pass" if run.ok else "fail"
            lines.append(f"  - `{run.name}` status=`{status}` returncode=`{run.returncode}` output=`{run.output_file}`")
            if run.error_summary:
                lines.append(f"    - Error: {run.error_summary}")
        lines.append("")
    return "\n".join(lines) + "\n"


def run_all_candidates(args: argparse.Namespace) -> EvidenceExtractionReport:
    repo_dir = Path(args.repo_dir).expanduser().resolve()
    if not repo_dir.exists():
        raise FileNotFoundError(f"Repo dir not found: {repo_dir}")
    if not args.execute:
        raise ValueError("--execute-all-candidates requires --execute")
    context_path = Path(args.context_pack).expanduser().resolve()
    context = read_json(context_path)
    source_tests = choose_source_tests(context, args.source_test, args.max_candidates)
    root_out_dir = Path(args.output_dir).expanduser().resolve()
    root_out_dir.mkdir(parents=True, exist_ok=True)
    candidates_root = root_out_dir / "candidates"
    candidates_root.mkdir(parents=True, exist_ok=True)
    evidence_path = Path(args.output_evidence).expanduser().resolve()
    drop_database = not args.no_drop_database

    results: List[BatchCandidateResult] = []
    extracted_by_index: Dict[int, ExtractedSQL] = {}
    for idx, source_test in enumerate(source_tests, start=1):
        candidate_dir = candidates_root / safe_candidate_dir_name(idx, source_test)
        try:
            extracted = extract_sql_from_test(repo_dir, source_test)
        except Exception as exc:
            # Some regression suites are setup-only or use custom Groovy control flow that
            # cannot be converted into a standalone SQL evidence candidate. In batch mode
            # those should not abort the whole run; record and continue to the next candidate.
            candidate_dir.mkdir(parents=True, exist_ok=True)
            (candidate_dir / "skip-reason.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
            results.append(BatchCandidateResult(
                index=idx,
                source_test=source_test,
                suite_name="",
                candidate_dir=str(candidate_dir),
                reproduction_status="skipped_no_query",
                result_comparison="not_executed",
                main_query="",
                runs=[],
                query_attempts=[],
            ))
            continue
        base_db = args.database or default_database_name(extracted)
        database = f"{base_db}_{idx:02d}" if args.database else default_database_name(extracted)

        query_candidates = ranked_query_candidates(extracted, limit=8)
        if not query_candidates:
            candidate_dir.mkdir(parents=True, exist_ok=True)
            (candidate_dir / "skip-reason.txt").write_text("No query candidates after ranking\n", encoding="utf-8")
            results.append(BatchCandidateResult(
                index=idx,
                source_test=source_test,
                suite_name=extracted.suite_name,
                candidate_dir=str(candidate_dir),
                reproduction_status="skipped_no_query",
                result_comparison="not_executed",
                main_query="",
                runs=[],
                query_attempts=[],
            ))
            continue

        final_extracted: Optional[ExtractedSQL] = None
        final_runs: List[SQLRunResult] = []
        final_status = "environment_missing"
        final_comparison = "unknown"
        attempts: List[Dict[str, Any]] = []

        for q_idx, query in enumerate(query_candidates, start=1):
            attempt_extracted = extracted_with_main_query(extracted, query)
            attempt_dir = candidate_dir / f"query_{q_idx:02d}"
            prepare_sql_artifacts(attempt_extracted, attempt_dir, database, drop_database)
            run_results, reproduction_status, result_comparison = execute_generated_sql(args, attempt_dir)
            attempts.append({
                "query_index": q_idx,
                "status": reproduction_status,
                "comparison": result_comparison,
                "query_score": query_rank_score(query, source_test),
                "query_preview": re.sub(r"\\s+", " ", query).strip()[:240],
                "candidate_dir": str(attempt_dir),
                "errors": [r.error_summary for r in run_results if r.error_summary],
            })

            # Keep the latest attempt as a fallback, but stop at the first useful
            # candidate: either reproduced, or a fully executable not_reproduced.
            final_extracted = attempt_extracted
            final_runs = run_results
            final_status = reproduction_status
            final_comparison = result_comparison
            if reproduction_status in {"reproduced", "not_reproduced"}:
                break

        if final_extracted is None:
            final_extracted = extracted
        # Mirror the selected attempt artifacts at the candidate root for backward-compatible paths.
        prepare_sql_artifacts(final_extracted, candidate_dir, database, drop_database)
        extracted_by_index[idx] = final_extracted
        results.append(BatchCandidateResult(
            index=idx,
            source_test=source_test,
            suite_name=final_extracted.suite_name,
            candidate_dir=str(candidate_dir),
            reproduction_status=final_status,
            result_comparison=final_comparison,
            main_query=final_extracted.main_query,
            runs=final_runs,
            query_attempts=attempts,
        ))

    executable_results = [r for r in results if r.reproduction_status != "skipped_no_query"]
    chosen = next((r for r in executable_results if r.reproduction_status == "reproduced"), None)
    if chosen is None and executable_results:
        # Prefer a clean not_reproduced candidate over an environment failure for the final evidence file.
        chosen = next((r for r in executable_results if r.reproduction_status == "not_reproduced"), executable_results[0])
    if chosen is None:
        raise ValueError("No executable SQL candidate was found; all candidates were skipped")

    chosen_extracted = extracted_by_index[chosen.index]
    # Reuse the normal evidence writer for the selected candidate so patch_planner has a single standard evidence.yaml.
    write_executed_evidence_yaml(
        evidence_path, context, chosen_extracted, Path(chosen.candidate_dir), args.force,
        (args.database or default_database_name(chosen_extracted)) + (f"_{chosen.index:02d}" if args.database else ""),
        drop_database, repo_dir, args, chosen.runs, chosen.reproduction_status, chosen.result_comparison,
    )

    # Also write a matrix artifact with all candidate outcomes.
    matrix_json = {
        "version": VERSION,
        "candidates_executed": len(results),
        "selected_candidate_index": chosen.index,
        "selected_candidate_status": chosen.reproduction_status,
        "results": [asdict(r) for r in results],
    }
    (root_out_dir / "evidence-batch-execution-report.json").write_text(json.dumps(matrix_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (root_out_dir / "evidence-batch-execution-report.md").write_text(render_batch_execution_report(results, chosen, evidence_path), encoding="utf-8")

    report = EvidenceExtractionReport(
        version=VERSION,
        source_test=chosen.source_test,
        suite_name=chosen.suite_name,
        statements_count=len(chosen_extracted.statements),
        setup_statements_count=len(chosen_extracted.setup_statements),
        query_statements_count=len(chosen_extracted.query_statements),
        main_query=chosen_extracted.main_query,
        output_dir=str(root_out_dir),
        output_evidence=str(evidence_path),
        reproduction_status=chosen.reproduction_status,
        notes=[f"execute_all_candidates=true", f"candidates_executed={len(results)}", f"selected_candidate={chosen.source_test}"],
    )
    (root_out_dir / "evidence-extraction-report.json").write_text(json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding="utf-8")
    (root_out_dir / "evidence-extraction-report.md").write_text(render_report(report, chosen_extracted), encoding="utf-8")
    return report


def run(args: argparse.Namespace) -> EvidenceExtractionReport:
    repo_dir = Path(args.repo_dir).expanduser().resolve()
    if not repo_dir.exists():
        raise FileNotFoundError(f"Repo dir not found: {repo_dir}")
    context_path = Path(args.context_pack).expanduser().resolve()
    context = read_json(context_path)
    source_test = choose_source_test(context, args.source_test)
    extracted = extract_sql_from_test(repo_dir, source_test)
    database = args.database or default_database_name(extracted)
    drop_database = not args.no_drop_database

    out_dir = Path(args.output_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    write_sql_file(out_dir / "candidate.sql", database_bootstrap(database, drop_database) + extracted.statements, f"-- Extracted from {source_test}\n-- Database: {database}")
    write_sql_file(out_dir / "database-bootstrap.sql", database_bootstrap(database, drop_database), f"-- Disposable database bootstrap for evidence collection\n-- Database: {database}")
    write_sql_file(out_dir / "nereids-on.sql", build_mode_sql(extracted, "nereids_on", database=database, drop_database=drop_database), "-- Collect actual result with Nereids enabled")
    write_sql_file(out_dir / "nereids-off.sql", build_mode_sql(extracted, "nereids_off", database=database, drop_database=drop_database), "-- Collect expected/baseline result with Nereids disabled")
    write_sql_file(out_dir / "explain-nereids-on.sql", build_mode_sql(extracted, "explain_on", database=database, drop_database=drop_database), "-- Collect EXPLAIN with Nereids enabled")
    write_sql_file(out_dir / "explain-nereids-off.sql", build_mode_sql(extracted, "explain_off", database=database, drop_database=drop_database), "-- Collect EXPLAIN with Nereids disabled")

    evidence_path = Path(args.output_evidence).expanduser().resolve()
    run_results: List[SQLRunResult] = []
    result_comparison = "pending_execution"
    notes: List[str] = [f"database={database}", f"drop_database_before_run={drop_database}"]
    if args.execute:
        run_results, reproduction_status, result_comparison = execute_generated_sql(args, out_dir)
        write_executed_evidence_yaml(
            evidence_path, context, extracted, out_dir, args.force, database, drop_database,
            repo_dir, args, run_results, reproduction_status, result_comparison,
        )
        notes.append("execute mode; generated SQL was run through mysql client")
        notes.extend([f"{r.name}: {'ok' if r.ok else 'failed'}" for r in run_results])
    else:
        reproduction_status = "pending_execution"
        write_evidence_yaml(evidence_path, context, extracted, out_dir, args.force, database, drop_database)
        notes.insert(0, "extract-only mode; no Doris SQL was executed")

    report = EvidenceExtractionReport(
        version=VERSION,
        source_test=source_test,
        suite_name=extracted.suite_name,
        statements_count=len(extracted.statements),
        setup_statements_count=len(extracted.setup_statements),
        query_statements_count=len(extracted.query_statements),
        main_query=extracted.main_query,
        output_dir=str(out_dir),
        output_evidence=str(evidence_path),
        reproduction_status=reproduction_status,
        notes=notes,
    )
    (out_dir / "evidence-extraction-report.json").write_text(json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding="utf-8")
    if args.execute:
        (out_dir / "evidence-execution-report.md").write_text(render_execution_report(report, extracted, run_results, result_comparison), encoding="utf-8")
        (out_dir / "evidence-execution-report.json").write_text(json.dumps({
            "version": VERSION,
            "reproduction_status": reproduction_status,
            "result_comparison": result_comparison,
            "runs": [asdict(r) for r in run_results],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "evidence-extraction-report.md").write_text(render_report(report, extracted), encoding="utf-8")
    return report

def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract SQL candidates from context-pack regression tests and generate evidence.yaml skeleton.")
    parser.add_argument("--repo-dir", required=False, help="Doris/CirroData repository checkout")
    parser.add_argument("--context-pack", default=DEFAULT_CONTEXT_PACK, help="context-pack.json generated by context_pack.py")
    parser.add_argument("--source-test", default=None, help="Repo-relative regression test path to extract from. Defaults to best context-pack reading-order test.")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Directory for generated SQL candidate scripts")
    parser.add_argument("--output-evidence", default=DEFAULT_OUTPUT_EVIDENCE, help="Evidence YAML to write")
    parser.add_argument("--database", default=None, help="Disposable database name to create/use in generated SQL. Defaults to agent_evidence_<suite>.")
    parser.add_argument("--no-drop-database", action="store_true", help="Do not emit DROP DATABASE before CREATE/USE. By default a generated disposable database is reset before each script.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing output evidence file")
    parser.add_argument("--execute", action="store_true", help="Run generated SQL scripts with mysql client and write executed evidence.yaml")
    parser.add_argument("--execute-all-candidates", action="store_true", help="Execute the top N regression candidates from the context pack and generate a reproduction matrix")
    parser.add_argument("--max-candidates", type=int, default=5, help="Maximum regression candidates to execute with --execute-all-candidates")
    parser.add_argument("--mysql-client", default="mysql", help="mysql-compatible client executable")
    parser.add_argument("--host", default="127.0.0.1", help="Doris FE MySQL protocol host")
    parser.add_argument("--port", type=int, default=9030, help="Doris FE MySQL protocol port")
    parser.add_argument("--user", default="root", help="Doris user")
    parser.add_argument("--password", default=None, help="Doris password. Prefer MYSQL_PWD env or this option over interactive -p for automation.")
    parser.add_argument("--mysql-extra-arg", action="append", default=[], help="Extra argument passed to mysql client; may be repeated")
    parser.add_argument("--batch", action="store_true", help="Pass --batch --raw to mysql for easier result comparison")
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
        report = run_all_candidates(args) if args.execute_all_candidates else run(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"SQL evidence source: {report.source_test}")
    print(f"Generated SQL scripts: {report.output_dir}")
    print(f"Evidence skeleton: {report.output_evidence}")
    print(f"Reproduction status: {report.reproduction_status}")
    if args.execute_all_candidates:
        print(f"Batch execution report: {Path(report.output_dir) / 'evidence-batch-execution-report.md'}")
    elif args.execute:
        print(f"Execution report: {Path(report.output_dir) / 'evidence-execution-report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
