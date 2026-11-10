# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `crash_or_memory_bugfix`
- Risk level: `high`
- Patch permission: **investigation_only**
- Changed files: 0

## Task

Query: int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

Classification reasons:
- explicit task_type=crash_or_memory_bugfix
- default classification

Inferred modules: `SQLCorrectness`, `BEExecution`, `BEVectorizedFunctions`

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
- `crash_stack_or_sanitizer` status=`missing`
  - Crash tasks require sanitizer log, core stack, or top user frame.

## Candidate root causes

- **be_integer_division_boundary** layer=`BE Integer Division` confidence=`medium`
  - Reason: Minimal signed integer division by minus one must be guarded in the BE arithmetic implementation without crashing the process.
  - Required next evidence: boundary SQL regression; ordinary-row control; BE health check

## Context to read

### Primary
- `be/src/vec/functions/int_div.h` priority=`high` source=`root-cause`
  - Declarative production candidate from be_integer_division_boundary.

### Supporting
- `be/src/` priority=`medium` source=`heuristic`
  - BE execution/vectorized module inferred.
- `be/src/vec/functions/function_binary_arithmetic.h` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from be_integer_division_boundary.
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from be_integer_division_boundary.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from be_integer_division_boundary.
- `be/test/` priority=`medium` source=`heuristic`
  - Prefer fast BE unit tests before heavier regression.

## Recommended actions

1. Collect the top user-code stack frame from ASan/TSan/GDB before patching.
2. Prefer a minimal unit test or reproduction command that triggers the crash.
3. Inspect lifetime, ownership, cancellation, and thread-safety boundaries around the top frame.

## Validation plan

### Fast
- None

### Medium
- None

### Heavy
- None

## Patch permission

- Status: **investigation_only**
- Reason: Crash/memory bug lacks sanitizer/core stack evidence.
- Required before patch:
  - `crash_stack_or_sanitizer`

## Evidence file schema

```yaml
# Generic evidence file schema. Fill only fields relevant to the task type.
evidence:
  minimal_reproduction_sql: |
    CREATE TABLE ...;
    INSERT INTO ...;
    SELECT count(distinct ...) FROM ...;
  expected_result: |
    ...
  actual_result: |
    ...
  explain:
    nereids_on: |
      EXPLAIN ... with enable_nereids_planner=true
    nereids_off: |
      EXPLAIN ... with enable_nereids_planner=false or legacy planner
  crash:
    top_user_frame: "be/src/...:123"
    stack: |
      ...
  performance:
    baseline: "..."
    current: "..."
    profile: |
      ...
```

## Warnings

- No selected-tests JSON was available; run select_tests.py before patch planning.
- No test-execution-report JSON was available; run selected tests before patching when possible.
