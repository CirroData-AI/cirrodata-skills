# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

Classification reasons:
- explicit task_type=bugfix
- default classification

Inferred modules: `Catalog`, `SchemaChange`

## Evidence

### Available

- `task_description` status=`available` source=`query/issue`
  - Task description or issue text is available.
- `evidence_file` status=`available` source=`evidence-file`
  - Structured evidence file is available.
- `reproduction_status` status=`available` source=`evidence-file`
  - reproduction.status=imported_from_issue

### Missing / weak evidence

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.

## Candidate root causes

- **fe_schema_change_column_validation** layer=`FE Schema Change` confidence=`medium`
  - Reason: ALTER TABLE column changes require FE schema-change and catalog validation before planner or execution code.
  - Required next evidence: minimal ALTER TABLE reproduction; targeted schema-change regression

## Context to read

### Primary
- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java` priority=`high` source=`root-cause`
  - Declarative production candidate from fe_schema_change_column_validation.

### Supporting
- `fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from fe_schema_change_column_validation.

### Tests
- `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from fe_schema_change_column_validation.

## Recommended actions

1. Review changed files, selected tests, and risks before generating a patch.

## Validation plan

### Fast
- None

### Medium
- None

### Heavy
- None

## Patch permission

- Status: **patch_allowed**
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Warnings

- No selected-tests JSON was available; run select_tests.py before patch planning.
- No test-execution-report JSON was available; run selected tests before patching when possible.
