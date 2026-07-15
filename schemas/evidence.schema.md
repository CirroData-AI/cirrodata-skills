# Evidence Schema

> v0.2 note: artifact locations are relative to `.skill-runs/runs/<RUN_ID>/`. The `.skill-runs/...` examples below preserve the v0.1 logical path names.

## Purpose

`evidence.yaml` is the shared handoff artifact between investigation, regression execution, issue evidence import, patch planning, and post-patch validation.

It records whether a task is reproduced, not reproduced, imported from external evidence, or blocked by environment problems.

## Location

```text
.skill-runs/evidence.yaml
```

## Top-level shape

```yaml
evidence:
  reproduction:
    status: not_reproduced
    source: regression_runner
    confidence: high
    result_comparison: candidate_passed
    reason: Candidate regression test passed locally.
    human_review_required: false
  source_test: regression-test/suites/...
  minimal_reproduction_sql: |
    ...
  expected_result: |
    ...
  actual_result: |
    ...
  explain:
    nereids_on: |
      ...
    nereids_off: |
      ...
  regression:
    report: .skill-runs/evidence-candidates/regression-batch-execution-report.md
    candidates: []
  metadata:
    generated_by: collect_regression_evidence.py
    version: 2026-07-03-v1.0.6-suite-dir-selector-placeholders
    generated_at: "2026-07-03T00:00:00Z"
```

## `evidence.reproduction.status`

Allowed values:

| Status | Meaning | Patch effect |
|---|---|---|
| `reproduced` | Local or CI evidence reproduces the issue. | May allow patching. |
| `not_reproduced` | Candidate ran successfully but did not reproduce the issue. | Blocks wrong-result patching. |
| `environment_missing` | Runner could not execute the candidate correctly due to environment/setup. | Blocks patching. |
| `imported_from_issue` | Evidence is imported from issue/CI/user-provided material. | May allow patching with human review. |
| `pending_execution` | SQL or regression evidence was generated but not executed. | Blocks patching. |
| `partial` | Evidence is incomplete or mixed. | Blocks patching unless human overrides. |
| `skipped` | Dry-run or intentionally skipped execution. | Blocks patching. |
| `reproduced_candidate_failure` | Candidate failed with planner/runtime/assertion failure, but needs human interpretation. | Human review required. |
```

## `evidence.reproduction.source`

Allowed values:

| Source | Meaning |
|---|---|
| `regression_runner` | Produced by `collect_regression_evidence.py`. |
| `sql_extractor` | Produced by `collect_sql_evidence.py`. |
| `issue_or_ci` | Imported from issue, CI, or external report. |
| `manual` | Manually written evidence. |
| `unknown` | Source not known. |

## `result_comparison`

Common values:

| Value | Meaning |
|---|---|
| `candidate_passed` | Regression candidate passed. |
| `nereids_on_same_as_off` | SQL extractor found no Nereids on/off difference. |
| `nereids_on_differs_from_off` | SQL extractor found a Nereids on/off difference. |
| `result_mismatch` | Expected/actual mismatch detected. |
| `environment_or_external_dependency` | Failure appears environment-related. |
| `runner_selector_matched_zero_suites` | Regression runner matched zero suites. |
| `runner_selector_matched_multiple_suites` | Regression runner matched multiple suites for one candidate. |
| `dry_run` | Command was generated but not executed. |
| `unknown` | No reliable comparison. |

## Required fields by status

### `reproduced`

Recommended fields:

```yaml
evidence:
  reproduction:
    status: reproduced
    source: regression_runner
    confidence: high
  expected_result: |
    ...
  actual_result: |
    ...
```

For wrong-result tasks, expected and actual behavior must be present or referenced.

### `not_reproduced`

Required:

```yaml
evidence:
  reproduction:
    status: not_reproduced
    source: regression_runner
    result_comparison: candidate_passed
  regression:
    report: .skill-runs/evidence-candidates/regression-batch-execution-report.md
```

### `imported_from_issue`

Required:

```yaml
evidence:
  reproduction:
    status: imported_from_issue
    source: issue_or_ci
    confidence: medium
    human_review_required: true
  minimal_reproduction_sql: |
    ...
  expected_result: |
    ...
  actual_result: |
    ...
```

For planner issues, also include:

```yaml
evidence:
  explain:
    nereids_on: |
      ...
    nereids_off: |
      ...
```

## Regression runner extension

`collect_regression_evidence.py` may include:

```yaml
evidence:
  regression:
    report: .skill-runs/evidence-candidates/regression-batch-execution-report.md
    json: .skill-runs/evidence-candidates/regression-batch-execution-report.json
    selected_candidate:
      path: regression-test/suites/...
      status: not_reproduced
      comparison: candidate_passed
      returncode: 0
    candidates:
      - path: regression-test/suites/...
        suite: suite_name
        status: not_reproduced
        comparison: candidate_passed
        returncode: 0
        command: bash run-regression-test.sh --run -d ... -s ...
        log: .skill-runs/evidence-candidates/...
```

## SQL extractor extension

`collect_sql_evidence.py` may include:

```yaml
evidence:
  sql_extraction:
    report: .skill-runs/evidence-candidates/evidence-extraction-report.md
    candidate_sql: .skill-runs/evidence-candidates/candidate.sql
    outputs:
      nereids_on: .skill-runs/evidence-candidates/output/nereids-on.out
      nereids_off: .skill-runs/evidence-candidates/output/nereids-off.out
```

## Patch gate contract

`patch_planner.py` must treat the schema as follows:

- `reproduced` -> patch may be allowed if other gates pass.
- `imported_from_issue` -> patch may be allowed with human review.
- `not_reproduced` -> wrong-result patch remains `investigation_only`.
- `environment_missing` -> patch remains `investigation_only`.
- `skipped` -> patch remains `investigation_only`.
- `pending_execution` -> patch remains `investigation_only`.
- `reproduced_candidate_failure` -> human review required.

## Agent rules

The Agent must not manually edit `evidence.yaml` to upgrade status unless the user explicitly provides evidence.

The Agent may summarize evidence, but must preserve status and source semantics.
