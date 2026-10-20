# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `531c201f892ee9a3a9b3c33ee0c98198d9f638934285b2885619eebdecaa63bb`
- Repository: `/private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline`

## Patch Paths

- `be/src/exprs/function/modulo.cpp`
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`

## Rollback

Review current worktree, run: git -C /private/tmp/cirrodata-v016-test-review-riSKvV/be-baseline apply -R /private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/patch-execution/rollback.patch; then refresh the same run with make init-run.
