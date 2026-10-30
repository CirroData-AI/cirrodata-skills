# Candidate Quality Gate

- Status: `passed`
- Executor allowed: `True`
- Failure category: `none`
- Pre-execution repair eligible: `False`

## Checks

- `pass` proposal_ready: ready_for_review
- `pass` proposal_lineage: bound
- `pass` manifest_scope: exact patch paths are manifest-authorized
- `pass` proposal_patch_correspondence: proposal=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy'], patch=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy']
- `pass` root_cause_specificity: characters=452
- `pass` root_cause_evidence: current_run=2, repository=2
- `pass` per_file_intent: all patch paths have concrete intent
- `pass` semantic_contract: before=162, after=158, invariants=4
- `pass` regression_test_authoring: action=modify_existing, targets=2, modified=2
- `pass` reviewed_assertion_contract: {"assertions": [{"expected_rows_sha256": "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b", "sql_sha256": "513d972632fe508b43522e4ca9dfd4f05ad7029beecad2319ef5ce3ed39acd82", "status": "literal_and_golden_match", "tag": "review_fold_rightmost", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b", "sql_sha256": "4d4839aed691393b53fbae2d4caac3996bca280d3096080c3bcce8a5aef6dca9", "status": "literal_and_golden_match", "tag": "review_execute_rightmost", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b", "sql_sha256": "f2e00f479c445c6ca8d8a02cd3b0c19572f6ed85fcca315128d8c1d3e83c8669", "status": "literal_and_golden_match", "tag": "review_column_rightmost", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b", "sql_sha256": "4c879d3c49cfb9f076c50ed806e6f8a429d7ce6efbcdf34e9398501326876f90", "status": "literal_and_golden_match", "tag": "review_positive_overlap", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "498ce2418d1c17f14aae32a7bbee313f16da1846175f7575e0a01dfa6749821b", "sql_sha256": "17f2c73ad46c6d506e7239175c4b00b4d71f4942660e850d92bd00f0902760a0", "status": "literal_and_golden_match", "tag": "review_ordinary_reverse", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "17e682f060b5f8e47ea04c5c4855908b0a5ad612022260fe50e11ecb0cc0ab76", "sql_sha256": "f9b8a6eb89f86545ef01fb9077e9ce48d925ae9d69fc9efb231b550bcf2c8e4c", "status": "literal_and_golden_match", "tag": "review_beyond_occurrences", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "b7433f3a592333a02415fb191c55935b192cad18507eedb19c1c2d859fd3dc24", "sql_sha256": "33ec1ce88ccd034d23a8a167c336caf14b9c8f598f10ce452aefb7f669c2c18d", "status": "literal_and_golden_match", "tag": "review_nullable_control", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}, {"expected_rows_sha256": "0263829989b6fd954f72baaf2fc64bc2e2f01d692d4de72986ea808f6e99813f", "sql_sha256": "a9c9b9f759cb31e3d84ea6ea9b0bea3de1812dafa43dda45f9e3d9484e241fd6", "status": "literal_and_golden_match", "tag": "review_overlap_suffix", "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy"}], "runtime_verified": false, "status": "passed"}
- `pass` semantic_test_coverage: required=1, coverage=3, modified_tests=2
- `pass` modification_semantic_correspondence: all modifications map to declared semantic items
- `pass` candidate_source_policy: {"historical_fix_used": false, "prior_run_candidate_used": false}
- `pass` artifact_hash_binding: proposal binds current manifest and patch
- `pass` candidate_attempt: attempt identity and budget are valid
