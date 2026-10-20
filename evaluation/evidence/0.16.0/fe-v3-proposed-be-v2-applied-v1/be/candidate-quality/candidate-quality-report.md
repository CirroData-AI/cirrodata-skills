# Candidate Quality Gate

- Status: `passed`
- Executor allowed: `True`
- Failure category: `none`
- Pre-execution repair eligible: `False`

## Checks

- `pass` proposal_ready: ready_for_review
- `pass` proposal_lineage: bound
- `pass` manifest_scope: exact patch paths are manifest-authorized
- `pass` proposal_patch_correspondence: proposal=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out'], patch=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` root_cause_specificity: characters=323
- `pass` root_cause_evidence: current_run=2, repository=2
- `pass` per_file_intent: all patch paths have concrete intent
- `pass` semantic_contract: before=65, after=122, invariants=3
- `pass` regression_test_authoring: action=modify_existing, targets=1, modified=1
- `pass` semantic_test_coverage: required=1, coverage=2, modified_tests=2
- `pass` modification_semantic_correspondence: all modifications map to declared semantic items
- `pass` candidate_source_policy: {"historical_fix_used": false, "prior_run_candidate_used": false}
- `pass` artifact_hash_binding: proposal binds current manifest and patch
- `pass` candidate_attempt: attempt identity and budget are valid
