# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `05c7e094837da4720bf96e568bb44664ea3c2a57fd30aa41081df7eb4fdd53fb`
- Repository: `/private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline`

## Patch Paths

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- `regression-test/data/ddl_p0/test_create_view_nereids.out`
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`

## Rollback

Review current worktree, run: git -C /private/tmp/cirrodata-v016-test-review-riSKvV/fe-baseline apply -R /private/tmp/cirrodata-v016-test-review-riSKvV/fe/runs/v016-fe-nullable-test-review-v4/patch-execution/rollback.patch; then refresh the same run with make init-run.
