#!/usr/bin/env python3
"""
Build a lightweight repository index for Doris/CirroData-style repo-level coding.

This is intentionally a fast, dependency-light indexer. It does not replace clangd or
AST tooling. It creates a first-pass index that downstream tools can use for:
- selecting relevant files;
- selecting likely tests;
- building a task context pack;
- avoiding hard-coded, hand-maintained YAML file/test mappings.

Outputs under .generated/repo-index by default:
- files.jsonl: one record per source/config/doc/test file
- symbols.jsonl: lightweight class/function/symbol records extracted by regex
- tests.jsonl: test files/suites and suggested run commands
- summary.json: aggregate stats and module distribution

Examples:
  python3 scripts/build_repo_index.py --repo-dir ../doris
  python3 scripts/build_repo_index.py --repo-dir ../doris --output-dir .generated/repo-index
  python3 scripts/build_repo_index.py --repo-dir ../doris --max-file-size-kb 512
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

VERSION = "2026-07-01-v1.1-lightweight-repo-index"

DEFAULT_OUTPUT_DIR = ".generated/repo-index"

IGNORE_DIR_PARTS = {
    ".git",
    ".idea",
    ".vscode",
    ".gradle",
    ".mvn",
    "build",
    "output",
    "target",
    "dist",
    "thirdparty/installed",
    "thirdparty/src",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
}

SOURCE_EXTENSIONS = {
    ".java", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".hh",
    ".proto", ".thrift", ".groovy", ".py", ".sh", ".cmake", ".md",
    ".yaml", ".yml", ".xml", ".json", ".sql",
}

TEXT_EXTENSIONS = SOURCE_EXTENSIONS | {".txt", ".conf", ".properties"}

MODULE_RULES: List[Tuple[str, str]] = [
    ("fe/fe-core/src/main/java/org/apache/doris/nereids/", "Nereids"),
    ("fe/fe-core/src/main/java/org/apache/doris/analysis/", "SQLAnalysis"),
    ("fe/fe-core/src/main/java/org/apache/doris/planner/", "LegacyPlanner"),
    ("fe/fe-core/src/main/java/org/apache/doris/catalog/", "Catalog"),
    ("fe/fe-core/src/main/java/org/apache/doris/load/", "Load"),
    ("fe/", "FE"),
    ("be/src/vec/", "BEVectorizedFunctions"),
    ("be/src/pipeline/", "BEPipeline"),
    ("be/src/olap/", "StorageEngine"),
    ("be/src/runtime/", "BERuntime"),
    ("be/src/exec/", "BEExecution"),
    ("be/src/service/", "BEService"),
    ("be/", "BE"),
    ("cloud/", "Cloud"),
    ("gensrc/", "RPCAndIDL"),
    ("regression-test/", "RegressionTest"),
    ("docs/", "Docs"),
    ("tools/", "Tools"),
    ("pytest/", "Pytest"),
    ("docker/", "DeploymentAndTestEnvironment"),
    (".github/", "CI"),
    ("build-support/", "BuildAndRelease"),
    ("thirdparty/", "ThirdParty"),
]

TEST_PATH_HINTS = [
    "test/", "tests/", "src/test/", "regression-test/suites/", "pytest/"
]

TEST_NAME_PATTERNS = [
    re.compile(r"(^|[_./-])test($|[_./-])", re.I),
    re.compile(r"Test\.(java|cpp|cc|py)$"),
    re.compile(r"_test\.(cpp|cc|py|go)$"),
    re.compile(r"\.groovy$"),
]

SYMBOL_PATTERNS: Dict[str, List[Tuple[str, re.Pattern[str]]]] = {
    ".java": [
        ("class", re.compile(r"\b(?:public\s+|private\s+|protected\s+|abstract\s+|final\s+)*class\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("interface", re.compile(r"\binterface\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("enum", re.compile(r"\benum\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("method", re.compile(r"\b(?:public|private|protected|static|final|synchronized|abstract|native|default)\s+[<>, ?\[\]A-Za-z0-9_]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")),
    ],
    ".cpp": [
        ("function", re.compile(r"^[\w:\<\>~*&\s]+\s+([A-Za-z_][A-Za-z0-9_:~]*)\s*\([^;]*\)\s*(?:const\s*)?(?:noexcept\s*)?\{")),
        ("class", re.compile(r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("struct", re.compile(r"\bstruct\s+([A-Za-z_][A-Za-z0-9_]*)")),
    ],
    ".cc": [],
    ".c": [],
    ".h": [],
    ".hpp": [],
    ".proto": [
        ("message", re.compile(r"\bmessage\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("service", re.compile(r"\bservice\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("rpc", re.compile(r"\brpc\s+([A-Za-z_][A-Za-z0-9_]*)")),
    ],
    ".thrift": [
        ("service", re.compile(r"\bservice\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("struct", re.compile(r"\bstruct\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("enum", re.compile(r"\benum\s+([A-Za-z_][A-Za-z0-9_]*)")),
    ],
    ".py": [
        ("class", re.compile(r"^class\s+([A-Za-z_][A-Za-z0-9_]*)")),
        ("function", re.compile(r"^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")),
    ],
}
SYMBOL_PATTERNS[".cc"] = SYMBOL_PATTERNS[".cpp"]
SYMBOL_PATTERNS[".c"] = SYMBOL_PATTERNS[".cpp"]
SYMBOL_PATTERNS[".h"] = SYMBOL_PATTERNS[".cpp"]
SYMBOL_PATTERNS[".hpp"] = SYMBOL_PATTERNS[".cpp"]


@dataclass
class FileRecord:
    path: str
    extension: str
    size_bytes: int
    sha1: str
    module: str
    language: str
    is_test: bool
    test_type: Optional[str] = None
    tokens: List[str] = field(default_factory=list)
    symbols: List[str] = field(default_factory=list)


@dataclass
class SymbolRecord:
    name: str
    kind: str
    path: str
    line: int
    module: str
    language: str


@dataclass
class TestRecord:
    path: str
    test_type: str
    module: str
    related_modules: List[str]
    tokens: List[str]
    suggested_command: str
    tier: str
    confidence: str


def normalize_rel_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def should_ignore(rel_path: str) -> bool:
    parts = rel_path.split("/")
    for ignore in IGNORE_DIR_PARTS:
        if "/" in ignore:
            if rel_path.startswith(ignore.rstrip("/") + "/") or rel_path == ignore.rstrip("/"):
                return True
        elif ignore in parts:
            return True
    return False


def git_ls_files(repo_dir: Path) -> Optional[List[str]]:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_dir), "ls-files"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except Exception:
        return None
    files = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return files or None


def iter_repo_files(repo_dir: Path) -> Iterator[Path]:
    git_files = git_ls_files(repo_dir)
    if git_files is not None:
        for rel in git_files:
            if should_ignore(rel):
                continue
            path = repo_dir / rel
            if path.is_file():
                yield path
        return

    for path in repo_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = normalize_rel_path(path, repo_dir)
        if should_ignore(rel):
            continue
        yield path


def detect_module(rel_path: str) -> str:
    for prefix, module in MODULE_RULES:
        if rel_path.startswith(prefix):
            return module
    return "Unknown"


def detect_language(ext: str) -> str:
    return {
        ".java": "java",
        ".cpp": "cpp",
        ".cc": "cpp",
        ".cxx": "cpp",
        ".c": "c",
        ".h": "cpp-header",
        ".hpp": "cpp-header",
        ".hh": "cpp-header",
        ".proto": "protobuf",
        ".thrift": "thrift",
        ".groovy": "groovy",
        ".py": "python",
        ".sh": "shell",
        ".md": "markdown",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".xml": "xml",
        ".sql": "sql",
        ".cmake": "cmake",
    }.get(ext, "text")


def tokenize(text: str) -> List[str]:
    raw = re.split(r"[^A-Za-z0-9_]+", text.replace("-", "_"))
    out: List[str] = []
    for token in raw:
        if not token:
            continue
        split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", token).lower().split("_")
        out.extend([s for s in split if len(s) >= 2])
    seen = set()
    uniq = []
    for token in out:
        if token not in seen:
            seen.add(token)
            uniq.append(token)
    return uniq[:80]


def sha1_file(path: Path, max_bytes: Optional[int] = None) -> str:
    h = hashlib.sha1()
    with path.open("rb") as fh:
        if max_bytes is None:
            for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                h.update(chunk)
        else:
            h.update(fh.read(max_bytes))
    return h.hexdigest()


def is_test_file(rel_path: str) -> bool:
    lower = rel_path.lower()
    if any(hint in lower for hint in TEST_PATH_HINTS):
        return True
    return any(p.search(rel_path) for p in TEST_NAME_PATTERNS)


def detect_test_type(rel_path: str, ext: str) -> Optional[str]:
    lower = rel_path.lower()
    if lower.startswith("regression-test/suites/") or ext == ".groovy":
        return "regression"
    if lower.startswith("pytest/") or ext == ".py":
        return "python"
    if "/src/test/" in lower or ext == ".java":
        return "fe_unit"
    if lower.startswith("be/") and ext in {".cpp", ".cc", ".cxx"}:
        return "be_unit"
    if lower.startswith("cloud/"):
        return "cloud_unit"
    return "test"


def test_tier(test_type: str) -> str:
    return {
        "fe_unit": "fast",
        "be_unit": "fast",
        "cloud_unit": "fast",
        "python": "fast",
        "regression": "medium",
    }.get(test_type, "medium")


def suggested_test_command(rel_path: str, test_type: str) -> str:
    # Commands are intentionally conservative because local Doris setups differ.
    if test_type == "regression":
        if rel_path.endswith(".groovy"):
            return f"./run-regression-test.sh --run {rel_path}"
        return f"./run-regression-test.sh --run {rel_path}"
    if test_type == "fe_unit":
        cls = Path(rel_path).stem
        return f"./run-fe-ut.sh --run {cls}"
    if test_type == "be_unit":
        name = Path(rel_path).stem
        return f"./run-be-ut.sh --run {name}"
    if test_type == "cloud_unit":
        name = Path(rel_path).stem
        return f"./run-cloud-ut.sh --run {name}"
    if test_type == "python":
        return f"pytest {rel_path}"
    return f"# Run targeted test for {rel_path}"


def read_text_sample(path: Path, max_file_size_kb: int) -> Optional[str]:
    try:
        if path.stat().st_size > max_file_size_kb * 1024:
            return None
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None


def extract_symbols(rel_path: str, module: str, language: str, content: Optional[str]) -> List[SymbolRecord]:
    if not content:
        return []
    ext = Path(rel_path).suffix
    patterns = SYMBOL_PATTERNS.get(ext, [])
    records: List[SymbolRecord] = []
    for line_no, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("*"):
            continue
        for kind, pattern in patterns:
            match = pattern.search(stripped)
            if match:
                records.append(SymbolRecord(match.group(1), kind, rel_path, line_no, module, language))
                break
    return records[:200]


def build_index(repo_dir: Path, output_dir: Path, max_file_size_kb: int) -> Dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    file_records: List[FileRecord] = []
    symbol_records: List[SymbolRecord] = []
    test_records: List[TestRecord] = []

    for path in iter_repo_files(repo_dir):
        rel = normalize_rel_path(path, repo_dir)
        ext = path.suffix
        if ext not in TEXT_EXTENSIONS and ext not in SOURCE_EXTENSIONS:
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        module = detect_module(rel)
        language = detect_language(ext)
        content = read_text_sample(path, max_file_size_kb) if ext in TEXT_EXTENSIONS else None
        symbols = extract_symbols(rel, module, language, content)
        symbol_records.extend(symbols)
        symbol_names = [s.name for s in symbols[:30]]
        tokens = tokenize(rel + " " + " ".join(symbol_names))
        is_test = is_test_file(rel)
        test_type = detect_test_type(rel, ext) if is_test else None
        record = FileRecord(
            path=rel,
            extension=ext,
            size_bytes=size,
            sha1=sha1_file(path, max_bytes=1024 * 1024),
            module=module,
            language=language,
            is_test=is_test,
            test_type=test_type,
            tokens=tokens,
            symbols=symbol_names,
        )
        file_records.append(record)
        if is_test and test_type:
            related_modules = infer_related_modules_for_test(rel, module, tokens)
            test_records.append(TestRecord(
                path=rel,
                test_type=test_type,
                module=module,
                related_modules=related_modules,
                tokens=tokens,
                suggested_command=suggested_test_command(rel, test_type),
                tier=test_tier(test_type),
                confidence="medium" if test_type == "regression" else "low",
            ))

    write_jsonl(output_dir / "files.jsonl", [asdict(r) for r in file_records])
    write_jsonl(output_dir / "symbols.jsonl", [asdict(r) for r in symbol_records])
    write_jsonl(output_dir / "tests.jsonl", [asdict(r) for r in test_records])

    summary = build_summary(repo_dir, file_records, symbol_records, test_records)
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def infer_related_modules_for_test(rel_path: str, module: str, tokens: List[str]) -> List[str]:
    related = {module}
    joined = " ".join(tokens) + " " + rel_path.lower()
    hints = {
        "Nereids": ["nereids", "optimizer", "memo", "cascades"],
        "StorageEngine": ["olap", "tablet", "rowset", "segment", "compaction"],
        "BEExecution": ["exec", "pipeline", "runtime", "aggregate", "join"],
        "BEVectorizedFunctions": ["vec", "vectorized", "function", "agg"],
        "Load": ["stream", "routine", "broker", "load"],
        "Catalog": ["catalog", "metadata", "partition", "schema"],
        "Auth": ["auth", "privilege", "role", "user"],
        "Docs": ["docs", "document"],
    }
    for mod, words in hints.items():
        if any(w in joined for w in words):
            related.add(mod)
    return sorted(related)


def build_summary(repo_dir: Path, files: List[FileRecord], symbols: List[SymbolRecord], tests: List[TestRecord]) -> Dict[str, Any]:
    modules: Dict[str, Dict[str, int]] = {}
    for f in files:
        item = modules.setdefault(f.module, {"files": 0, "tests": 0, "symbols": 0})
        item["files"] += 1
        if f.is_test:
            item["tests"] += 1
    for s in symbols:
        modules.setdefault(s.module, {"files": 0, "tests": 0, "symbols": 0})["symbols"] += 1
    return {
        "version": VERSION,
        "repo_dir": str(repo_dir),
        "file_count": len(files),
        "symbol_count": len(symbols),
        "test_count": len(tests),
        "modules": modules,
    }


def write_jsonl(path: Path, records: Iterable[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build lightweight repo index for Doris/CirroData skill tooling.")
    parser.add_argument("--repo-dir", default=None, help="Path to Doris/CirroData repository checkout. Required unless --print-version is used.")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output index directory.")
    parser.add_argument("--max-file-size-kb", type=int, default=512, help="Max file size to scan for symbols.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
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
    if not repo_dir.exists():
        print(f"ERROR: repo dir does not exist: {repo_dir}", file=sys.stderr)
        return 2
    output_dir = Path(args.output_dir).expanduser().resolve()
    summary = build_index(repo_dir, output_dir, args.max_file_size_kb)
    print(f"Repo index built: {output_dir}")
    print(f"Files: {summary['file_count']}, symbols: {summary['symbol_count']}, tests: {summary['test_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
