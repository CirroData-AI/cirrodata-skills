#!/usr/bin/env python3
"""Load current localization rules and normalize read-only v1 inputs."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict

import yaml


VERSION = "2026-09-11-v1-read-v1-write-v2"
CURRENT_SCHEMA = "cirrodata.localization-rules/v2"
LEGACY_SCHEMA = "cirrodata.localization-rules/v1"


def executable_test_path(path: str) -> bool:
    return bool(
        re.fullmatch(r"regression-test/suites/.+\.(?:groovy|sql)", path)
        or re.fullmatch(r"fe/.+/src/test/.+\.java", path)
        or re.fullmatch(r"be/test/.+\.(?:cpp|cc)", path)
    )


def build_cost_class(path: str) -> str:
    return "be_incremental" if path.startswith("be/") else "fe_incremental"


def normalize_v1(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Convert historical v1 rules in memory without treating directories as editable."""
    normalized_rules = []
    for raw in payload.get("rules") or []:
        if not isinstance(raw, dict):
            continue
        hypothesis = raw.get("hypothesis") if isinstance(raw.get("hypothesis"), dict) else {}
        suggested_context = [str(value).strip() for value in hypothesis.get("suggested_context") or []]
        rule_cost = "be_incremental" if any(path.startswith("be/") for path in suggested_context) else "fe_incremental"
        production_candidates = []
        test_candidates = []
        review_context = []
        for path in suggested_context:
            if not path:
                continue
            if path.endswith("/"):
                review_context.append(path)
            elif executable_test_path(path):
                test_candidates.append({
                    "path": path,
                    "executable": True,
                    "build_cost_class": rule_cost,
                })
            else:
                production_candidates.append({
                    "path": path,
                    "build_cost_class": build_cost_class(path),
                })
        normalized_rules.append({
            "id": raw.get("id"),
            "priority": raw.get("priority", 0),
            "applies_to_branches": ["branch-3.1"],
            "domain": "legacy_compatibility",
            "match": raw.get("match") or {},
            "production_candidates": production_candidates,
            "review_context": review_context,
            "test_candidates": test_candidates,
            "hypothesis": {key: value for key, value in hypothesis.items() if key != "suggested_context"},
        })
    return {
        "schema_version": CURRENT_SCHEMA,
        "source_schema_version": LEGACY_SCHEMA,
        "compatibility_mode": "read_only_v1",
        "domains": {
            "legacy_compatibility": {
                "activation_terms": [],
                "production_roots": [],
                "path_terms": [],
                "symbol_terms": [],
            }
        },
        "rules": normalized_rules,
    }


def load(path: Path, *, allow_legacy: bool = True) -> Dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"localization rules must be a mapping: {path}")
    schema = payload.get("schema_version")
    if schema == CURRENT_SCHEMA:
        return payload
    if schema == LEGACY_SCHEMA and allow_legacy:
        return normalize_v1(payload)
    raise ValueError(f"unsupported localization rules schema {schema!r}: {path}")
