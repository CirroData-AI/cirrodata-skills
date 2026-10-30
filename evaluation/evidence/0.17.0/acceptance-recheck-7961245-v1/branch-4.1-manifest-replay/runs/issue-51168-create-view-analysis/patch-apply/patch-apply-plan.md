# Patch Apply Plan

Script version: `2026-10-27-v2.6-reviewed-mapped-scope`
Generated at: `2026-10-30T06:17:00Z`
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

- `localization-440de98e2505` score=170 gap=0: `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`, `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`, `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`

## Localization Trace

- Exact identifiers: none
- Context payload: `69690` bytes

### Required Test Mappings

- `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy` -> `localization-440de98e2505`
  - issue-level regression contract
  - from context_pack
  - context relevance score=144
  - high-priority context candidate
  - test path
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy` -> `localization-440de98e2505`
  - issue-level regression contract
  - from context_pack
  - context relevance score=144
  - high-priority context candidate
  - test path

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`

## Allowed Test Files

- `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- `regression-test/suites/ddl_p0/create_view_nereids/create_view_nereids_fix_null.groovy`
- `regression-test/suites/ddl_p0/create_view_nereids/create_view_use_mv.groovy`
- `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_variant_nested_field.groovy`
- `regression-test/suites/nereids_p0/show/test_show_create_view.groovy`
- `regression-test/suites/nereids_rules_p0/bind_relation/bind_view_alias_star_agg.groovy`
- `regression-test/data/ddl_p0/create_view_nereids/test_create_view_nereids.out`
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`
- `regression-test/data/ddl_p0/create_view_nereids/create_view_nereids_fix_null.out`
- `regression-test/data/ddl_p0/create_view_nereids/create_view_use_mv.out`
- `regression-test/data/nereids_p0/show/test_show_create_view.out`
- `regression-test/data/nereids_rules_p0/bind_relation/bind_view_alias_star_agg.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateMaterializedViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/ShowCreateMTMVInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/SplitAggWithoutDistinct.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/DistinctAggStrategySelector.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ExpressionAnalyzer.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/PlanVisitor.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/CommandVisitor.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/types/VariantType.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/NormalizeAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SplitMultiDistinctStrategy.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/AggregateInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApprox.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApproxWeighted.java`

## Required Tests

- `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- Test file: `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- Expected output: `regression-test/data/ddl_p0/create_view_nereids/test_create_view_nereids.out`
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
