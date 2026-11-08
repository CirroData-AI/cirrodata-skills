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
        responsibilities = [record for record in item.get("implementation_evidence", [])
                            if record["status"] == "body_inspected"
                            and record["operation_ids"]
                            and set(features.get("conversion_target_types", [])) <= set(record["conversion_target_types"])]
        eligible = direct_definitions or [clue for clue in definitions
                                         if any(record["symbol"] == clue["term"] and record["line"] == clue["line"]
                                                for record in responsibilities)]
        if eligible:
            owners.append({"path": item["path"], "blob_id": item["blob_id"],
                           "anchor": "direct_definition" if direct_definitions else "operation_definition",
                           "evidence": eligible, "responsibility_evidence": responsibilities})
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
        if item.get('test_clue_assessment', {}).get('status') == 'deferred_assertion_evidence_required':
            continue
        assertions = [clue for clue in item["symbol_evidence"]
                      if clue["kind"] == "assertion_reference" and clue["term"].lower() in symbols]
        if assertions:
            tests.append({"path": item["path"], "blob_id": item["blob_id"], "evidence": assertions})
    tests.sort(key=lambda item: item["path"])
    sql_candidates = [{"path": item["path"], "blob_id": item["blob_id"], "evidence": item["sql_assertion_evidence"]}
                      for item in files if item["kind"] == "test" and item.get("sql_assertion_evidence")]
    eligible_sql_paths = {item['path'] for item in files if
                         item.get('test_clue_assessment', {}).get('status') != 'deferred_assertion_evidence_required'}
    bound_sql = [item for item in sql_candidates if item['path'] in eligible_sql_paths and any(
        evidence["golden"]["status"] == "bound_static" for evidence in item["evidence"])]
    sql = features.get("sql_context", False)
    sql_scan_incomplete = any(item.get("sql_assertion_scan", {}).get("queries_truncated")
                              or item.get("sql_assertion_scan", {}).get("unresolved_calls", 0)
                              for item in files if item["kind"] == "test")
    # No filename tie-break, broad suite fallback, or automatic not_required.
    test_decision = ("scope_blocked" if not seeds else
                     "human_selection_required" if len(tests) > 1 or (sql and len(bound_sql) > 1) else
                     "assertion_evidence_required" if sql and sql_scan_incomplete else
                     "assertion_evidence_required" if sql and not bound_sql else
                     "assertion_review_required" if sql and bound_sql else
                     "assertion_review_required" if tests else "assertion_evidence_required")
    proposed = tests + (bound_sql if sql else []) if test_decision == "assertion_review_required" else []
    proposed_paths = list(dict.fromkeys(item["path"] for item in proposed))
    return {
        "scope": {"decision": decision, "candidate_groups": owners,
                  "minimum_review_files": [owner["path"] for owner in seeds],
                  "search_incomplete": incomplete, "scope_completeness": "unreviewed",
                  "human_review_required": True},
        "tests": {"decision": test_decision, "assertion_candidates": tests,
                  "sql_assertion_candidates": sql_candidates,
                  "sql_scan_incomplete": bool(sql_scan_incomplete),
                  "minimum_review_tests": proposed_paths,
                  "assertion_coverage": "unreviewed", "human_review_required": True,
                  "sql_regression": ("static_binding_review_required" if bound_sql else
                                     "assertion_and_golden_binding_required") if sql else "not_assessed",
                  "authoring_decision": "review_existing_assertions_before_authoring",
                  "automatic_waiver": False},
        "authority": "review_only",
        "limitations": ["lexical_definitions_not_semantic_ownership", "companion_changes_not_excluded",
                        "native_assertions_same_line_only", "sql_literal_subset_only",
                        "static_golden_binding_not_runtime_or_defect_coverage",
                        "bounded_search_not_repository_wide_proof"],
    }
