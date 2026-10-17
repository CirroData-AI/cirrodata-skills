"""Conservative review seeds, never Manifest authority or coverage certification."""
from __future__ import annotations


def assess_scope_and_tests(files: list[dict], features: dict, *, incomplete: bool) -> dict:
    """Assess the entire inspected pool, not the display-limited top N.

    A unique definition is only a review seed: callers must still check companion
    changes, branch mappings and the defect assertion before creating a Manifest.
    """
    sources = [item for item in files if item["kind"] == "source"]
    owners = []
    for item in sources:
        definitions = [clue for clue in item["symbol_evidence"]
                       if clue["kind"] in {"function_definition", "type_definition"}]
        direct = {term.lower() for term in item["direct_term_matches"]}
        direct_definitions = [clue for clue in definitions if clue["term"].lower() in direct]
        eligible = direct_definitions or (definitions if item["operation_evidence"] else [])
        if eligible:
            owners.append({"path": item["path"], "blob_id": item["blob_id"],
                           "anchor": "direct_definition" if direct_definitions else "operation_definition",
                           "evidence": eligible})
    # Direct symbol definitions narrow review; broad semantic peers do not compete
    # unless the explicit symbol itself has more than one possible owner.
    direct_owners = [owner for owner in owners if owner["anchor"] == "direct_definition"]
    owners = direct_owners or owners
    owners.sort(key=lambda item: item["path"])
    decision = ("evidence_required" if incomplete or not owners else
                "ambiguous" if len(owners) != 1 else "review_required")
    seeds = owners if decision == "review_required" else []
    symbols = {clue["term"].lower() for owner in seeds for clue in owner["evidence"]}
    tests = []
    for item in files:
        if item["kind"] != "test":
            continue
        assertions = [clue for clue in item["symbol_evidence"]
                      if clue["kind"] == "assertion_reference" and clue["term"].lower() in symbols]
        if assertions:
            tests.append({"path": item["path"], "blob_id": item["blob_id"], "evidence": assertions})
    tests.sort(key=lambda item: item["path"])
    # No filename tie-break, broad suite fallback, or automatic not_required.
    test_decision = ("scope_blocked" if not seeds else
                     "human_selection_required" if len(tests) > 1 else
                     "assertion_review_required" if tests else "assertion_evidence_required")
    proposed = tests if len(tests) == 1 and seeds else []
    sql = features.get("sql_context", False)
    return {
        "scope": {"decision": decision, "candidate_groups": owners,
                  "minimum_review_files": [owner["path"] for owner in seeds],
                  "search_incomplete": incomplete, "scope_completeness": "unreviewed",
                  "human_review_required": True},
        "tests": {"decision": test_decision, "assertion_candidates": tests,
                  "minimum_review_tests": [item["path"] for item in proposed],
                  "assertion_coverage": "unreviewed", "human_review_required": True,
                  "sql_regression": "assertion_and_golden_binding_required" if sql else "not_assessed",
                  "authoring_decision": "review_existing_assertions_before_authoring",
                  "automatic_waiver": False},
        "authority": "review_only",
        "limitations": ["lexical_definitions_not_semantic_ownership", "companion_changes_not_excluded",
                        "same_line_assertions_only", "sql_dsl_and_golden_not_verified",
                        "bounded_search_not_repository_wide_proof"],
    }
