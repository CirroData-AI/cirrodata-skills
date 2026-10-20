# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T08:46:51Z`
Mode: `investigation_only`

## Patch Permission

- Status: `investigation_only`
- Reason: Crash/memory bug lacks sanitizer/core stack evidence.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Blocked Reasons

- patch_permission.status=investigation_only

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-f3c754191c2e`
- Human selection required: `false`

### Candidate Groups

- `localization-f3c754191c2e` score=107 gap=0: `be/src/vec/functions/int_div.h`

## Localization Trace

- Exact identifiers: `int_divide`, `min_bigint_column`, `boundary_values`
- Context payload: `70499` bytes

### Required Test Mappings

- `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy` -> `localization-f3c754191c2e`
  - issue-level regression contract
  - active issue identifier occurrences=1
  - from context_pack
  - context relevance score=380
  - high-priority context candidate
  - exact identifier context match
  - test path
  - active exact identifier occurrences=1

## Allowed Production Files

- `be/src/vec/functions/int_div.h`

## Allowed Test Files

- `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`
- `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java`
- `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java`
- `regression-test/data/nereids_p0/sql_functions/test_arith_functions.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java`
- `be/src/vec/functions/int_div.cpp`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalGenerate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalGenerate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/NormalizeGenerate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/NondeterministicFunctionCollector.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AdjustAggregateNullableForEmptySet.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateDistinctConstant.java`
- `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`
- `be/src/vec/aggregate_functions/aggregate_function_min_max.h`
- `be/src/vec/functions/array/function_array_aggregation.cpp`
- `be/src/vec/functions/array/function_array_distinct.cpp`
- `be/src/vec/functions/function_agg_state.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/AggregateInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/HllFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NotNullableAggregateFunction.java`

## Required Tests

- `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`
- Expected output: `regression-test/data/nereids_p0/sql_functions/test_arith_functions.out`

## Path Selection Policy

- Non-repository labels such as query/issue, evidence-file, repo-index, and issue_or_ci are ignored.
- Only high-confidence production paths are editable; lower-confidence related files are review_context_files.
- Different high-confidence implementation groups within the ambiguity score gap block source edits until one stable group_id is selected by a human.
- A coding agent must not expand allowed_files without regenerating the manifest or human approval.
- The normal Candidate Patch flow treats this manifest as an editable upper bound; proposal and executor bind the exact patch subset.
- Exact identifiers named by the issue focus required tests on suites with substantial active call coverage.
- Checked-in .out files paired with selected Groovy suites are supplemental editable artifacts and are not executable required tests.
- Legacy/manual candidate_patch input narrows editable scope to its paths and is not part of the normal generation sequence.

## Edit Constraints

- Do not edit files outside allowed_files or allowed_test_files.
- Use review_context_files for reading only unless the manifest is regenerated.
- Do not change generated files, thirdparty code, build output, docs, or .skill-runs artifacts unless explicitly allowed.
- For wrong-result issues, preserve SQL semantics and add/keep regression validation.
- Re-run post-patch checks before considering the patch complete.

## Review Focus

- evidence gate is satisfied before code changes
- patch scope is minimal
- allowed_files are high-confidence implementation candidates, not every related file
- required regression tests cover the issue behavior
- planner/runtime semantics are preserved
