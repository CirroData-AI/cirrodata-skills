# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `b9134c94d507af23df3a745b294c896929eecfed6974974c5e18d3923cc41f0c`
- Repository: `/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41`

## Patch Paths

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- `regression-test/data/function_p0/test_substring_index_columns.out`
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`

## Rollback

Review current worktree, run: git -C /private/tmp/cirrodata-development-68716-69490.tPvS27/doris41 apply -R /private/tmp/cirrodata-v017-followup.f54BVy/replay/runs/development-68716-41-v5/patch-execution/rollback.patch; then refresh the same run with make init-run.
