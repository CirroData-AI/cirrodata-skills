#!/usr/bin/env python3
"""
Build a lightweight git history co-change index for Doris/CirroData repo-level coding.

The goal is to learn which test files/suites historically change together with code files,
so select_tests.py can prefer tests that have real repository evidence instead of relying
only on static path rules.

Outputs:
  <output-dir>/history-commits.jsonl      per-commit summarized changes
  <output-dir>/history-test-map.jsonl     source-pattern -> test-pattern co-change edges
  <output-dir>/history-file-test-map.jsonl source-file -> test-file co-change edges
  <output-dir>/history-summary.json       summary and parameters

This script intentionally does not require GitHub API or network access. It only uses the
local git repository history.
"""
from __future__ import annotations

import argparse
import collections
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Counter, DefaultDict, Dict, Iterable, List, Optional, Sequence, Set, Tuple

VERSION = "2026-07-01-v1-history-cochange-index"

DEFAULT_OUTPUT_DIR = ".generated/repo-index"

TEST_PATH_HINTS = (
    "regression-test/suites/",
    "regression-test/",
    "be/test/",
    "/test/",
    "src/test/",
    "pytest/",
    "tests/",
    "test/",
)

DOC_PATH_HINTS = (
    "docs/", "README", "readme", ".md", ".mdx"
)

GENERATED_PATH_HINTS = (
    "generated", "gen_cpp", "gen_java", "target/generated", "build/", "output/"
)

CODE_EXTENSIONS = (
    ".java", ".cpp", ".cc", ".c", ".h", ".hpp", ".proto", ".thrift", ".py", ".groovy", ".cmake"
)

TEST_EXTENSIONS = (
    ".java", ".cpp", ".cc", ".h", ".hpp", ".groovy", ".py", ".sql"
)

MODULE_PREFIXES = [
    ("fe/fe-core/src/main/java/org/apache/doris/nereids/", "nereids"),
    ("fe/fe-core/src/main/java/org/apache/doris/analysis/", "fe-analysis"),
    ("fe/fe-core/src/main/java/org/apache/doris/planner/", "fe-planner"),
    ("fe/fe-core/src/main/java/org/apache/doris/catalog/", "catalog-metadata"),
    ("fe/fe-core/src/main/java/org/apache/doris/load/", "load"),
    ("fe/", "fe"),
    ("be/src/vec/aggregate_functions/", "be-vectorized-aggregate"),
    ("be/src/vec/functions/", "be-vectorized-functions"),
    ("be/src/vec/", "be-vectorized"),
    ("be/src/pipeline/", "be-pipeline"),
    ("be/src/runtime/", "be-runtime"),
    ("be/src/olap/", "storage-engine"),
    ("be/src/", "be"),
    ("cloud/", "cloud"),
    ("gensrc/thrift/", "thrift"),
    ("gensrc/proto/", "proto"),
    ("regression-test/", "regression-test"),
    ("docs/", "docs"),
    ("pytest/", "pytest"),
    ("tools/", "tools"),
]

KEYWORD_RULES = [
    ("nereids", ["nereids", "optimizer", "cascades", "memo", "rewrite", "rule"]),
    ("aggregate", ["aggregate", "aggregation", "count_distinct", "count distinct", "distinct"]),
    ("join", ["join", "semi", "anti", "hash_join"]),
    ("load", ["load", "stream_load", "routine_load", "broker_load"]),
    ("storage", ["tablet", "rowset", "segment", "compaction", "delete_bitmap"]),
    ("auth", ["auth", "privilege", "permission", "role"]),
    ("catalog", ["catalog", "metadata", "partition", "schema"]),
    ("cloud", ["cloud", "meta_service", "recycler"]),
]


@dataclass
class CommitSummary:
    commit: str
    subject: str
    author_time: str
    code_files: List[str]
    test_files: List[str]
    doc_files: List[str]
    other_files: List[str]
    modules: List[str]


