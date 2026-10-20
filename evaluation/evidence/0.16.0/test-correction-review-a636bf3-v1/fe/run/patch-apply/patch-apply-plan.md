# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-19T12:07:16Z`
Mode: `patch_manifest`

## Patch Permission

- Status: `patch_allowed`
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-440de98e2505`
- Human selection required: `false`

### Candidate Groups

- `localization-440de98e2505` score=170 gap=0: `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`, `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`, `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`

## Localization Trace

- Exact identifiers: `v_nullable`, `varchar`, `v_named`
- Context payload: `66373` bytes

### Required Test Mappings

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy` -> `localization-440de98e2505`
  - issue-level regression contract
  - active issue identifier occurrences=8
  - from context_pack
  - context relevance score=274
  - high-priority context candidate
  - exact identifier context match
  - test path
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy` -> `localization-440de98e2505`
  - issue-level regression contract
  - from context_pack
  - context relevance score=144
  - high-priority context candidate
  - test path

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`

## Allowed Test Files

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- `regression-test/suites/correctness/test_view_varchar_length.groovy`
- `regression-test/suites/data_model_p0/duplicate/storage/test_dup_tab_basic_varchar.groovy`
- `regression-test/suites/data_model_p0/duplicate/storage/test_dup_tab_basic_varchar_nullable.groovy`
- `regression-test/suites/query_p0/sql_functions/string_functions/test_code_varchar.groovy`
- `regression-test/data/ddl_p0/test_create_view_nereids.out`
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`
- `regression-test/data/correctness/test_view_varchar_length.out`
- `regression-test/data/query_p0/sql_functions/string_functions/test_code_varchar.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AdjustAggregateNullableForEmptySet.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewAggregateOnNoneAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewFilterAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewFilterProjectAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewProjectAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateMaterializedViewStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateStorageVaultStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CompoundPredicate.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/SelectStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/BaseViewStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateStageStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApprox.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApproxWeighted.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java`
- `regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy`

## Required Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- Test file: `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- Expected output: `regression-test/data/ddl_p0/test_create_view_nereids.out`
- Expected output: `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`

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
