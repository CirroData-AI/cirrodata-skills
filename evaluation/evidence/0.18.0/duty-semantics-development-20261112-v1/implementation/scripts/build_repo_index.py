#!/usr/bin/env python3
"""
Build a repository index for Doris/CirroData-style repo-level coding.

v2 adds optional tree-sitter extraction while preserving the v1 JSONL schema.
It is safe by default: if tree-sitter is not installed or parsing fails, it falls
back to regex extraction.

Outputs under .generated/repo-index by default:
- files.jsonl: one record per source/config/doc/test file
- symbols.jsonl: class/function/method/service records
- tests.jsonl: test files/suites and suggested run commands
- relations.jsonl: lexical registration/navigation anchors, bound with the same tree
- summary.json: aggregate stats and extraction-method distribution

Examples:
  python3 scripts/build_repo_index.py --print-version
  python3 scripts/build_repo_index.py --repo-dir ../doris
  python3 scripts/build_repo_index.py --repo-dir ../doris --enable-tree-sitter
  python3 scripts/build_repo_index.py --repo-dir ../doris --enable-tree-sitter --tree-sitter-languages java cpp python

Optional dependency:
  pip install tree-sitter tree-sitter-language-pack

Notes:
- tree-sitter is used only for symbol extraction. File/test selection and output
  format remain compatible with v1.
- Java/C++/Python are supported by the optional AST path. Proto/Thrift/Groovy
  continue to use regex/rule extraction.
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
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

VERSION = "2026-11-12-v2.29-written-java-supertype-clauses"
DEFAULT_OUTPUT_DIR = ".generated/repo-index"

IGNORE_DIR_PARTS = {
    ".git", ".idea", ".vscode", ".gradle", ".mvn",
    "build", "output", "target", "dist",
    "thirdparty/installed", "thirdparty/src",
    "node_modules", "venv", ".venv", "__pycache__",
}

SOURCE_EXTENSIONS = {
    ".java", ".cpp", ".cc", ".cxx", ".c", ".h", ".hpp", ".hh",
    ".proto", ".thrift", ".groovy", ".py", ".sh", ".cmake", ".md",
    ".yaml", ".yml", ".xml", ".json", ".sql", ".g4",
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

TEST_PATH_HINTS = ["test/", "tests/", "src/test/", "regression-test/suites/", "pytest/"]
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
for ext in (".cc", ".c", ".cxx", ".h", ".hpp", ".hh"):
    SYMBOL_PATTERNS[ext] = SYMBOL_PATTERNS[".cpp"]

TREE_SITTER_EXT_LANGUAGE = {
    ".java": "java",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".py": "python",
}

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
    extraction_method: str = "regex"

@dataclass
class SymbolRecord:
    name: str
    kind: str
    path: str
    line: int
    module: str
    language: str
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    container: Optional[str] = None
    signature: Optional[str] = None
    extraction_method: str = "regex"
    retrieval_role: Optional[str] = None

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
    extraction_method: str = "rule"
    registration_anchors: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class TreeSitterStatus:
    enabled: bool
    available: bool
    provider: Optional[str]
    languages_requested: List[str]
    languages_available: List[str]
    warning: Optional[str] = None

class TreeSitterExtractor:
    def __init__(self, enabled: bool, requested_languages: Sequence[str]) -> None:
        self.enabled = enabled
        self.requested = sorted(set(requested_languages))
        self.parsers: Dict[str, Any] = {}
        self.provider: Optional[str] = None
        self.warning: Optional[str] = None
        self.parse_error_count = 0
        self.parse_error_examples: List[str] = []
        if enabled:
            self._load_parsers()

    def _load_parsers(self) -> None:
        # Prefer tree_sitter_languages because it exposes get_parser(language).
        get_parser: Optional[Callable[[str], Any]] = None
        provider = None
        try:
            from tree_sitter_languages import get_parser as tsl_get_parser  # type: ignore
            get_parser = tsl_get_parser
            provider = "tree_sitter_languages"
        except Exception as exc1:
            try:
                from tree_sitter_language_pack import get_parser as pack_get_parser  # type: ignore
                get_parser = pack_get_parser
                provider = "tree_sitter_language_pack"
            except Exception as exc2:
                self.warning = (
                    "tree-sitter provider not available. Install with: "
                    "pip install tree-sitter tree-sitter-language-pack. "
                    f"Errors: {exc1}; {exc2}"
                )
                return
        self.provider = provider
        for lang in self.requested:
            try:
                self.parsers[lang] = get_parser(lang)  # type: ignore[misc]
            except Exception as exc:
                if self.warning:
                    self.warning += f"; parser unavailable for {lang}: {exc}"
                else:
                    self.warning = f"parser unavailable for {lang}: {exc}"

    def status(self) -> TreeSitterStatus:
        return TreeSitterStatus(
            enabled=self.enabled,
            available=bool(self.parsers),
            provider=self.provider,
            languages_requested=self.requested,
            languages_available=sorted(self.parsers.keys()),
            warning=self._combined_warning(),
        )


    def _combined_warning(self) -> Optional[str]:
        parts: List[str] = []
        if self.warning:
            parts.append(self.warning)
        if self.parse_error_count:
            parts.append(f"tree-sitter parse/extract errors: {self.parse_error_count}; examples: " + " | ".join(self.parse_error_examples[:3]))
        return "; ".join(parts) if parts else None

    def _maybe_call(self, value: Any) -> Any:
        """Return value or value() for tree-sitter API variants exposing methods."""
        try:
            return value() if callable(value) else value
        except TypeError:
            return value
        except Exception:
            return value

    def _node_type(self, node: Any) -> str:
        """Return a node type across tree-sitter provider variants.

        Official tree_sitter.Node exposes `.type`. Some language-pack builds /
        wrapper objects expose `.kind` instead. In the user's Python 3.14 +
        tree_sitter_language_pack environment, parsing succeeds but `.type` can
        be empty, which makes every AST node unclassifiable and forces regex
        fallback. Prefer `.type` when non-empty, then fall back to `.kind` and
        a few other common names.
        """
        for attr in ("type", "kind", "node_type", "grammar_name"):
            try:
                value = self._maybe_call(getattr(node, attr, None))
            except Exception:
                value = None
            if isinstance(value, bytes):
                value = value.decode("utf-8", errors="ignore")
            if value is not None:
                text = str(value).strip()
                if text and text not in {"None", "<built-in method type>"}:
                    return text
        return ""

    def _node_point(self, node: Any, attr: str) -> Any:
        return self._maybe_call(getattr(node, attr, (0, 0)))

    def _tree_root_node(self, tree_or_node: Any) -> Any:
        """Return root node across tree-sitter/tree-sitter-language-pack variants.

        Some wrappers expose Tree.root_node as a property, some as a method, and
        some parser helpers can return a Node-like object directly. v2.5 assumed
        a property, which can accidentally index a method object and yield an
        empty debug tree.
        """
        root = getattr(tree_or_node, "root_node", None)
        if root is not None:
            root = self._maybe_call(root)
            if root is not None:
                return root
        return tree_or_node

    def _point_row(self, point: Any) -> int:
        # tree-sitter <0.25 returns tuples; >=0.25 returns Point(row=..., column=...).
        point = self._maybe_call(point)
        row = getattr(point, "row", None)
        if row is not None:
            return int(row)
        try:
            return int(point[0])
        except Exception:
            return 0

    def _parse_tree(self, rel_path: str, content: str) -> Optional[Tuple[str, Any, Any]]:
        ts_lang = TREE_SITTER_EXT_LANGUAGE.get(Path(rel_path).suffix)
        if not ts_lang or ts_lang not in self.parsers:
            return None
        parser = self.parsers[ts_lang]
        source_bytes = content.encode("utf-8", errors="ignore")
        source_for_tree: Any = source_bytes
        try:
            tree = parser.parse(source_bytes)
        except TypeError as first_exc:
            # tree_sitter_language_pack with tree-sitter 0.26 can expose a
            # parser wrapper whose parse() expects str, while the official
            # tree_sitter.Parser expects bytes. Support both.
            if "bytes" in str(first_exc) and "str" in str(first_exc):
                source_for_tree = content
                tree = parser.parse(content)
            else:
                raise
        return ts_lang, self._tree_root_node(tree), source_for_tree

    def extract(self, rel_path: str, module: str, language: str, content: Optional[str]) -> Optional[List[SymbolRecord]]:
        if not self.enabled or not content:
            return None
        try:
            parsed = self._parse_tree(rel_path, content)
            if parsed is None:
                return None
            ts_lang, root_node, source_for_tree = parsed
            records = self._extract_from_tree(ts_lang, root_node, source_for_tree, rel_path, module, language)
            return records[:400]
        except Exception as exc:
            self.parse_error_count += 1
            if len(self.parse_error_examples) < 3:
                self.parse_error_examples.append(f"{rel_path}: {type(exc).__name__}: {exc}")
            return None

    def debug_tree(self, rel_path: str, content: str, max_depth: int = 6, max_nodes: int = 500) -> str:
        if not self.enabled:
            return "ERROR: tree-sitter is not enabled. Pass --enable-tree-sitter."
        parsed = self._parse_tree(rel_path, content)
        if parsed is None:
            return f"ERROR: no tree-sitter parser for file: {rel_path}"
        ts_lang, root_node, source_for_tree = parsed
        lines: List[str] = []
        lines.append(f"# Tree-sitter debug for {rel_path}")
        lines.append(f"language: {ts_lang}")
        lines.append(f"provider: {self.provider}")
        lines.append(f"root_object_type: {type(root_node).__name__}")
        lines.append(f"root_node_type: {self._node_type(root_node)}")
        lines.append("")
        count = 0

        def snippet(node: Any) -> str:
            text = self._text(source_for_tree, node).strip().replace("\n", " ")
            text = re.sub(r"\s+", " ", text)
            return text[:120]

        def visit(node: Any, depth: int = 0) -> None:
            nonlocal count
            if count >= max_nodes or depth > max_depth:
                return
            node_type = self._node_type(node)
            named = self._maybe_call(getattr(node, "is_named", None))
            try:
                named_text = f" named={bool(named)}" if named is not None else ""
            except Exception:
                named_text = ""
            line_start = self._point_row(self._node_point(node, "start_point")) + 1
            line_end = self._point_row(self._node_point(node, "end_point")) + 1
            kind = self._classify_node_kind(ts_lang, node_type, self._text(source_for_tree, node))
            derived = self._derive_name_from_text(ts_lang, kind, source_for_tree, node) if kind else None
            extra = f" kind={kind}" if kind else ""
            if derived:
                extra += f" name={derived}"
            lines.append("  " * depth + f"- {node_type}{named_text} lines={line_start}-{line_end}{extra} text={snippet(node)!r}")
            count += 1
            for child in self._children(node):
                visit(child, depth + 1)

        visit(root_node)
        if count >= max_nodes:
            lines.append(f"\n# Truncated at {max_nodes} nodes. Use --tree-sitter-debug-max-nodes to increase.")
        return "\n".join(lines)

    def _text(self, source: Any, node: Any) -> str:
        # Prefer node.text when available because it handles provider-specific
        # source representation. Fall back to slicing bytes/str.
        raw = self._maybe_call(getattr(node, "text", None))
        if isinstance(raw, bytes):
            return raw.decode("utf-8", errors="ignore")
        if isinstance(raw, str):
            return raw
        try:
            start_byte = self._maybe_call(getattr(node, "start_byte", 0))
            end_byte = self._maybe_call(getattr(node, "end_byte", 0))
            chunk = source[start_byte:end_byte]
        except Exception:
            return ""
        if isinstance(chunk, bytes):
            return chunk.decode("utf-8", errors="ignore")
        return str(chunk)

    def _name_node(self, node: Any) -> Any:
        try:
            child = node.child_by_field_name("name")
            if child is not None:
                return child
        except Exception:
            pass
        for child in getattr(node, "children", []) or []:
            if self._node_type(child) in {"identifier", "field_identifier", "type_identifier", "scoped_identifier"}:
                return child
        return None

    def _signature(self, source: Any, node: Any) -> str:
        text = self._text(source, node).strip()
        first = text.split("{", 1)[0].strip()
        first = re.sub(r"\s+", " ", first)
        return first[:300]

    def _int_attr(self, obj: Any, attr: str) -> Optional[int]:
        try:
            value = self._maybe_call(getattr(obj, attr, None))
            if value is None:
                return None
            return int(value)
        except Exception:
            return None

    def _indexed_child(self, node: Any, method_name: str, index: int) -> Any:
        try:
            method = getattr(node, method_name, None)
            if method is None:
                return None
            return method(index) if callable(method) else None
        except Exception:
            return None

    def _valid_child(self, child: Any) -> bool:
        if child is None:
            return False
        # In some tree_sitter_language_pack/tree-sitter 0.26 combinations,
        # `.children` can expose placeholder nodes with empty kind and empty
        # text. Prefer indexed child APIs and filter unusable placeholders.
        try:
            if self._node_type(child):
                return True
        except Exception:
            pass
        try:
            raw = self._maybe_call(getattr(child, "text", None))
            if isinstance(raw, (bytes, str)) and raw:
                return True
        except Exception:
            pass
        return False

    def _children(self, node: Any) -> List[Any]:
        """Return tree-sitter node children across provider/API variants.

        tree-sitter 0.26 can expose reliable indexed APIs (`child(i)`,
        `named_child(i)`) while `.children` / `.named_children` may return
        placeholder nodes in some language-pack builds. Prefer indexed APIs,
        then fall back to list properties and TreeCursor.
        """
        # Prefer named_child(i), which avoids punctuation/comment placeholder
        # nodes and is stable across grammars when available.
        for count_attr, child_method in (("named_child_count", "named_child"), ("child_count", "child")):
            count = self._int_attr(node, count_attr)
            if count and count > 0:
                out: List[Any] = []
                for i in range(count):
                    child = self._indexed_child(node, child_method, i)
                    if self._valid_child(child):
                        out.append(child)
                if out:
                    return out

        for attr in ("named_children", "children"):
            value = getattr(node, attr, None)
            if value is None:
                continue
            try:
                items = value() if callable(value) else value
                out = [item for item in list(items or []) if self._valid_child(item)]
                if out:
                    return out
            except Exception:
                continue
        # Cursor fallback. This is slower but robust and only used when direct
        # child access is unavailable.
        try:
            cursor = node.walk()
            out: List[Any] = []
            if cursor.goto_first_child():
                while True:
                    child = cursor.node
                    if self._valid_child(child):
                        out.append(child)
                    if not cursor.goto_next_sibling():
                        break
            return out
        except Exception:
            return []

    def _classify_node_kind(self, ts_lang: str, node_type: str, node_text: str) -> Optional[str]:
        """Classify a node as a symbol-bearing node.

        The exact node type names differ slightly across grammars/providers, so
        this method handles both canonical names and conservative generic names.
        """
        if ts_lang == "java":
            exact = {
                "class_declaration": "class",
                "interface_declaration": "interface",
                "enum_declaration": "enum",
                "method_declaration": "method",
                "constructor_declaration": "constructor",
                "record_declaration": "class",
            }
            if node_type in exact:
                return exact[node_type]
            # Generic fallback for providers exposing wrapper/declaration names.
            if "class" in node_type and "declaration" in node_type:
                return "class"
            if "interface" in node_type and "declaration" in node_type:
                return "interface"
            if "enum" in node_type and "declaration" in node_type:
                return "enum"
            if "method" in node_type and "declaration" in node_type:
                return "method"
            if "constructor" in node_type and "declaration" in node_type:
                return "constructor"
        elif ts_lang in {"cpp", "c"}:
            exact = {
                "function_definition": "function",
                "class_specifier": "class",
                "struct_specifier": "struct",
                "namespace_definition": "namespace",
                "template_declaration": None,
            }
            if node_type in exact:
                return exact[node_type]
            if "function" in node_type and ("definition" in node_type or "declaration" in node_type):
                return "function"
            if "class" in node_type and ("specifier" in node_type or "declaration" in node_type):
                return "class"
            if "struct" in node_type and ("specifier" in node_type or "declaration" in node_type):
                return "struct"
            if "namespace" in node_type and ("definition" in node_type or "declaration" in node_type):
                return "namespace"
        elif ts_lang == "python":
            exact = {"class_definition": "class", "function_definition": "function"}
            if node_type in exact:
                return exact[node_type]
            if node_type.endswith("definition") and node_text.lstrip().startswith("class "):
                return "class"
            if node_type.endswith("definition") and node_text.lstrip().startswith("def "):
                return "function"
        return None

    def _extract_from_tree(self, ts_lang: str, root: Any, source: Any, rel_path: str, module: str, language: str) -> List[SymbolRecord]:
        records: List[SymbolRecord] = []
        container_stack: List[str] = []
        container_kinds = {"class", "interface", "enum", "struct", "namespace"}

        def visit(node: Any, depth: int = 0) -> None:
            node_type = self._node_type(node)
            node_text = self._text(source, node)
            kind = self._classify_node_kind(ts_lang, node_type, node_text)
            pushed = False
            if kind:
                name_node = self._name_node(node)
                name = self._text(source, name_node).strip() if name_node is not None else ""
                if not name or kind in {"function", "method", "constructor"}:
                    name = self._derive_name_from_text(ts_lang, kind, source, node) or name
                # Avoid emitting anonymous/invalid symbols.
                if name and re.match(r"^[A-Za-z_~][A-Za-z0-9_:.$~]*$", name):
                    line_start = self._point_row(self._node_point(node, "start_point")) + 1
                    line_end = self._point_row(self._node_point(node, "end_point")) + 1
                    container = "::".join(container_stack) if container_stack else None
                    records.append(SymbolRecord(
                        name=name,
                        kind=kind,
                        path=rel_path,
                        line=line_start,
                        module=module,
                        language=language,
                        line_start=line_start,
                        line_end=line_end,
                        container=container,
                        signature=self._signature(source, node),
                        extraction_method="tree-sitter",
                    ))
                    if kind in container_kinds:
                        container_stack.append(name)
                        pushed = True
            # Avoid pathological traversal on generated/very deeply nested code.
            if depth < 512:
                for child in self._children(node):
                    visit(child, depth + 1)
            if pushed:
                container_stack.pop()

        visit(root)
        return records

    def _derive_name_from_text(self, ts_lang: str, kind: str, source: Any, node: Any) -> Optional[str]:
        """Derive a symbol name from node text when child_by_field_name('name')
        is unavailable or provider-specific. This is intentionally conservative
        and only uses the local declaration node text, not whole-file regex.
        """
        sig = self._signature(source, node)
        if not sig:
            return None

        patterns: List[re.Pattern[str]] = []
        if ts_lang == "java":
            if kind == "class":
                patterns.append(re.compile(r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "interface":
                patterns.append(re.compile(r"\binterface\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "enum":
                patterns.append(re.compile(r"\benum\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind in {"method", "constructor"}:
                # Java method/constructor declaration up to the body.
                before_paren = sig.split("(", 1)[0].strip()
                if before_paren:
                    token = before_paren.split()[-1].strip()
                    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", token):
                        return token
        elif ts_lang in {"cpp", "c"}:
            if kind == "class":
                patterns.append(re.compile(r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "struct":
                patterns.append(re.compile(r"\bstruct\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "namespace":
                patterns.append(re.compile(r"\bnamespace\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "function":
                return self._derive_cpp_function_name(source, node)
        elif ts_lang == "python":
            if kind == "class":
                patterns.append(re.compile(r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)"))
            elif kind == "function":
                patterns.append(re.compile(r"\bdef\s+([A-Za-z_][A-Za-z0-9_]*)"))

        for pattern in patterns:
            match = pattern.search(sig)
            if match:
                return match.group(1)
        return None

    def _derive_cpp_function_name(self, source: Any, node: Any) -> Optional[str]:
        sig = self._signature(source, node)
        before_paren = sig.split("(", 1)[0].strip()
        if not before_paren:
            return None
        token = before_paren.split()[-1]
        token = token.strip("*&")
        # Drop trailing return type tokens and keep qualified identifiers.
        if not re.match(r"^[A-Za-z_~][A-Za-z0-9_:~]*$", token):
            return None
        return token or None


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
        ".java": "java", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".c": "c",
        ".h": "cpp-header", ".hpp": "cpp-header", ".hh": "cpp-header",
        ".proto": "protobuf", ".thrift": "thrift", ".groovy": "groovy", ".py": "python",
        ".sh": "shell", ".md": "markdown", ".yaml": "yaml", ".yml": "yaml",
        ".xml": "xml", ".json": "json", ".sql": "sql", ".cmake": "cmake",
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
    return uniq[:120]


def extract_callable_identifiers(text: str, max_items: int = 1024) -> List[str]:
    """Extract compound call identifiers from source, SQL, and test bodies.

    Paths and declared symbols alone cannot connect a generic regression suite
    such as fold_constant_string_arithmatic.groovy to a function named inside
    its SQL text. Keeping only compound call names provides that relationship
    without turning the repository index into a full-text index.
    """
    found: List[str] = []
    seen = set()
    for match in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", text):
        normalized = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", match.group(1)).lower()
        normalized = re.sub(r"_+", "_", normalized).strip("_")
        candidates = [normalized]
        for prefix in ("function_", "test_"):
            if normalized.startswith(prefix):
                candidates.append(normalized[len(prefix):])
        for candidate in candidates:
            if "_" not in candidate or len(candidate) < 5 or candidate in seen:
                continue
            seen.add(candidate)
            found.append(candidate)
            if len(found) >= max_items:
                return found
    return found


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
    if "/src/test/" in lower or (ext == ".java" and lower.endswith("test.java")):
        return "fe_unit"
    if lower.startswith("be/") and ext in {".cpp", ".cc", ".cxx"}:
        return "be_unit"
    if lower.startswith("cloud/"):
        return "cloud_unit"
    return "test"


def test_tier(test_type: str) -> str:
    return {"fe_unit": "fast", "be_unit": "fast", "cloud_unit": "fast", "python": "fast", "regression": "medium"}.get(test_type, "medium")


def suggested_test_command(rel_path: str, test_type: str) -> str:
    if test_type == "regression":
        suite_dir = str(Path(rel_path).parent).replace("\\", "/")
        return f"./run-regression-test.sh --run -d {suite_dir} -s {Path(rel_path).stem}"
    if test_type == "fe_unit":
        return f"./run-fe-ut.sh --run {Path(rel_path).stem}"
    if test_type == "be_unit":
        return f"./run-be-ut.sh --run --filter={Path(rel_path).stem}.*"
    if test_type == "cloud_unit":
        return f"./run-cloud-ut.sh --run {Path(rel_path).stem}"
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


def extract_symbols_regex(rel_path: str, module: str, language: str, content: Optional[str]) -> List[SymbolRecord]:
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
                records.append(SymbolRecord(
                    name=match.group(1), kind=kind, path=rel_path, line=line_no,
                    module=module, language=language, line_start=line_no, line_end=line_no,
                    signature=stripped[:300], extraction_method="regex",
                ))
                break
    # Add missing Groovy and multiline native helper declarations without
    # treating call sites, prototypes or names in literals as definitions.
    from cirrodata_skills.helper_declarations import declarations
    from cirrodata_skills.symbol_roles import NAVIGATION_ONLY
    seen = {(record.name, record.line) for record in records}
    for row in declarations(content, ext):
        if (row['name'], row['line']) not in seen:
            seen.add((row['name'], row['line']))
            records.append(SymbolRecord(name=row['name'], kind=row['kind'], path=rel_path, line=row['line'],
                module=module, language=language, line_start=row['line'], line_end=row['line_end'],
                signature=row['signature'], extraction_method='regex', retrieval_role=NAVIGATION_ONLY))
    return records[:200]


def extract_symbols(
    rel_path: str,
    module: str,
    language: str,
    content: Optional[str],
    ts_extractor: TreeSitterExtractor,
    fallback_regex: bool,
) -> Tuple[List[SymbolRecord], str]:
    ast_records = ts_extractor.extract(rel_path, module, language, content)
    if ast_records:
        return ast_records, "tree-sitter"
    if fallback_regex:
        return extract_symbols_regex(rel_path, module, language, content), "regex"
    return [], "none"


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


def build_index(
    repo_dir: Path,
    output_dir: Path,
    max_file_size_kb: int,
    enable_tree_sitter: bool,
    tree_sitter_languages: Sequence[str],
    fallback_regex: bool,
) -> Dict[str, Any]:
    repo_dir = repo_dir.expanduser().resolve()
    output_dir = output_dir.expanduser().resolve()
    try:
        from cirrodata_skills.index_binding import repository_identity, bind_index, IndexBindingError
    except ModuleNotFoundError:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from cirrodata_skills.index_binding import repository_identity, bind_index, IndexBindingError
    try:
        before = repository_identity(repo_dir)
    except IndexBindingError:
        before = None  # Debug-only output; bound consumers reject it.
    output_dir.mkdir(parents=True, exist_ok=True)
    file_records: List[FileRecord] = []
    symbol_records: List[SymbolRecord] = []
    test_records: List[TestRecord] = []
    ts_extractor = TreeSitterExtractor(enable_tree_sitter, tree_sitter_languages)
    tracked = None
    blobs = {}
    relation_records = []
    from cirrodata_skills.relation_index import extract_anchors, resolve_anchors
    if before:
        result = subprocess.run(['git', '--no-replace-objects', '-C', str(repo_dir), 'ls-files', '-z'],
                                capture_output=True, check=True)
        tracked = {name.decode('utf-8') for name in result.stdout.split(b'\0') if name}
        tree = subprocess.run(['git', '--no-replace-objects', '-C', str(repo_dir), 'ls-tree', '-r', '-z', before['head_sha']], capture_output=True, check=True)
        for row in tree.stdout.split(b'\0'):
            if row:
                metadata, name = row.split(b'\t', 1)
                mode, kind, blob = metadata.split()
                if mode in (b'100644', b'100755') and kind == b'blob':
                    blobs[name.decode()] = blob.decode()

    for path in iter_repo_files(repo_dir):
        rel = normalize_rel_path(path, repo_dir)
        if path.is_symlink() or (tracked is not None and rel not in tracked):
            continue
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
        if rel in blobs:
            relation_records.extend(extract_anchors(rel, content or '', blobs[rel], complete=content is not None))
            if content is None:
                relation_records.append({'kind': 'inspection_gap', 'key': '', 'path': rel, 'line': 1,
                                         'blob_id': blobs[rel], 'symbol': '', 'confidence': 'uninspected', 'source_complete': False})
        symbols, extraction_method = extract_symbols(rel, module, language, content, ts_extractor, fallback_regex)
        symbol_records.extend(symbols)
        # Supplementary declarations remain available in symbols.jsonl, but
        # must not leak into file/test tokens or inferred test-domain hints.
        symbol_names = [s.name for s in symbols if s.retrieval_role is None][:40]
        call_identifiers = extract_callable_identifiers(content or "")
        tokens = list(dict.fromkeys(call_identifiers + tokenize(rel + " " + " ".join(symbol_names))))
        test_flag = is_test_file(rel)
        test_type = detect_test_type(rel, ext) if test_flag else None
        file_records.append(FileRecord(
            path=rel,
            extension=ext,
            size_bytes=size,
            sha1=sha1_file(path, max_bytes=1024 * 1024),
            module=module,
            language=language,
            is_test=test_flag,
            test_type=test_type,
            tokens=tokens,
            symbols=symbol_names,
            extraction_method=extraction_method,
        ))
        if test_flag and test_type:
            from cirrodata_skills.test_registration_navigation import registrations
            related_modules = infer_related_modules_for_test(rel, module, tokens)
            confidence = "medium" if test_type == "regression" else "low"
            if extraction_method == "tree-sitter":
                confidence = "medium" if confidence == "low" else "high"
            test_records.append(TestRecord(
                path=rel,
                test_type=test_type,
                module=module,
                related_modules=related_modules,
                tokens=tokens,
                suggested_command=suggested_test_command(rel, test_type),
                tier=test_tier(test_type),
                confidence=confidence,
                extraction_method="tree-sitter" if extraction_method == "tree-sitter" else "rule",
                registration_anchors=registrations(content or '') if ext in ('.cpp','.cc','.hpp','.h') else [],
            ))

    write_jsonl(output_dir / "files.jsonl", [asdict(r) for r in file_records])
    write_jsonl(output_dir / "symbols.jsonl", [
        {key: value for key, value in asdict(r).items() if key != 'retrieval_role' or value is not None}
        for r in symbol_records])
    write_jsonl(output_dir / "tests.jsonl", [asdict(r) for r in test_records])
    navigation_stats = {}
    write_jsonl(output_dir / "relations.jsonl", resolve_anchors(relation_records, indexed_files=blobs,
        source_reader=lambda relative, remaining: read_text_sample(
            repo_dir / relative, min(max_file_size_kb, remaining/1024)),
        navigation_stats=navigation_stats))
    summary = build_summary(repo_dir, file_records, symbol_records, test_records, ts_extractor.status())
    summary['member_navigation'] = navigation_stats
    from cirrodata_skills.cmake_navigation import GLOB_PATTERN_LIMIT, GLOB_FILE_LIMIT
    summary['dependency_navigation'] = {
        'glob_candidates_per_pattern':GLOB_PATTERN_LIMIT,
        'glob_candidates_per_cmake_file':GLOB_FILE_LIMIT,
        'glob_source':'bound_git_tree_regular_blobs_only',
        'build_configuration_evaluated':False,'rpc_runtime_dispatch_resolved':False,
        'rpc_basis':'explicit_generic_service_override_and_body_signatures'}
    summary['repository_binding'] = bind_index(repo_dir, output_dir, before, producer=VERSION, config={
        'max_file_size_kb': max_file_size_kb, 'enable_tree_sitter': enable_tree_sitter,
        'tree_sitter_languages': sorted(tree_sitter_languages), 'fallback_regex': fallback_regex,
        'relation_index_version': 1})
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def build_summary(repo_dir: Path, files: List[FileRecord], symbols: List[SymbolRecord], tests: List[TestRecord], ts_status: TreeSitterStatus) -> Dict[str, Any]:
    modules: Dict[str, Dict[str, int]] = {}
    extraction_methods: Dict[str, int] = {}
    symbol_methods: Dict[str, int] = {}
    for f in files:
        item = modules.setdefault(f.module, {"files": 0, "tests": 0, "symbols": 0})
        item["files"] += 1
        if f.is_test:
            item["tests"] += 1
        extraction_methods[f.extraction_method] = extraction_methods.get(f.extraction_method, 0) + 1
    for s in symbols:
        modules.setdefault(s.module, {"files": 0, "tests": 0, "symbols": 0})["symbols"] += 1
        symbol_methods[s.extraction_method] = symbol_methods.get(s.extraction_method, 0) + 1
    return {
        "version": VERSION,
        "repo_dir": str(repo_dir),
        "file_count": len(files),
        "symbol_count": len(symbols),
        "test_count": len(tests),
        "modules": modules,
        "extraction_methods": extraction_methods,
        "symbol_extraction_methods": symbol_methods,
        "tree_sitter": asdict(ts_status),
    }


def write_jsonl(path: Path, records: Iterable[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for record in records:
            fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build repo index for Doris/CirroData skill tooling.")
    parser.add_argument("--repo-dir", default=None, help="Path to Doris/CirroData repository checkout. Required unless --print-version is used.")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output index directory.")
    parser.add_argument("--max-file-size-kb", type=int, default=512, help="Max file size to scan for symbols.")
    parser.add_argument("--enable-tree-sitter", action="store_true", help="Use optional tree-sitter AST extraction for supported languages.")
    parser.add_argument("--tree-sitter-languages", nargs="*", default=["java", "cpp", "python"], help="Tree-sitter languages to enable. Default: java cpp python.")
    parser.add_argument("--tree-sitter-debug-file", default=None, help="Repo-relative file path to print a tree-sitter AST sample and exit.")
    parser.add_argument("--tree-sitter-debug-output", default=None, help="Optional output path for --tree-sitter-debug-file. Defaults to stdout.")
    parser.add_argument("--tree-sitter-debug-max-depth", type=int, default=6, help="Max AST depth to print for --tree-sitter-debug-file.")
    parser.add_argument("--tree-sitter-debug-max-nodes", type=int, default=500, help="Max AST nodes to print for --tree-sitter-debug-file.")
    parser.add_argument("--no-fallback-regex", action="store_true", help="Do not fall back to regex extraction when tree-sitter is unavailable or unsupported.")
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
    if args.tree_sitter_debug_file:
        if not args.enable_tree_sitter:
            print("ERROR: --tree-sitter-debug-file requires --enable-tree-sitter", file=sys.stderr)
            return 2
        rel_debug = args.tree_sitter_debug_file.strip().lstrip("/")
        debug_path = repo_dir / rel_debug
        if not debug_path.exists() or not debug_path.is_file():
            print(f"ERROR: debug file does not exist: {debug_path}", file=sys.stderr)
            return 2
        content = read_text_sample(debug_path, args.max_file_size_kb)
        if content is None:
            print(f"ERROR: debug file is too large or unreadable: {debug_path}", file=sys.stderr)
            return 2
        ts_extractor = TreeSitterExtractor(True, args.tree_sitter_languages)
        debug_text = ts_extractor.debug_tree(
            rel_debug,
            content,
            max_depth=args.tree_sitter_debug_max_depth,
            max_nodes=args.tree_sitter_debug_max_nodes,
        )
        if args.tree_sitter_debug_output:
            out = Path(args.tree_sitter_debug_output).expanduser().resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(debug_text + "\n", encoding="utf-8")
            print(f"Tree-sitter debug written to: {out}")
        else:
            print(debug_text)
        if ts_extractor.status().warning:
            print(f"Tree-sitter warning: {ts_extractor.status().warning}", file=sys.stderr)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    summary = build_index(
        repo_dir=repo_dir,
        output_dir=output_dir,
        max_file_size_kb=args.max_file_size_kb,
        enable_tree_sitter=args.enable_tree_sitter,
        tree_sitter_languages=args.tree_sitter_languages,
        fallback_regex=not args.no_fallback_regex,
    )
    print(f"Repo index built: {output_dir}")
    provenance = summary.get('repository_binding', {}).get('status', 'unbound')
    print(f"Index provenance: {provenance}")
    if provenance != 'bound':
        print('WARNING: INDEX_UNBOUND_DEBUG_ONLY; rebuild from a clean Git checkout before workflow consumption.', file=sys.stderr)
    print(f"Files: {summary['file_count']}, symbols: {summary['symbol_count']}, tests: {summary['test_count']}")
    ts = summary.get("tree_sitter", {})
    if args.enable_tree_sitter:
        print(f"Tree-sitter available: {ts.get('available')} provider: {ts.get('provider')}")
        if ts.get("warning"):
            print(f"Tree-sitter warning: {ts.get('warning')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
