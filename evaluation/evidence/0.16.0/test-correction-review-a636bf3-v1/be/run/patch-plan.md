# Doris Patch Plan

- Planner version: `2026-10-13-v1.24-rule-path-validation`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: Vectorized modulo on a BIGINT column containing the minimal signed integer raises INVALID_ARGUMENT for divisor minus one. Preserve division-by-zero, NULL, ordinary modulo and other signed widths. CREATE TABLE mod_boundary_input (k BIGINT NOT NULL, d BIGINT NOT NULL) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1'); INSERT INTO mod_boundary_input VALUES (-9223372036854775808, -1), (5, 2); SELECT k,d,mod(k,d) FROM mod_boundary_input ORDER BY k; [INVALID_ARGUMENT]Division of minimal signed number by minus one is an undefined behavior, -9223372036854775808 % -1. The remainder values are 0 and 1 with no arithmetic error.

Classification reasons:
- explicit task_type=bugfix
- bugfix keywords detected

Inferred modules: `SQLCorrectness`, `BEVectorizedFunctions`, `BEExecution`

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

- **be_integer_modulo_boundary** layer=`BE Integer Modulo` confidence=`medium`
  - Reason: Minimal signed integer modulo by minus one must be defined before the host-language remainder operation executes.
  - Required next evidence: typed integer boundary unit test; SQL modulo regression

## Context to read

### Primary
- `be/src/exprs/function/modulo.cpp` priority=`high` source=`root-cause`
  - Declarative production candidate from be_integer_modulo_boundary.

### Supporting
- `be/src/` priority=`medium` source=`heuristic`
  - BE execution/vectorized module inferred.
- `be/test/exprs/function/function_arithmetic_test.cpp` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from be_integer_modulo_boundary.
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from be_integer_modulo_boundary.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from be_integer_modulo_boundary.
- `be/test/` priority=`medium` source=`heuristic`
  - Prefer fast BE unit tests before heavier regression.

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
