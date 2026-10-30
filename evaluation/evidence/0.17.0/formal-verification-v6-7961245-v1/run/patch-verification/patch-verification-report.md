# Post-Patch Verification

- Status: `issue_verified`
- Repository: `/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41`
- Patch verified: `true`
- Contract verified: `true`

## Checks

- `pass` artifact_run_binding: run_ids=['development-68716-41-v6']
- `pass` patch_execution_applied: status=applied
- `pass` repository_binding: expected=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41, execution=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41, runtime=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41, tests=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41
- `pass` patch_scope: patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy']
- `pass` required_tests_present: required_tests=['regression-test/suites/function_p0/test_substring_index_columns.groovy']
- `pass` runtime_patch_scope: runtime=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy'], patch=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy']
- `pass` runtime_preflight_ready: status=ready, blockers=[]
- `pass` runtime_artifact_provenance: expected_modules=['fe'], runtime_modules=['fe'], failures=[]
- `pass` applied_file_hashes: mismatches=[]
- `pass` repository_state: expected=7776bb269e7c9ad72d9a4a8c0eb6836f7f972ef6175464ae86dfb75ad80a40ce, actual=7776bb269e7c9ad72d9a4a8c0eb6836f7f972ef6175464ae86dfb75ad80a40ce, compatibility_drift=not_declared
- `pass` required_test_set: required=['regression-test/suites/function_p0/test_substring_index_columns.groovy'], observed=['regression-test/suites/function_p0/test_substring_index_columns.groovy'], unexpected=[], duplicates=[], invalid_roles=[]
- `pass` required_test_completion: missing=[]
- `pass` required_tests_passed: summary=passed, failures=[]
- `pass` issue_reproduction: case_id=development-68716-41-v6, before=reproduced, after=resolved, evidence_complete=True
- `pass` reproduction_input_binding: sources=['/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/formal-verification-v3/reproduction-after.json', '/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/formal-verification-v3/reproduction-before.json'], bound_parents=['/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/formal-verification-v3/reproduction-after.json', '/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/formal-verification-v3/reproduction-before.json']
- `pass` regression_test_patch: action=modify_existing, targets=['regression-test/suites/function_p0/test_substring_index_columns.groovy'], patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java', 'regression-test/data/function_p0/test_substring_index_columns.out', 'regression-test/suites/function_p0/test_substring_index_columns.groovy']
- `pass` regression_test_fail_before_pass_after: path=regression-test/suites/function_p0/test_substring_index_columns.groovy, before=failed, after=passed, frozen_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java -Xmx1g --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41 -DLOG_PATH=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/runner-log -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/regression-conf.groovy -d function_p0 -s test_substring_index_columns, control_command=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home/bin/java -Xmx1g --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED -DDORIS_HOME=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41 -DLOG_PATH=/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/runner-log -Dfile.encoding=UTF-8 -Dlogback.configurationFile=/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41/regression-test/conf/logback.xml -jar /Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar -cf /private/tmp/cirrodata-v017-v6-candidate.wUYjPG/runtime-v6-validation/regression-conf.groovy -d function_p0 -s test_substring_index_columns

## Required Tests

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`
