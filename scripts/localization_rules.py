#!/usr/bin/env python3
"""Load current localization rules and normalize read-only v1 inputs."""

from __future__ import annotations

import re
import copy
from pathlib import Path
from typing import Any, Dict
from pathlib import PurePosixPath

import yaml


VERSION = "2026-10-27-v1.3-reviewed-exact-mappings"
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


def branch_overlay(overlays: Dict[str, Any], branch: str, source_commit: str | None = None) -> Dict[str, Any] | None:
    config = overlays.get("branches", {}).get(branch)
    if config is None:
        return None
    baselines = config.get("baselines", {})
    for commit, snapshot in baselines.items():
        if not re.fullmatch(r"[a-f0-9]{40}", commit) or commit == config.get("source_commit"):
            raise ValueError("BRANCH_BASELINE_AMBIGUOUS: snapshots require distinct exact commit hashes")
        if snapshot.get("purpose") != "historical_replay":
            raise ValueError("BRANCH_BASELINE_PURPOSE: historical snapshots cannot declare release qualification")
    if source_commit in baselines:
        return {"source_commit": source_commit, **copy.deepcopy(baselines[source_commit])}
    return config


def for_branch(payload: Dict[str, Any], branch: str, overlays: Dict[str, Any],
               source_commit: str | None = None) -> Dict[str, Any]:
    """Materialize an explicit branch view; semantic match rules remain shared."""
    if overlays.get("schema_version") != "cirrodata.branch-overlays/v1":
        raise ValueError("unsupported branch overlay schema")
    result = copy.deepcopy(payload)
    rules = {rule["id"]: rule for rule in result["rules"]}
    # Review-gated families cannot inherit a branch or silently apply to a new
    # source revision. Explicit exact-baseline overlays activate them below.
    for rule in rules.values():
        if rule.get('semantic_review_required'):
            rule['applies_to_branches'] = []
    if len(rules) != len(result["rules"]):
        raise ValueError("duplicate localization rule id")
    config = branch_overlay(overlays, branch, source_commit)
    if config is None:
        return result
    seen = set()
    for mapping in config.get("mappings", []):
        rule_id = mapping.get("rule_id")
        if rule_id in seen:
            raise ValueError(f"BRANCH_MAPPING_AMBIGUOUS: duplicate mapping for {rule_id}")
        seen.add(rule_id)
        if rule_id not in rules:
            raise ValueError(f"BRANCH_RULE_UNKNOWN: {rule_id}; review overlay rule_id")
        allowed = {"rule_id", "domain", "inherit", "production_candidates", "test_candidates", "review_context"}
        if set(mapping) - allowed or mapping.get("inherit") is not True:
            raise ValueError(f"invalid branch mapping: {rule_id}")
        rule = rules[rule_id]
        if rule.get('semantic_review_required') and source_commit != config.get('source_commit'):
            continue
        for field in ("production_candidates", "test_candidates", "review_context"):
            if field in mapping:
                rule[field] = copy.deepcopy(mapping[field])
        for field in ("production_candidates", "test_candidates"):
            for candidate in rule[field]:
                path = str(candidate.get("path") or "")
                if not path or PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts or path.endswith("/") or "\\" in path:
                    raise ValueError(f"BRANCH_PATH_UNSAFE: {path}")
                if candidate.get("build_cost_class") not in {"fe_incremental", "fe_full", "be_incremental", "be_full"}:
                    raise ValueError(f"BRANCH_BUILD_COST_INVALID: {path}")
                if field == "test_candidates" and (candidate.get("executable") is not True or not executable_test_path(path)):
                    raise ValueError(f"BRANCH_TEST_INVALID: {path}")
        if branch not in rule["applies_to_branches"]:
            rule["applies_to_branches"].append(branch)
    return result


def load(path: Path, *, allow_legacy: bool = True, target_branch: str | None = None,
         source_commit: str | None = None) -> Dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"localization rules must be a mapping: {path}")
    schema = payload.get("schema_version")
    if schema == CURRENT_SCHEMA:
        overlay_path = path.with_name("branch-overlays.yaml")
        if target_branch and overlay_path.is_file():
            overlay = yaml.safe_load(overlay_path.read_text(encoding="utf-8"))
            return for_branch(payload, target_branch, overlay, source_commit)
        return payload
    if schema == LEGACY_SCHEMA and allow_legacy:
        return normalize_v1(payload)
    raise ValueError(f"unsupported localization rules schema {schema!r}: {path}")


def require_rule_paths(payload: Dict[str, Any], selected_ids: set[str], repo: Path) -> None:
    """Refuse incomplete branch mappings before a planner can rank substitute files."""
    root = repo.resolve()
    for rule in payload["rules"]:
        if rule["id"] not in selected_ids:
            continue
        for field in ("production_candidates", "test_candidates"):
            for item in rule[field]:
                path = root / item["path"]
                if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
                    raise ValueError(f"BRANCH_PATH_MISSING: {item['path']}; review branch overlay against the exact checkout")
