# Candidate Quality Gate

- Status: `passed`
- Executor allowed: `True`
- Failure category: `none`
- Pre-execution repair eligible: `False`

## Checks

- `pass` proposal_ready: ready_for_review
- `pass` proposal_lineage: bound
- `pass` manifest_scope: exact patch paths are manifest-authorized
- `pass` proposal_patch_correspondence: proposal=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out'], patch=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` root_cause_specificity: characters=358
- `pass` root_cause_evidence: current_run=3, repository=2
- `pass` per_file_intent: all patch paths have concrete intent
- `pass` semantic_contract: before=82, after=105, invariants=3
- `pass` regression_test_authoring: action=modify_existing, targets=2, modified=2
- `pass` semantic_test_coverage: required=2, coverage=3, modified_tests=4
- `pass` modification_semantic_correspondence: all modifications map to declared semantic items
- `pass` candidate_source_policy: {"historical_fix_used": false, "prior_run_candidate_used": false}
- `pass` artifact_hash_binding: proposal binds current manifest and patch
- `pass` candidate_attempt: attempt identity and budget are valid
