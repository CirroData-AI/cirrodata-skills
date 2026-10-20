# Post-Patch Verification

- Status: `validation_failed`
- Repository: `/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory`
- Patch verified: `false`
- Contract verified: `false`

## Checks

- `pass` artifact_run_binding: run_ids=['v016-be-modulo-review-v2']
- `pass` patch_execution_applied: status=applied
- `pass` repository_binding: expected=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory, execution=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory, runtime=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory, tests=/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory
- `pass` patch_scope: patch_paths=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` required_tests_present: required_tests=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy']
- `pass` runtime_patch_scope: runtime=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out'], patch=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` runtime_preflight_ready: status=ready, blockers=[]
- `pass` runtime_artifact_provenance: expected_modules=['be'], runtime_modules=['be'], failures=[]
- `pass` applied_file_hashes: mismatches=[]
- `pass` repository_state: expected=2342c1f48f6a8ad872551751021e2980728108a8d281eb4739cc5fb7de41d1ad, actual=2342c1f48f6a8ad872551751021e2980728108a8d281eb4739cc5fb7de41d1ad, compatibility_drift=not_declared
- `pass` required_test_set: required=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], observed=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], unexpected=[], duplicates=[], invalid_roles=[]
- `pass` required_test_completion: missing=[]
- `failure` required_tests_passed: summary=failed, failures=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy']
- `not_run` issue_reproduction: case_id=, before=None, after=None, evidence_complete=False
- `pass` regression_test_patch: action=modify_existing, targets=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], patch_paths=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `failure` regression_test_fail_before_pass_after: path=, before=None, after=None, frozen_command=, control_command=None

## Required Tests

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`

## Errors

- required_tests_passed: summary=failed, failures=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy']
- regression_test_fail_before_pass_after: path=, before=None, after=None, frozen_command=, control_command=None
