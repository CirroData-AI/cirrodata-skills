# Post-Patch Verification

- Status: `validation_failed`
- Repository: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline`
- Patch verified: `false`
- Contract verified: `false`

## Checks

- `pass` artifact_run_binding: run_ids=['v016-fe-nullable-review-v3']
- `pass` patch_execution_applied: status=applied
- `pass` repository_binding: expected=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline, execution=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline, runtime=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline, tests=/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline
- `pass` patch_scope: patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` required_tests_present: required_tests=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy']
- `pass` runtime_patch_scope: runtime=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out'], patch=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `pass` runtime_preflight_ready: status=ready, blockers=[]
- `pass` runtime_artifact_provenance: expected_modules=['fe'], runtime_modules=['fe'], failures=[]
- `pass` applied_file_hashes: mismatches=[]
- `pass` repository_state: expected=080294641fae23de47d547c35747d0aad3d448b981348f349d6bdc8015a47667, actual=080294641fae23de47d547c35747d0aad3d448b981348f349d6bdc8015a47667, compatibility_drift=not_declared
- `pass` required_test_set: required=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], observed=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], unexpected=[], duplicates=[], invalid_roles=[]
- `pass` required_test_completion: missing=[]
- `failure` required_tests_passed: summary=failed, failures=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy']
- `not_run` issue_reproduction: case_id=, before=None, after=None, evidence_complete=False
- `pass` regression_test_patch: action=modify_existing, targets=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy'], patch_paths=['fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java', 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'regression-test/data/ddl_p0/test_create_view_nereids.out', 'regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out']
- `failure` regression_test_fail_before_pass_after: path=, before=None, after=None, frozen_command=, control_command=None

## Required Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

## Errors

- required_tests_passed: summary=failed, failures=['regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy']
- regression_test_fail_before_pass_after: path=, before=None, after=None, frozen_command=, control_command=None
