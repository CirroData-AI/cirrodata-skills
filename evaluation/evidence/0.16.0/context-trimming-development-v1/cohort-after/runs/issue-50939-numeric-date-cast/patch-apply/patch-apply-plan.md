# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T08:49:04Z`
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
- Selected group: `localization-1a71fcb0221b`
- Human selection required: `false`

### Candidate Groups

- `localization-1a71fcb0221b` score=150 gap=0: `be/src/vec/functions/function_cast.cpp`, `be/src/vec/functions/function_cast.h`

## Localization Trace

- Exact identifiers: none
- Context payload: `49573` bytes

### Required Test Mappings

- `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy` -> `localization-1a71fcb0221b`
  - issue-level regression contract
  - from context_pack
  - context relevance score=235
  - high-priority context candidate
  - test path

## Allowed Production Files

- `be/src/vec/functions/function_cast.cpp`
- `be/src/vec/functions/function_cast.h`

## Allowed Test Files

- `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`
- `regression-test/data/correctness_p0/test_cast_date_decimal.out`

## Review Context Files

- `be/src/vec/functions/simple_function_factory.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/DatetimeFunctionBinder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DateFunctionRewrite.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyDecimalV3Comparison.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SupportJavaDateFormatter.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/AggScalarSubQueryToWindowFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CountLiteralRewrite.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/MergePercentileToArray.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SumLiteralRewrite.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/VariableToLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/WindowFunctionChecker.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java`
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ArrayLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
- `be/src/vec/aggregate_functions/aggregate_function_collect.h`
- `be/src/vec/aggregate_functions/aggregate_function_min_max.h`
- `be/src/vec/aggregate_functions/aggregate_function_topn.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/DateTimeExtractAndTransform.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp`
- `be/src/vec/aggregate_functions/aggregate_function_reader.h`
- `be/src/vec/aggregate_functions/aggregate_function_reader_first_last.h`
- `be/src/exec/olap_common.h`
- `be/src/pipeline/common/data_gen_functions/vdata_gen_function_inf.h`

## Required Tests

- `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`
- Expected output: `regression-test/data/correctness_p0/test_cast_date_decimal.out`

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
