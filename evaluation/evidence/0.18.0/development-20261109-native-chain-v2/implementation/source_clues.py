"""Conservative lexical source evidence, not an AST or semantic coverage proof."""
from __future__ import annotations

import re

TOKENS = re.compile(r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|(?P<string>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')')
SQL_TOKENS = re.compile(r'(?P<comment>--[^\n]*|/\*[\s\S]*?\*/)|(?P<string>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')')
ASSERTION = re.compile(r"\b(?:assert\w*|ASSERT_[A-Z_]+|EXPECT_[A-Z_]+|(?:order_)?qt_\w+)\s*\(")
STRENGTH = {"type_definition": 5, "function_definition": 5, "code_reference": 3,
            "assertion_reference": 4, "type_declaration": 2, "dependency_reference": 2,
            "string_reference": 1, "comment_reference": 0}


def source_clues(text: str, terms: list[str], *, test: bool, sql: bool = False) -> list[dict]:
    tokens = SQL_TOKENS if sql else TOKENS
    spans = list(tokens.finditer(text))
    code = tokens.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)
    records = []
    for term in terms:
        word = re.compile(r"\b" + re.escape(term) + r"\b")
        definitions = {}
        patterns = {
            "type_definition": (r"\b(?:class|struct|interface|enum(?:\s+class)?)\s+(" + re.escape(term)
                                + r")\b\s*(?:<[^;{}]*>)?\s*(?:final\s*)?(?:(?:extends|implements|:)\s*[^;{}]+)?\s*\{"),
            "type_declaration": r"\b(?:class|struct|interface|enum)\s+(" + re.escape(term) + r")\s*;",
            "function_definition": (
                r"(?m)^[ \t]*(?:(?:public|private|protected|static|final|virtual|inline|constexpr|synchronized)\s+)*"
                r"[\w:<>,*&\[\].]+\s+(?:\w+::)*(" + re.escape(term) + r")\s*\([^;{}]{0,400}\)"
                r"\s*(?:(?:const|noexcept|override|final)\s*)*(?:throws\s+[\w., ]+)?\s*\{"
            ),
        }
        for kind, pattern in patterns.items():
            for match in re.finditer(pattern, code):
                definitions[match.start(1)] = kind
        # Definitions are retained even when many earlier references exist.
        positions = sorted(set(definitions) | {match.start() for match in list(word.finditer(text))[:16]})
        per_term = []
        for offset in positions:
            line_start = text.rfind("\n", 0, offset) + 1
            line_end = text.find("\n", offset)
            line_end = len(text) if line_end < 0 else line_end
            line = text[line_start:line_end]
            dependency = re.match(r"\s*(?:#\s*include\b[^\n]*|import\s+[^;\n]+;?)", line)
            token = next((span for span in spans if span.start() <= offset < span.end()), None)
            if offset in definitions:
                kind = definitions[offset]
            elif token and token.lastgroup == "comment":
                kind = "comment_reference"
            elif dependency and offset-line_start < dependency.end():
                kind = "dependency_reference"
            elif (test and token is None and ASSERTION.search(code[line_start:line_end])
                  and re.match(r'\s*(?:\(|::|\.)', code[offset + len(term):line_end])):
                kind = "assertion_reference"
            elif token:
                kind = "string_reference"
            else:
                kind = "code_reference"
            per_term.append({"term": term, "kind": kind, "line": text.count("\n", 0, offset) + 1,
                             "confidence": "lexical_only"})
        per_term.sort(key=lambda item: (-STRENGTH[item["kind"]], item["line"]))
        records.extend(per_term[:6])
    return records


def clue_strength(clues: list[dict]) -> int:
    return max((STRENGTH[item["kind"]] for item in clues), default=0)


def operation_symbols(text: str, tokens: list[str]) -> list[str]:
    """Discover matching native names from this blob, never a predefined file/symbol map."""
    code = TOKENS.sub(lambda match: re.sub(r"[^\n]", " ", match.group()), text)
    names = set(re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(", code))
    matches = []
    for name in sorted(names):
        split = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
        parts = set(split.lower().split("_"))
        if parts & set(tokens):
            matches.append(name)
    return matches[:16]
