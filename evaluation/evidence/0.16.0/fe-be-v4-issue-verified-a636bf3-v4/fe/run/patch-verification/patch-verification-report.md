# Post-Patch Verification

- Status: `issue_verified`
- Repository: `/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline`
- Patch verified: `true`
- Contract verified: `true`

## Checks

- `pass` artifact_run_binding: run_ids=['v016-fe-nullable-test-review-v4']
- `pass` patch_execution_applied: status=applied
- `pass` repository_binding: expected=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline, execution=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline, runtime=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline, tests=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline
- `pass` patch_scope: patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` required_tests_present: required_tests=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy']
- `pass` runtime_patch_scope: runtime=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out'], patch=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` runtime_preflight_ready: status=ready, blockers=[]
- `pass` runtime_artifact_provenance: expected_modules=['fe'], runtime_modules=['fe'], failures=[]
- `pass` applied_file_hashes: mismatches=[]
- `pass` repository_state: expected=65cc838918f47d337d1adaa444fcc3c4846fca944fbd3437d8bb72efde7b7c64, actual=65cc838918f47d337d1adaa444fcc3c4846fca944fbd3437d8bb72efde7b7c64, compatibility_drift=not_declared
- `pass` required_test_set: required=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], observed=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], unexpected=[], duplicates=[], invalid_roles=[]
- `pass` required_test_completion: missing=[]
- `pass` required_tests_passed: summary=passed, failures=[]
- `pass` issue_reproduction: case_id=v016-fe-nullable-test-review-v4, before=reproduced, after=resolved, evidence_complete=True
- `pass` reproduction_input_binding: sources=['/private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/validation/reproduction-after.json', '/private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/validation/reproduction-before.json'], bound_parents=['/private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/validation/reproduction-after.json', '/private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/validation/reproduction-before.json']
- `pass` regression_test_patch: action=modify_existing, targets=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` regression_test_fail_before_pass_after: path=regression-test/suites/ddl_p0/test_create_view_nereids.groovy, before=failed, after=passed, frozen_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/doris/doris_4.0_fe_historical/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/regression-conf.groovy -d ddl_p0,view_p0 -s test_create_view_nereids,create_view_star_except_and_cast_to_sql, control_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline -DLOG_PATH=/private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/runner-logs -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/doris/doris_4.0_fe_historical/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v016-test-review-riSKvV/runtime-validation/environment-retry-1/fe/regression-conf.groovy -d ddl_p0 -s test_create_view_nereids

## Required Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
