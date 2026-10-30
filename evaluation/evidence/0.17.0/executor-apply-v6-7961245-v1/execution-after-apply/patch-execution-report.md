# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `a69ab7fa09ed303914ff657a44a6bf12e09ee28126bae25661df37a06b674e85`
- Repository: `/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41`

## Patch Paths

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- `regression-test/data/function_p0/test_substring_index_columns.out`
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`

## Rollback

Review current worktree, run: git -C /private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41 apply -R /private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6/patch-execution/rollback.patch; then refresh the same run with make init-run.
