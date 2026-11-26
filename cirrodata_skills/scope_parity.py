"""Bound literal/column parity plan, with an implementation citation on each side."""

import re
from decimal import Decimal
from pathlib import PurePosixPath
from .localization_review import tree_text
from .qualification import QualificationError


def require(value, message):
    if not value:
        raise QualificationError(message)


def layer(path):
    p = PurePosixPath(path)
    if any(
        part.lower()
        in {"test", "tests", "docs", "examples", "benchmark", "benchmarks", "testdata"}
        for part in p.parts
    ):
        return None
    if re.fullmatch(r"fe/[^/]+/src/main/java/.+\.java", path):
        return "fe"
    if path.startswith("be/src/") and p.suffix in {".cc", ".cpp", ".c", ".h", ".hpp"}:
        return "be"
    return None


def bind(repo, base, proposal, citations, tests):
    if proposal is None:
        return None
    require(
        set(proposal) - {"control"}
        == {
            "fe",
            "be",
            "table",
            "column",
            "operand",
            "expression",
            "suite",
            "literal_tag",
            "column_tag",
            "faulty_rows",
            "setup_sql",
        },
        "invalid parity fields",
    )
    for side in ("fe", "be"):
        item = proposal[side]
        require(
            layer(item["path"]) == side
            and re.fullmatch(r"[A-Za-z_]\w*", item["symbol"]),
            "FE and BE executable production citations required",
        )
        refs = [x for x in citations if x["path"] == item["path"]]
        require(len(refs) == 1, "each execution owner must have a reviewed citation")
        ref = refs[0]
        _, text = tree_text(repo, base, item["path"])
        # Strip comments and strings before matching the named call/declaration and body.
        code = re.sub(
            r'/\*.*?(?:\*/|\Z)|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
            lambda m: "\n" * m.group().count("\n"),
            text,
            flags=re.S,
        )
        excerpt = "\n".join(code.splitlines()[ref["line_start"] - 1 : ref["line_end"]])
        signature = re.search(
            r"\b" + re.escape(item["symbol"]) + r"\s*\([^;{}]*\)[^;{}]*\{", excerpt
        )
        require(
            signature, "cite the named implementation including its executable body"
        )
        body = excerpt[signature.end() :]
        depth = 1
        for brace in re.finditer(r"[{}]", body):
            depth += 1 if brace.group() == "{" else -1
            if depth == 0:
                body = body[: brace.start()]
                break
        require(
            re.search(r"\breturn\b|(?<![=!<>])=(?!=)", body),
            "named implementation has no cited value computation",
        )

    primary_rows = check_pair(proposal, tests, require_contrast=True)
    if "control" in proposal:
        control = proposal["control"]
        require(
            isinstance(control, dict)
            and set(control)
            == {"table", "operand", "literal_tag", "column_tag", "setup_sql"},
            "control must name its input, separate table, setup and two tags",
        )
        pair = {**proposal, **control}
        require(
            control["table"] != proposal["table"]
            and control["operand"] != proposal["operand"]
            and len(
                {
                    item[key]
                    for item in (control, proposal)
                    for key in ("literal_tag", "column_tag")
                }
            )
            == 4,
            "independent control fixture and four distinct tags required",
        )
        control_rows = check_pair(pair, tests, require_contrast=False)
        require(
            primary_rows != control_rows,
            "negative control must distinguish the expected results",
        )
    return proposal


def check_pair(proposal, tests, *, require_contrast):
    table, column, operand, expr = [
        proposal[k] for k in ("table", "column", "operand", "expression")
    ]
    require(
        all(re.fullmatch(r"[A-Za-z_]\w*", x) for x in (table, column))
        and expr.count("{operand}") == 1
        and all(
            isinstance(x, str) and x.strip() and not re.search(r";|--|/\*|\n", x)
            for x in (expr, operand)
        )
        and re.fullmatch(
            r"(?i)(?:[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?[0-9]+)?|CAST\(\s*'[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?[0-9]+)?'\s+AS\s+[A-Za-z][A-Za-z0-9_]*\s*\))",
            operand,
        ),
        "single value and scalar expression required",
    )
    require(
        proposal["setup_sql"] == f"INSERT INTO {table} ({column}) VALUES ({operand})",
        "column fixture must store the exact literal operand",
    )
    suite = proposal["suite"]
    candidates = [t for t in tests if t["path"] == suite]
    require(len(candidates) == 1, "both checks must be in the reviewed suite")
    plans = {a["tag"]: a for a in candidates[0]["planned_assertions"]}
    a, b = (plans.get(proposal[n]) for n in ("literal_tag", "column_tag"))
    require(
        a
        and b
        and a != b
        and a["sql"] == "SELECT " + expr.replace("{operand}", operand)
        and b["sql"] == "SELECT " + expr.replace("{operand}", column) + " FROM " + table
        and a["expected_rows"] == b["expected_rows"]
        and len(a["expected_rows"]) == 1
        and len(a["expected_rows"][0]) == 1
        and isinstance(proposal["faulty_rows"], list)
        and len(proposal["faulty_rows"]) == 1
        and len(proposal["faulty_rows"][0]) == 1
        and (not require_contrast or proposal["faulty_rows"] != a["expected_rows"]),
        "same scalar and contrasting observed/expected result required",
    )
    return a["expected_rows"]


def zero_control(parity):
    """The release seat requires a nonzero case and a zero control of the same typed form."""
    if not parity or "control" not in parity:
        return False
    number = r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?[0-9]+)?"

    def parts(operand):
        match = re.fullmatch(
            r"CAST\(\s*'(" + number + r")'\s+AS\s+(DOUBLE)\s*\)", operand, re.I
        )
        return Decimal(match[1]) if match else None

    value = parts(parity["operand"])
    return value is not None and value != 0 and parts(parity["control"]["operand"]) == 0


def check_setup(source, parity):
    from .sql_assertion_evidence import TOKENS

    if "control" in parity:
        pair = {**parity, **parity["control"]}
        del pair["control"]
        check_setup(source, pair)

    tokens = list(TOKENS.finditer(source))
    indexes = [
        t.start()
        for t in tokens
        if t.lastgroup == "qt"
        and t.group().removeprefix("order_").removeprefix("qt_")
        in (parity["literal_tag"], parity["column_tag"])
    ]
    require(len(indexes) == 2, "literal/column calls must each exist exactly once")
    matches = []
    for token in tokens:
        if token.lastgroup != "string":
            continue
        raw = token.group()
        n = 3 if raw.startswith(('"""', "'''")) else 1
        if raw[n:-n].strip() != parity["setup_sql"]:
            continue
        prefix = source[source.rfind("\n", 0, token.start()) + 1 : token.start()]
        if re.fullmatch(r"\s*sql\s*\(?\s*", prefix):
            matches.append(token.start())
    require(
        len(matches) == 1 and matches[0] < min(indexes),
        "missing literal same-value column setup before parity checks",
    )
