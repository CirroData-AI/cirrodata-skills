# Manifest-Constrained Patch Execution

- Status: `applied`
- Execute requested: `True`
- Approval token: `0658f9543ad59e6904343168bfea2a90c2e2f505292564fa06b3b547b9e54844`
- Repository: `/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory`

## Patch Paths

- `be/src/exprs/function/modulo.cpp`
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`

## Rollback

Review current worktree, run: git -C /Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory apply -R /private/tmp/cirrodata-v016-clean-50a7f03-ASszQV/formal-review-v2/be/runs/v016-be-modulo-review-v2/patch-execution/rollback.patch; then refresh the same run with make init-run.
