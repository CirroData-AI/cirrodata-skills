# Patch Apply Plan

Script version: `2026-10-27-v2.6-reviewed-mapped-scope`
Generated at: `2026-10-27T06:38:44Z`
Mode: `semantic_review_required`

## Patch Permission

- Status: `patch_allowed`
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Blocked Reasons

- semantic_review_required

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-4903f94fa18d`
- Human selection required: `false`

### Candidate Groups

- `localization-4903f94fa18d` score=250 gap=0: `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`

## Localization Trace

- Exact identifiers: `substring_index`, `replication_num`, `enable_sql_cache`, `debug_skip_fold_constant`, `hash`, `properties`
- Context payload: `71678` bytes

### Required Test Mappings

- `regression-test/suites/function_p0/test_substring_index_columns.groovy` -> `localization-4903f94fa18d`
  - issue-level regression contract
  - test path names issue identifier: substring_index
  - active issue identifier occurrences=8
  - from context_pack
  - context relevance score=398
  - high-priority context candidate
  - exact identifier context match
  - test path

## Allowed Production Files

- none

## Allowed Test Files

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`
- `regression-test/suites/function_p0/test_substring_index.groovy`
- `regression-test/data/function_p0/test_substring_index_columns.out`
- `regression-test/data/function_p0/test_substring_index.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/OneRangePartitionEvaluator.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/MergeAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/RestoreCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/ExpressionUtils.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/IndexDef.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NullableAggregateFunction.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SplitMultiDistinctStrategy.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/UniqueFunction.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Hll.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
- `be/src/exprs/function/function_string_search.cpp`
- `be/src/exec/common/agg_utils.h`
- `be/src/exec/common/columns_hashing.h`
- `be/src/exec/common/columns_hashing_impl.h`

## Required Tests

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/function_p0/test_substring_index_columns.groovy`
- Expected output: `regression-test/data/function_p0/test_substring_index_columns.out`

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
