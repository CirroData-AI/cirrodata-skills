# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `364a4b6c387434a0320ab20b3959c3a74bb2529d847d22e4dbca4055dd63fdc0`
- Repository: `/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline`

## Patch Paths

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- `regression-test/data/ddl_p0/test_create_view_nereids.out`
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`

## Rollback

Review current worktree, run: git -C /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/fe-baseline apply -R /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/formal-review-v3/fe/runs/v016-fe-nullable-review-v3/patch-execution/rollback.patch; then refresh the same run with make init-run.
