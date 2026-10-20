# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T09:21:04Z`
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
- Selected group: `localization-bdf5849cf1e8`
- Human selection required: `false`

### Candidate Groups

- `localization-bdf5849cf1e8` score=250 gap=0: `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`

## Localization Trace

- Exact identifiers: `fastap_testbaseline_dynamic_partition_table_65`, `col_varchar`, `varchar`
- Context payload: `73034` bytes

### Required Test Mappings

- `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy` -> `localization-bdf5849cf1e8`
  - issue-level regression contract
  - active issue identifier occurrences=4
  - from context_pack
  - context relevance score=453
  - high-priority context candidate
  - exact identifier context match
  - test path

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`

## Allowed Test Files

- `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`
- `fe/fe-core/src/test/java/org/apache/doris/alter/SchemaChangeHandlerTest.java`
- `regression-test/suites/schema_change_p0/datev2/test_schema_change_varchar_to_datev2.groovy`
- `regression-test/suites/schema_change_p0/test_varchar_sc_in_complex.groovy`
- `regression-test/suites/schema_change_p0/test_varchar_schema_change.groovy`
- `regression-test/suites/schema_change_p0/test_alter_table_column.groovy`
- `regression-test/suites/schema_change_p0/test_alter_table_column_nullable.groovy`
- `regression-test/suites/schema_change_p0/test_alter_table_column_rename.groovy`
- `regression-test/data/schema_change_p0/test_alter_table_modify_column.out`
- `regression-test/data/schema_change_p0/datev2/test_schema_change_varchar_to_datev2.out`
- `regression-test/data/schema_change_p0/test_varchar_sc_in_complex.out`
- `regression-test/data/schema_change_p0/test_varchar_schema_change.out`
- `regression-test/data/schema_change_p0/test_alter_table_column.out`
- `regression-test/data/schema_change_p0/test_alter_table_column_nullable.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeJobV2.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/InternalSchemaInitializer.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/CloudSchemaChangeJobV2.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/MaterializedViewHandler.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterLightSchChangeHelper.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterOperations.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/ColocateTableIndex.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/TableProperty.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterJobV2Factory.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java`

## Required Tests

- `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`
- Expected output: `regression-test/data/schema_change_p0/test_alter_table_modify_column.out`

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
