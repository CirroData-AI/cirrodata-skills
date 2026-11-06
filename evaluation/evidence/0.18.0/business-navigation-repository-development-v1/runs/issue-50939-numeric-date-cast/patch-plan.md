# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

Classification reasons:
- explicit task_type=wrong_result_bugfix
- bugfix keywords detected

Inferred modules: `SQLCorrectness`

## Evidence

### Available

- `task_description` status=`available` source=`query/issue`
  - Task description or issue text is available.
- `evidence_file` status=`available` source=`evidence-file`
  - Structured evidence file is available.
- `reproduction_status` status=`available` source=`evidence-file`
  - reproduction.status=imported_from_issue
- `minimal_reproduction_sql` status=`available` source=`evidence-file`
  - minimal_reproduction_sql provided by structured evidence file.
- `expected_result` status=`available` source=`evidence-file`
  - expected_result provided by structured evidence file.
- `actual_result` status=`available` source=`evidence-file`
  - actual_result provided by structured evidence file.

### Missing / weak evidence

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.
- `explain_nereids_on` status=`missing`
  - EXPLAIN with Nereids enabled is required.
- `explain_nereids_off` status=`missing`
  - Result/plan comparison with Nereids disabled is required.

## Candidate root causes

- **be_numeric_date_cast_semantics** layer=`BE Numeric-to-Date Cast` confidence=`medium`
  - Reason: Fractional numeric-to-date conversion validity belongs to the BE vectorized cast implementation.
  - Required next evidence: invalid fractional input regression; valid YYYYMMDD controls

## Context to read

### Primary
- `be/src/vec/functions/function_cast.cpp` priority=`high` source=`root-cause`
  - Declarative production candidate from be_numeric_date_cast_semantics.
- `be/src/vec/functions/function_cast.h` priority=`high` source=`root-cause`
  - Declarative production candidate from be_numeric_date_cast_semantics.

### Supporting
- `be/src/vec/functions/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from be_numeric_date_cast_semantics.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from be_numeric_date_cast_semantics.

## Recommended actions

1. Create or locate a minimal SQL reproduction before selecting a patch location.
2. Compare results with Nereids enabled and disabled.
3. Compare EXPLAIN plans and identify whether the wrong result is caused by FE planning or BE execution.
4. Do not modify optimizer rules until the wrong plan shape is confirmed.
5. Add a SQL regression case under regression-test/suites/ that fails before the fix and passes after it.

## Validation plan

### Fast
- None

### Medium
- None

### Heavy
- None

## Patch permission

- Status: **patch_allowed**
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Warnings

- No selected-tests JSON was available; run select_tests.py before patch planning.
- No test-execution-report JSON was available; run selected tests before patching when possible.
