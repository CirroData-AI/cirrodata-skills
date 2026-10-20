# Doris Patch Plan

- Planner version: `2026-10-13-v1.24-rule-path-validation`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.

Classification reasons:
- explicit task_type=bugfix
- bugfix keywords detected

Inferred modules: `Nereids`, `SQLAnalysis`, `SQLCorrectness`, `Catalog`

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

- **create_view_sql_rewrite** layer=`FE SQL Analysis` confidence=`medium`
  - Reason: Persisting or re-analyzing a Nereids view requires create-view rewriting, star expansion, and scoped slot binding.
  - Required next evidence: minimal SQL reproduction; SHOW CREATE VIEW or analyzer comparison; explicit-projection control

## Context to read

### Primary
- `fe/fe-core/src/main/java/org/apache/doris/nereids/` priority=`high` source=`heuristic`
  - Nereids module inferred.
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java` priority=`high` source=`root-cause`
  - Declarative production candidate from create_view_sql_rewrite.
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` priority=`high` source=`root-cause`
  - Declarative production candidate from create_view_sql_rewrite.
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java` priority=`high` source=`root-cause`
  - Declarative production candidate from create_view_sql_rewrite.

### Supporting
- `fe/fe-core/src/main/java/org/apache/doris/analysis/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from create_view_sql_rewrite.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from create_view_sql_rewrite.
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from create_view_sql_rewrite.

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
