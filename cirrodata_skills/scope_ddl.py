"""Auditable literal expected-error tests, each paired with a successful DDL control."""

import re
from .qualification import QualificationError
from .sql_assertion_evidence import LITERAL

TOKEN = re.compile(
    r"\s+|//[^\n]*|/\*[\s\S]*?\*/|" + LITERAL + r"|[A-Za-z_]\w*|[(){},;]"
)


def suite_actions(text):
    tokens = []
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise QualificationError("unsupported dynamic syntax in reviewed DDL suite")
        value = match[0]
        pos = match.end()
        if not (value.isspace() or value.startswith(("//", "/*"))):
            tokens.append(value)
    cursor = 0

    def take(expected=None):
        nonlocal cursor
        if cursor >= len(tokens) or expected is not None and tokens[cursor] != expected:
            raise QualificationError("expected a straight-line literal DDL suite")
        value = tokens[cursor]
        cursor += 1
        return value

    def literal():
        value = take()
        if not re.fullmatch(LITERAL, value):
            raise QualificationError("literal SQL or error message required")
        size = 3 if value.startswith(('"""', "'''")) else 1
        payload = value[size:-size]
        if "\\" in payload or "$" in payload:
            raise QualificationError("escaped or dynamic DDL evidence")
        return payload.strip()

    def statement(name):
        take(name)
        parenthesized = tokens[cursor : cursor + 1] == ["("]
        if parenthesized:
            take("(")
        value = literal()
        if parenthesized:
            take(")")
        if tokens[cursor : cursor + 1] == [";"]:
            take(";")
        return value

    take("suite")
    take("(")
    literal()
    if tokens[cursor : cursor + 1] == [","]:
        take(",")
        literal()
    take(")")
    take("{")
    actions = []
    while tokens[cursor : cursor + 1] != ["}"]:
        if tokens[cursor : cursor + 1] == ["test"]:
            take("test")
            take("{")
            actions.append((statement("sql"), statement("exception")))
            take("}")
        else:
            actions.append((statement("sql"), None))
    take("}")
    if cursor != len(tokens):
        raise QualificationError("unexpected code outside suite")
    return actions


def plan(item, baseline):
    value = item["planned_exception"]
    column_pair = "rejected_column" in value
    subject = "column" if column_pair else "type"
    placeholder = "{" + subject + "}"
    if (
        item.get("coverage_decision") != "authoring_required"
        or set(value)
        != {
            "ddl_template",
            "rejected_" + subject,
            "accepted_" + subject,
            "expected_error",
            "cause_terms",
        }
        or "planned_assertions" in item
    ):
        raise QualificationError(
            "expected-error authoring needs a single typed or distribution-column DDL pair"
        )
    template = value["ddl_template"]
    a, b = value["rejected_" + subject], value["accepted_" + subject]
    if (
        not re.match(r"(?i)^CREATE\s+TABLE\s+(?!IF\s+NOT\s+EXISTS)", template)
        or template.count(placeholder) != 1
        or len(template.encode()) > 8192
        or any(k in template for k in [";", "--", "/*", "$"])
        or not all(
            re.fullmatch(
                r"[A-Za-z][A-Za-z0-9_]*(?:\(\d+(?:,\s*\d+)?\))?"
                if not column_pair
                else r"[A-Za-z_]\w*",
                n,
            )
            for n in (a, b)
        )
        or a.casefold() == b.casefold()
    ):
        raise QualificationError(
            "two concrete values in the same CREATE TABLE control required"
        )
    if column_pair and not re.search(
        r"(?i)\bDISTRIBUTED\s+BY\s+HASH\s*\(\s*\{column\}\s*\)", template
    ):
        raise QualificationError("vary only the named distribution column")
    rejected = template.replace(placeholder, a)
    accepted = template.replace(placeholder, b)
    keywords = re.sub(
        r"(?i)\bdistributed\s+by\s+hash\b", "distributed by hash distribution", rejected
    )
    terms = value["cause_terms"]
    message = value["expected_error"]
    if (
        not isinstance(terms, list)
        or not 2 <= len(terms) <= 8
        or len(set(t.casefold() for t in terms)) != len(terms)
        or not 16 <= len(message) <= 1024
        or not all(
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", t)
            and re.search(r"\b" + re.escape(t) + r"\b", message, re.I)
            and re.search(r"\b" + re.escape(t) + r"\b", keywords, re.I)
            and t.casefold()
            not in {
                "create",
                "table",
                "error",
                "fail",
                "failed",
                "type",
                "column",
                "the",
                "invalid",
                "sql",
            }
            for t in terms
        )
    ):
        raise QualificationError(
            "bind a specific diagnostic and at least two distinct distinguishing terms"
        )
    actions = suite_actions(baseline)
    if any(query in (rejected, accepted) for query, _ in actions):
        raise QualificationError("new DDL control collides with a baseline statement")
    return {
        "rejected_sql": rejected,
        "accepted_sql": accepted,
        "expected_error": message,
        "cause_terms": terms,
    }


def check_patch(plan, baseline, patched):
    original = suite_actions(baseline)
    actions = suite_actions(patched)
    pair = [
        (plan["rejected_sql"], plan["expected_error"]),
        (plan["accepted_sql"], None),
    ]
    if any(actions.count(item) != 1 for item in pair) or not any(
        actions[i : i + 2] == pair for i in range(len(actions) - 1)
    ):
        raise QualificationError(
            "negative exact diagnostic and next positive native SQL control required"
        )
    remaining = [item for item in actions if item not in pair]
    # Preserve every original assertion in order; the new suite may add setup/cleanup.
    iterator = iter(remaining)
    if not all(any(item == old for item in iterator) for old in original):
        raise QualificationError("existing DDL assertions removed or reordered")
