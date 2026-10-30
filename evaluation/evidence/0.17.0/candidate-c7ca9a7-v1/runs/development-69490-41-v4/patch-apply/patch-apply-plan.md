# Patch Apply Plan

Script version: `2026-10-27-v2.6-reviewed-mapped-scope`
Generated at: `2026-10-27T06:47:31Z`
Mode: `patch_manifest`

## Patch Permission

- Status: `patch_allowed`
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Localization Decision

- Decision: `human_selected`
- Selected group: `localization-42cab174a953`
- Human selection required: `false`

### Candidate Groups

- `localization-42cab174a953` score=128 gap=0: `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`

## Localization Trace

- Exact identifiers: `master`, `key`, `hash`, `exists`, `in`
- Context payload: `97853` bytes

### Required Test Mappings

- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy` -> `localization-42cab174a953`
  - issue-level regression contract
  - test path names issue identifier: in
  - active issue identifier occurrences=70
  - from context_pack
  - context relevance score=310.5
  - high-priority context candidate
  - exact identifier context match
  - test path
  - explicit approved source/assertion review; not automatic coverage

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`

## Allowed Test Files

- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`
- `regression-test/data/nereids_p0/subquery/subquery_unnesting.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/PaimonMergePlanner.java`
- `be/src/exprs/function/function_hash.cpp`
- `be/src/exprs/function/function_jsonb.cpp`
- `be/src/format_v2/parquet/native_schema_desc.cpp`
- `fe/be-java-extensions/paimon-connector/src/main/java/org/apache/doris/paimon/PaimonJniWriter.java`
- `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergTransaction.java`
- `fe/fe-core/src/main/java/org/apache/doris/datasource/metacache/ExternalMetaCacheBudgetManager.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergMergeCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/IcebergRewriteExecutor.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/ExpressionRewrite.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SlotTypeReplacer.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/AlterTableCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergUpdateCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalIcebergMergeSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalIcebergMergeSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalIcebergTableSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalIcebergTableSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/InferSetOperatorDistinct.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/analyzer/UnboundIcebergTableSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ExpressionAnalyzer.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/CommandVisitor.java`
- `fe/fe-core/src/main/java/org/apache/doris/statistics/util/StatisticsUtil.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateTableStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateSortUnderApply.java`

## Required Tests

- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`
- Expected output: `regression-test/data/nereids_p0/subquery/subquery_unnesting.out`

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
