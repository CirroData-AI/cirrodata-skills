# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.

Classification reasons:
- explicit task_type=wrong_result_bugfix
- bugfix keywords detected

Inferred modules: `SQLCorrectness`, `BEExecution`, `BEVectorizedFunctions`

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

- **fe_string_scalar_folding_consistency** layer=`FE String Scalar Constant Folding` confidence=`medium`
  - Reason: Literal folding and column execution disagreement requires contract and method-level review; the BE comparison does not automatically require a BE edit.
  - Required next evidence: function contract and direction or boundary semantics; FE method responsibility; column and folding-disabled controls; approved exact SQL and golden plan

## Context to read

### Primary
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java` priority=`high` source=`root-cause`
  - Declarative production candidate from fe_string_scalar_folding_consistency.

### Supporting
- `be/src/` priority=`medium` source=`heuristic`
  - BE execution/vectorized module inferred.
- `be/src/exprs/function/function_string_search.cpp` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from fe_string_scalar_folding_consistency.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/function_p0/test_substring_index_columns.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from fe_string_scalar_folding_consistency.
- `be/test/` priority=`medium` source=`heuristic`
  - Prefer fast BE unit tests before heavier regression.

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
