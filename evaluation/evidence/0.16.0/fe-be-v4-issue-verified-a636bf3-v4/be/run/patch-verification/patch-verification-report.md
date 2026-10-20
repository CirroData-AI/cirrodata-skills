# Post-Patch Verification

- Status: `issue_verified`
- Repository: `/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline`
- Patch verified: `true`
- Contract verified: `true`

## Checks

- `pass` artifact_run_binding: run_ids=['v016-be-modulo-test-review-v4']
- `pass` patch_execution_applied: status=applied
- `pass` repository_binding: expected=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline, execution=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline, runtime=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline, tests=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline
- `pass` patch_scope: patch_paths=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` required_tests_present: required_tests=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy']
- `pass` runtime_patch_scope: runtime=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out'], patch=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` runtime_preflight_ready: status=ready, blockers=[]
- `pass` runtime_artifact_provenance: expected_modules=['be'], runtime_modules=['be'], failures=[]
- `pass` applied_file_hashes: mismatches=[]
- `pass` repository_state: expected=ad993918d79fb793fc8a0e72af22c78dbcb9c89223a31c344c8775cb4daf4936, actual=ad993918d79fb793fc8a0e72af22c78dbcb9c89223a31c344c8775cb4daf4936, compatibility_drift=not_declared
- `pass` required_test_set: required=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], observed=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], unexpected=[], duplicates=[], invalid_roles=[]
- `pass` required_test_completion: missing=[]
- `pass` required_tests_passed: summary=passed, failures=[]
- `pass` issue_reproduction: case_id=v016-be-modulo-test-review-v4, before=reproduced, after=resolved, evidence_complete=True
- `pass` reproduction_input_binding: sources=['/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/validation/reproduction-after.json', '/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/validation/reproduction-before.json'], bound_parents=['/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/validation/reproduction-after.json', '/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/validation/reproduction-before.json']
- `pass` regression_test_patch: action=modify_existing, targets=['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'], patch_paths=['be/src/exprs/function/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'regression-test/data/query_p0/sql_functions/math_functions/test_mod.out']
- `pass` regression_test_fail_before_pass_after: path=regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy, before=failed, after=passed, frozen_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/be/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/be/regression-conf.groovy -d query_p0/sql_functions/math_functions -s test_mod, control_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/be/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/be/regression-conf.groovy -d query_p0/sql_functions/math_functions -s test_mod

## Required Tests

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
