#!/usr/bin/env python3
"""Shared pre-execution Candidate failure categories and repair policy."""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List


VERSION = "2026-10-27-v1.3-reviewed-assertion-failures"

LOCALIZATION_ERROR = "localization_error"
SEMANTIC_INCOMPLETE = "semantic_incomplete"
TEST_COVERAGE_MISSING = "test_coverage_missing"
PATCH_APPLY_OR_COMPILE_ISSUE = "patch_apply_or_compile_issue"
ENVIRONMENT_ISSUE = "environment_issue"
CONTRACT_OR_POLICY_VIOLATION = "contract_or_policy_violation"

FAILURE_CATEGORIES = {
    LOCALIZATION_ERROR,
    SEMANTIC_INCOMPLETE,
    TEST_COVERAGE_MISSING,
    PATCH_APPLY_OR_COMPILE_ISSUE,
    ENVIRONMENT_ISSUE,
    CONTRACT_OR_POLICY_VIOLATION,
}

LOCALIZATION_CODES = {
    "manifest_scope",
    "manifest_scope_violation",
    "root_cause_evidence",
}
SEMANTIC_CODES = {
    "proposal_patch_correspondence",
    "root_cause_specificity",
    "missing_file_intent",
    "extra_file_intent",
    "per_file_intent",
    "semantic_contract",
    "semantic_contract_incomplete",
    "semantic_items_missing",
    "semantic_item_duplicate",
    "modification_semantic_correspondence",
    "modification_semantic_refs_missing",
    "modification_semantic_ref_invalid",
    "semantic_item_unreferenced",
    "root_cause_evidence_missing",
}
TEST_CODES = {
    "reviewed_assertion_contract",
    "test_set_mismatch",
    "test_coverage_missing",
    "test_coverage_invalid",
    "semantic_item_uncovered",
    "required_test_uncovered",
    "semantic_test_coverage",
    "regression_test_authoring",
    "regression_test_change_missing",
}
PATCH_CODES = {
    "candidate_patch_missing",
    "patch_apply_check_failed",
    "compile_error",
    "compilation_error",
    "build_error",
    "compile_failure",
}
ENVIRONMENT_CODES = {
    "environment_issue",
    "environment_blocked",
    "toolchain_env_error",
    "external_dependency",
    "missing_command",
}

# Only defects that can be corrected by rewriting candidate.patch or
# patch-proposal-input.json before executor approval may consume the one repair.
# Compile failures are deliberately excluded: they occur after execution starts
# and must flow through verification/failure analysis, never this repair loop.
REPAIRABLE_CODES = (
    SEMANTIC_CODES
    | TEST_CODES
    | {"candidate_patch_missing", "patch_apply_check_failed"}
)

CATEGORY_PRIORITY = (
    LOCALIZATION_ERROR,
    CONTRACT_OR_POLICY_VIOLATION,
    ENVIRONMENT_ISSUE,
    PATCH_APPLY_OR_COMPILE_ISSUE,
    SEMANTIC_INCOMPLETE,
    TEST_COVERAGE_MISSING,
)


def category_for_code(code: str) -> str:
    normalized = str(code or "").strip().lower()
    if normalized in LOCALIZATION_CODES or normalized.startswith("localization_"):
        return LOCALIZATION_ERROR
    if normalized in SEMANTIC_CODES or normalized.startswith("semantic_contract_"):
        return SEMANTIC_INCOMPLETE
    if normalized in TEST_CODES or "test_coverage" in normalized:
        return TEST_COVERAGE_MISSING
    if normalized in PATCH_CODES or normalized.startswith(("patch_apply_", "compile_", "build_")):
        return PATCH_APPLY_OR_COMPILE_ISSUE
    if normalized in ENVIRONMENT_CODES or normalized.startswith(("environment_", "toolchain_")):
        return ENVIRONMENT_ISSUE
    return CONTRACT_OR_POLICY_VIOLATION


def blocker_detail(code: str, message: str) -> Dict[str, str]:
    category = category_for_code(code)
    return {
        "code": code,
        "failure_category": category,
        "classification": "repairable" if code in REPAIRABLE_CODES else "terminal",
        "message": message,
    }


def normalize_detail(value: Any) -> Dict[str, str]:
    item = value if isinstance(value, dict) else {}
    code = str(item.get("code") or "unknown")
    category = str(item.get("failure_category") or category_for_code(code))
    if category not in FAILURE_CATEGORIES:
        category = CONTRACT_OR_POLICY_VIOLATION
    expected = "repairable" if code in REPAIRABLE_CODES else "terminal"
    return {
        "code": code,
        "failure_category": category,
        # The category is authoritative; do not trust a producer that labels a
        # localization or policy failure as repairable.
        "classification": expected,
        "message": str(item.get("message") or f"candidate blocker: {code}"),
    }


def normalize_details(values: Iterable[Any]) -> List[Dict[str, str]]:
    return [normalize_detail(value) for value in values]


def repair_eligible(values: Iterable[Any]) -> bool:
    details = normalize_details(values)
    return bool(details) and all(item["classification"] == "repairable" for item in details)


def failure_summary(values: Iterable[Any]) -> Dict[str, Any]:
    details = normalize_details(values)
    counts = Counter(item["failure_category"] for item in details)
    dominant = "none"
    for category in CATEGORY_PRIORITY:
        if counts.get(category):
            dominant = category
            break
    return {
        "phase": "pre_execution",
        "dominant_category": dominant,
        "category_counts": dict(sorted(counts.items())),
        "repair_eligible": repair_eligible(details),
    }
