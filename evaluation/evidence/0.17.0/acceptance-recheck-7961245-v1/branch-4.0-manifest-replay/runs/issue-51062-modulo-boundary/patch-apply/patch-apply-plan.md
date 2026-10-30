# Patch Apply Plan

Script version: `2026-10-27-v2.6-reviewed-mapped-scope`
Generated at: `2026-10-30T06:18:08Z`
Mode: `patch_manifest`

## Patch Permission

- Status: `patch_allowed`
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-0132be61b43e`
- Human selection required: `false`

### Candidate Groups

- `localization-0132be61b43e` score=260 gap=0: `be/src/vec/functions/modulo.cpp`

## Localization Trace

- Exact identifiers: `mod`, `modulo`
- Context payload: `81208` bytes

### Required Test Mappings

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy` -> `localization-0132be61b43e`
  - issue-level regression contract
  - test path names issue identifier: mod
  - active issue identifier occurrences=1
  - from context_pack
  - context relevance score=340
  - high-priority context candidate
  - exact identifier context match
  - test path

## Allowed Production Files

- `be/src/vec/functions/modulo.cpp`

## Allowed Test Files

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- `be/test/vec/function/function_arithmetic_test.cpp`
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/use/UseCloudClusterCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalPartitionTopN.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalPartitionTopN.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/NondeterministicFunctionCollector.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DistinctPredicatesRule.java`
- `be/src/vec/aggregate_functions/aggregate_function_avg.h`
- `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp`
- `be/src/vec/aggregate_functions/aggregate_function_reader.h`
- `be/src/vec/aggregate_functions/aggregate_function_reader_first_last.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NotNullableAggregateFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/NumericArithmetic.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/HighOrderFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/PlanUtils.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/ArrayAgg.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapAgg.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapIntersect.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapUnion.java`

## Required Tests

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- Expected output: `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`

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
