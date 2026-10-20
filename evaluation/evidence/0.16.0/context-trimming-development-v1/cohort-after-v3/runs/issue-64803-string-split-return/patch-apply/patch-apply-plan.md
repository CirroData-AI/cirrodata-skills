# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T09:03:15Z`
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
- Selected group: `localization-42869c3b5a6e`
- Human selection required: `false`

### Candidate Groups

- `localization-42869c3b5a6e` score=250 gap=0: `be/src/vec/functions/function_string.h`, `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`

## Localization Trace

- Exact identifiers: `split_by_string`
- Context payload: `66057` bytes

### Required Test Mappings

- `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy` -> `localization-42869c3b5a6e`
  - issue-level regression contract
  - test path names issue identifier: split_by_string
  - active issue identifier occurrences=40
  - from context_pack
  - context relevance score=328
  - high-priority context candidate
  - exact identifier context match
  - test path
- `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy` -> `localization-42869c3b5a6e`
  - issue-level regression contract
  - active issue identifier occurrences=39
  - from context_pack
  - context relevance score=316
  - high-priority context candidate
  - exact identifier context match
  - test path

## Allowed Production Files

- `be/src/vec/functions/function_string.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`

## Allowed Test Files

- `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`
- `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
- `regression-test/data/query_p0/sql_functions/string_functions/test_split_by_string.out`
- `regression-test/data/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java`
- `be/src/vec/functions/round.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/NativeInsertStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java`
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/NullLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowLoadStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowStreamLoadStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/StructLiteral.java`
- `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/LoadCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java`
- `be/src/runtime/user_function_cache.cpp`
- `be/src/vec/sink/load_stream_map_pool.cpp`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`
- `be/src/runtime/exec_env.h`
- `be/src/runtime/runtime_state.h`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/ExpressionTranslator.java`
- `be/src/runtime/load_stream.cpp`
- `be/src/runtime/fragment_mgr.cpp`
- `be/src/runtime/snapshot_loader.cpp`
- `be/src/vec/exec/format/parquet/vparquet_column_reader.cpp`
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.cpp`
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.h`
- `be/src/runtime/load_channel.cpp`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/OneRangePartitionEvaluator.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/AggScalarSubQueryToWindowFunction.java`

## Required Tests

- `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`
- `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`
- Test file: `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
- Expected output: `regression-test/data/query_p0/sql_functions/string_functions/test_split_by_string.out`
- Expected output: `regression-test/data/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.out`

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
