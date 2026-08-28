#!/usr/bin/env python3
"""Shared, conservative identifier aliases used by Context and Manifest routing."""
from __future__ import annotations

import re
from typing import Set


# These aliases are limited to unambiguous database expression/operator names.
# They convert natural-language issue wording into repository spellings without
# naming an issue, module, or concrete source file.
SEMANTIC_IDENTIFIER_ALIASES = {
    "modulo": {"modulo", "mod"},
    "modulus": {"modulo", "mod"},
    "remainder": {"remainder", "modulo", "mod"},
}

NUMERIC_BOUNDARY_IDENTIFIER_RE = re.compile(
    r"^(?:u?int(?:8|16|32|64|128|256)|float(?:32|64))_(?:min|max)$",
    re.IGNORECASE,
)


def semantic_identifier_aliases(text: str) -> Set[str]:
    words = set(re.findall(r"[a-z][a-z0-9_]*", str(text or "").lower()))
    aliases: Set[str] = set()
    for word, mapped in SEMANTIC_IDENTIFIER_ALIASES.items():
        if word in words:
            aliases.update(mapped)
    return aliases


def is_typed_date_conversion_query(text: str) -> bool:
    """Return true for numeric/decimal CAST-to-date issue descriptions.

    The conjunction is intentional: any one of CAST, DATE, or DECIMAL is far
    too common to safely narrow an editable manifest.
    """
    words = set(re.findall(r"[a-z][a-z0-9_]*", str(text or "").lower()))
    return (
        "cast" in words
        and bool(words.intersection({"date", "datev2", "datetime", "datetimev2"}))
        and bool(words.intersection({
            "decimal", "numeric", "number", "fractional", "float", "double",
        }))
    )


def is_numeric_boundary_identifier(value: str) -> bool:
    """Return true for ubiquitous type-limit constants that do not localize a bug."""
    return bool(NUMERIC_BOUNDARY_IDENTIFIER_RE.fullmatch(str(value or "")))