@dataclass
class CochangeEdge:
    source_pattern: str
    test_pattern: str
    confidence: float
    support: int
    source_commits: int
    test_commits: int
    lift: float
    score: float
    method: str
    sample_commits: List[str]
    source_examples: List[str]
    test_examples: List[str]
    modules: List[str]


def run_git(repo_dir: Path, args: Sequence[str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(repo_dir), text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def write_jsonl(path: Path, rows: Iterable[Dict[str, Any]]) -> int:
    count = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
            count += 1
    return count


def unique_preserve(items: Iterable[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for item in items:
        if not item:
            continue
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def normalize_path(path: str) -> str:
    return path.strip().replace("\\", "/").lstrip("./")


def is_test_file(path: str) -> bool:
    lower = path.lower()
    if any(h in lower for h in TEST_PATH_HINTS):
        if lower.endswith(TEST_EXTENSIONS) or "/suites/" in lower or lower.endswith(".groovy"):
            return True
    name = os.path.basename(lower)
    return bool(re.search(r"(^test_|_test\.|test.*\.(java|cpp|cc|py)$|.*test\.(java|cpp|cc|py)$)", name))


def is_doc_file(path: str) -> bool:
    lower = path.lower()
    return any(h.lower() in lower for h in DOC_PATH_HINTS)


def is_generated_or_vendor(path: str) -> bool:
    lower = path.lower()
    if any(h in lower for h in GENERATED_PATH_HINTS):
        return True
    if lower.startswith("thirdparty/") or lower.startswith("contrib/"):
        return True
    return False


def is_code_file(path: str) -> bool:
    lower = path.lower()
    if is_test_file(path) or is_doc_file(path):
        return False
    return lower.endswith(CODE_EXTENSIONS) or lower.endswith(("cmakelists.txt", "pom.xml"))


def module_for_path(path: str) -> str:
    for prefix, module in MODULE_PREFIXES:
        if path.startswith(prefix):
            return module
    first = path.split("/", 1)[0] if path else "unknown"
    return first or "unknown"


def path_to_pattern(path: str) -> str:
    """Convert a concrete file/suite path to a stable co-change pattern."""
    path = normalize_path(path)
    if path.startswith("regression-test/suites/"):
        parts = path.split("/")
        if len(parts) >= 4:
            return "/".join(parts[:4]) + "/**"
        return "regression-test/suites/**"
    if path.startswith("be/test/"):
        parts = path.split("/")
        if len(parts) >= 3:
            return "/".join(parts[:3]) + "/**"
        return "be/test/**"
    if path.startswith("pytest/"):
        parts = path.split("/")
        if len(parts) >= 2:
            return "/".join(parts[:2]) + "/**"
        return "pytest/**"
    # For code, group by meaningful package/directory granularity.
    if path.startswith("fe/fe-core/src/main/java/"):
        parts = path.split("/")
        # fe/fe-core/src/main/java/org/apache/doris/<component>/...
        if len(parts) >= 8:
            return "/".join(parts[:8]) + "/**"
        return "fe/fe-core/src/main/java/**"
    if path.startswith("be/src/"):
        parts = path.split("/")
        if len(parts) >= 3:
            return "/".join(parts[:3]) + "/**"
        return "be/src/**"
    if path.startswith("cloud/"):
        parts = path.split("/")
        if len(parts) >= 3:
            return "/".join(parts[:3]) + "/**"
        return "cloud/**"
    if path.startswith("gensrc/"):
        parts = path.split("/")
        if len(parts) >= 2:
            return "/".join(parts[:2]) + "/**"
        return "gensrc/**"
    parent = str(Path(path).parent).replace("\\", "/")
    if parent == ".":
        return path
    return parent.rstrip("/") + "/**"


def extract_keywords(paths: Iterable[str], subject: str = "") -> Set[str]:
    blob = " ".join(list(paths) + [subject]).lower().replace("-", "_")
    out: Set[str] = set()
    for label, words in KEYWORD_RULES:
        if any(w in blob for w in words):
            out.add(label)
    return out


def git_commit_list(repo_dir: Path, max_commits: int, since: Optional[str], until: Optional[str], first_parent: bool) -> List[str]:
    args = ["log", "--format=%H"]
    if max_commits > 0:
        args.append(f"-n{max_commits}")
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if first_parent:
        args.append("--first-parent")
    out = run_git(repo_dir, args)
    return [line.strip() for line in out.splitlines() if line.strip()]


def read_commit(repo_dir: Path, commit: str, max_files_per_commit: int, include_generated: bool) -> Optional[CommitSummary]:
    meta = run_git(repo_dir, ["show", "--no-patch", "--format=%H%x01%ct%x01%s", commit]).strip()
    parts = meta.split("\x01", 2)
    if len(parts) != 3:
        return None
    sha, author_time, subject = parts
    changed = run_git(repo_dir, ["diff-tree", "--no-commit-id", "--name-only", "-r", commit])
    paths = [normalize_path(p) for p in changed.splitlines() if p.strip()]
    if not include_generated:
        paths = [p for p in paths if not is_generated_or_vendor(p)]
    if not paths:
        return None
    if max_files_per_commit > 0 and len(paths) > max_files_per_commit:
        # Giant mechanical commits are bad evidence for test selection.
        return None

    code_files: List[str] = []
    test_files: List[str] = []
    doc_files: List[str] = []
    other_files: List[str] = []
    for path in paths:
        if is_test_file(path):
            test_files.append(path)
        elif is_doc_file(path):
            doc_files.append(path)
        elif is_code_file(path):
            code_files.append(path)
        else:
            other_files.append(path)

    modules = unique_preserve(module_for_path(p) for p in code_files + test_files)
    return CommitSummary(
        commit=sha,
        subject=subject,
        author_time=author_time,
        code_files=unique_preserve(code_files),
        test_files=unique_preserve(test_files),
        doc_files=unique_preserve(doc_files),
        other_files=unique_preserve(other_files),
        modules=modules,
    )


def build_indexes(commits: List[CommitSummary], min_support: int, max_edges: int) -> Tuple[List[CochangeEdge], List[Dict[str, Any]], Dict[str, Any]]:
    source_commits: Counter[str] = collections.Counter()
    test_commits: Counter[str] = collections.Counter()
    pair_support: Counter[Tuple[str, str]] = collections.Counter()
    pair_samples: DefaultDict[Tuple[str, str], List[str]] = collections.defaultdict(list)
    source_examples: DefaultDict[str, Counter[str]] = collections.defaultdict(collections.Counter)
    test_examples: DefaultDict[str, Counter[str]] = collections.defaultdict(collections.Counter)
    pair_modules: DefaultDict[Tuple[str, str], Counter[str]] = collections.defaultdict(collections.Counter)

    file_pair_support: Counter[Tuple[str, str]] = collections.Counter()
    file_pair_samples: DefaultDict[Tuple[str, str], List[str]] = collections.defaultdict(list)

    commits_with_code = 0
    commits_with_tests = 0
    commits_with_both = 0

    for item in commits:
        source_patterns = unique_preserve(path_to_pattern(p) for p in item.code_files)
        test_patterns = unique_preserve(path_to_pattern(p) for p in item.test_files)
        if item.code_files:
            commits_with_code += 1
        if item.test_files:
            commits_with_tests += 1
        if item.code_files and item.test_files:
            commits_with_both += 1
        if not source_patterns or not test_patterns:
            continue

        for sp in source_patterns:
            source_commits[sp] += 1
            for ex in item.code_files:
                if fnmatch.fnmatch(ex, sp.replace("**", "*")) or ex.startswith(sp.rstrip("**")):
                    source_examples[sp][ex] += 1
        for tp in test_patterns:
            test_commits[tp] += 1
            for ex in item.test_files:
                if fnmatch.fnmatch(ex, tp.replace("**", "*")) or ex.startswith(tp.rstrip("**")):
                    test_examples[tp][ex] += 1

        for sp in source_patterns:
            for tp in test_patterns:
                key = (sp, tp)
                pair_support[key] += 1
                if len(pair_samples[key]) < 8:
                    pair_samples[key].append(item.commit[:12])
                for mod in item.modules:
                    pair_modules[key][mod] += 1

        # Concrete file-to-test map. Limit to avoid combinatorial explosion.
        if len(item.code_files) <= 20 and len(item.test_files) <= 20:
            for sf in item.code_files:
                for tf in item.test_files:
                    key2 = (sf, tf)
                    file_pair_support[key2] += 1
                    if len(file_pair_samples[key2]) < 5:
                        file_pair_samples[key2].append(item.commit[:12])

    total = max(1, len(commits))
    edges: List[CochangeEdge] = []
    for (sp, tp), support in pair_support.items():
        if support < min_support:
            continue
        source_count = source_commits[sp]
        test_count = test_commits[tp]
        confidence = support / max(1, source_count)
        expected = (source_count / total) * (test_count / total)
        observed = support / total
        lift = observed / expected if expected > 0 else 0.0
        # Score balances confidence, support and lift without letting huge suites dominate.
        score = confidence * 0.55 + min(1.0, support / 20.0) * 0.25 + min(3.0, lift) / 3.0 * 0.20
        modules = [m for m, _ in pair_modules[(sp, tp)].most_common(5)]
        edges.append(CochangeEdge(
            source_pattern=sp,
            test_pattern=tp,
            confidence=round(confidence, 4),
            support=support,
            source_commits=source_count,
            test_commits=test_count,
            lift=round(lift, 4),
            score=round(score, 4),
            method="git_cochange",
            sample_commits=pair_samples[(sp, tp)],
            source_examples=[p for p, _ in source_examples[sp].most_common(5)],
            test_examples=[p for p, _ in test_examples[tp].most_common(5)],
            modules=modules,
        ))

    edges.sort(key=lambda e: (e.score, e.support, e.confidence), reverse=True)
    if max_edges > 0:
        edges = edges[:max_edges]

    file_edges: List[Dict[str, Any]] = []
    for (sf, tf), support in file_pair_support.most_common(max_edges if max_edges > 0 else None):
        if support < min_support:
            continue
        file_edges.append({
            "source_file": sf,
            "test_file": tf,
            "support": support,
            "method": "git_file_cochange",
            "sample_commits": file_pair_samples[(sf, tf)],
            "source_module": module_for_path(sf),
            "test_module": module_for_path(tf),
        })

    summary = {
        "commits_scanned": len(commits),
        "commits_with_code": commits_with_code,
        "commits_with_tests": commits_with_tests,
        "commits_with_code_and_tests": commits_with_both,
        "source_patterns": len(source_commits),
        "test_patterns": len(test_commits),
        "pattern_edges": len(edges),
        "file_edges": len(file_edges),
    }
    return edges, file_edges, summary


def render_markdown(edges: List[CochangeEdge], summary: Dict[str, Any], limit: int = 30) -> str:
    lines = [
        "# History Test Map Report",
        "",
        f"- Version: `{VERSION}`",
        f"- Commits scanned: {summary.get('commits_scanned', 0)}",
        f"- Commits with code and tests: {summary.get('commits_with_code_and_tests', 0)}",
        f"- Pattern edges: {summary.get('pattern_edges', 0)}",
        "",
        "## Top co-change edges",
        "",
    ]
    for edge in edges[:limit]:
        lines.append(f"- `{edge.source_pattern}` -> `{edge.test_pattern}`")
        lines.append(f"  - score={edge.score}, confidence={edge.confidence}, support={edge.support}, lift={edge.lift}")
        if edge.modules:
            lines.append(f"  - modules: {', '.join(edge.modules)}")
        if edge.sample_commits:
            lines.append(f"  - sample commits: {', '.join(edge.sample_commits[:5])}")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build git history co-change index for dynamic test selection.")
    parser.add_argument("--repo-dir", default=None, help="Path to Doris/CirroData git checkout. Required unless --print-version is used.")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output directory. Default: .generated/repo-index")
    parser.add_argument("--max-commits", type=int, default=2000, help="Maximum commits to scan. Use 0 for all reachable commits.")
    parser.add_argument("--since", default=None, help="Only scan commits after this date, e.g. '18 months ago' or '2024-01-01'.")
    parser.add_argument("--until", default=None, help="Only scan commits before this date.")
    parser.add_argument("--first-parent", action="store_true", help="Only scan first-parent history.")
    parser.add_argument("--max-files-per-commit", type=int, default=120, help="Skip huge mechanical commits above this file count. 0 disables limit.")
    parser.add_argument("--min-support", type=int, default=2, help="Minimum co-change commit count for an edge.")
    parser.add_argument("--max-edges", type=int, default=5000, help="Maximum edges to write. 0 means no limit.")
    parser.add_argument("--include-generated", action="store_true", help="Include generated/vendor/build files in history analysis.")
    parser.add_argument("--report", default=None, help="Optional markdown report path. Default: <output-dir>/history-test-map-report.md")
    parser.add_argument("--print-version", action="store_true", help="Print version and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    if not args.repo_dir:
        print("ERROR: --repo-dir is required unless --print-version is used", file=sys.stderr)
        return 2

    repo_dir = Path(args.repo_dir).expanduser().resolve()
    if not (repo_dir / ".git").exists():
        print(f"ERROR: not a git repository: {repo_dir}", file=sys.stderr)
        return 2

    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    commits_raw = git_commit_list(repo_dir, args.max_commits, args.since, args.until, args.first_parent)
    commit_rows: List[CommitSummary] = []
    skipped = 0
    for idx, commit in enumerate(commits_raw, 1):
        try:
            row = read_commit(repo_dir, commit, args.max_files_per_commit, args.include_generated)
        except Exception as exc:
            skipped += 1
            continue
        if row is None:
            skipped += 1
            continue
        commit_rows.append(row)

    edges, file_edges, summary_core = build_indexes(commit_rows, args.min_support, args.max_edges)

    commits_path = output_dir / "history-commits.jsonl"
    edge_path = output_dir / "history-test-map.jsonl"
    file_edge_path = output_dir / "history-file-test-map.jsonl"
    summary_path = output_dir / "history-summary.json"
    report_path = Path(args.report).expanduser().resolve() if args.report else output_dir / "history-test-map-report.md"

    commit_count = write_jsonl(commits_path, (asdict(row) for row in commit_rows))
    edge_count = write_jsonl(edge_path, (asdict(edge) for edge in edges))
    file_edge_count = write_jsonl(file_edge_path, file_edges)

    summary = {
        "version": VERSION,
        "repo_dir": str(repo_dir),
        "output_dir": str(output_dir),
        "parameters": {
            "max_commits": args.max_commits,
            "since": args.since,
            "until": args.until,
            "first_parent": args.first_parent,
            "max_files_per_commit": args.max_files_per_commit,
            "min_support": args.min_support,
            "max_edges": args.max_edges,
            "include_generated": args.include_generated,
        },
        "git_commits_requested": len(commits_raw),
        "git_commits_indexed": commit_count,
        "git_commits_skipped": skipped,
        **summary_core,
        "outputs": {
            "history_commits": str(commits_path),
            "history_test_map": str(edge_path),
            "history_file_test_map": str(file_edge_path),
            "report": str(report_path),
        },
    }
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report_path.write_text(render_markdown(edges, summary), encoding="utf-8")

    print(f"History index built: {output_dir}")
    print(f"Commits indexed: {commit_count}, skipped: {skipped}")
    print(f"Pattern edges: {edge_count}, file edges: {file_edge_count}")
    print(f"Report written to: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
