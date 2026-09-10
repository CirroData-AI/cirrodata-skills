# Doris Post-Patch Check

> Current Makefile runs are isolated under `.skill-runs/runs/<RUN_ID>/`. Paths below that start with `.skill-runs/` describe the v0.1 logical layout and should be interpreted relative to the current `RUN_DIR`.

## Purpose

Use this workflow after a human or Agent has modified Doris/CirroData source code.

The goal is to validate the patch using selected tests, regression evidence, PR readiness checks, and patch gate re-evaluation.

## When to use

Use this workflow whenever there are source changes in the Doris repository.

Examples:

- FE/Nereids rule change
- BE runtime change
- SQL function semantics change
- regression test addition
- bugfix patch from an Agent

## Inputs

Required:

- `CIRRODATA_REPO`
- `BASE_REF`
- `QUERY`
- changed files in the Doris repo

Recommended:

- `.skill-runs/evidence.yaml`
- `.skill-runs/context-pack/context-pack.json`
- `.skill-runs/selected-tests.json`

## Makefile entry

```bash
make cirrodata-post-patch-check \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."
```

## Equivalent staged commands

```bash
make select-tests-from-diff \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."

make run-selected-tests \
  CIRRODATA_REPO=/path/to/doris \
  TEST_TIERS=fast \
  TEST_MAX_TESTS=3

make collect-regression-evidence \
  CIRRODATA_REPO=/path/to/doris \
  REGRESSION_MAX_CANDIDATES=5

make cirrodata-pr-check \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."

make cirrodata-patch-plan \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."
```

## Expected artifacts

```text
.skill-runs/
├── selected-tests.json
├── selected-tests.md
├── test-runs/
│   ├── test-execution-report.json
│   ├── test-execution-report.md
│   └── logs/
├── evidence.yaml
├── evidence-candidates/
│   ├── regression-batch-execution-report.md
│   └── regression-batch-execution-report.json
├── pr-check-report.md
├── pr-check-report.json
├── patch-plan.json
└── patch-plan.md
```

## Pass criteria

A patch is not considered ready unless:

- selected fast tests pass or have documented environment blockers
- regression evidence is consistent with the intended fix
- `pr_check.py` does not report `needs_changes`
- `patch_planner.py` does not downgrade permission due to failed evidence
- the patch includes appropriate regression tests or a clear reason why not

## Failure handling

If selected tests fail:

1. Inspect `.skill-runs/test-runs/test-execution-report.md`.
2. Classify failure: compile error, test assertion failure, timeout, environment, crash, sanitizer.
3. Feed the failure back into patch planning.
4. Do not expand patch scope until the failure is understood.

If regression evidence is `not_reproduced` after patch:

- For a bugfix, this may mean the candidate did not cover the issue.
- Import issue/CI evidence or add a targeted regression test.

If regression evidence is `reproduced` after patch:

- The patch did not fix the issue or introduced a related failure.
- Return to investigation flow.

## Agent rules

The Agent must:

- Use reports, not raw intuition, to decide next action.
- Keep failure analysis tied to logs.
- Avoid editing new files until current failure is classified.
- Produce a short validation summary for reviewers.

The Agent must not:

- Ignore failing selected tests.
- Treat environment failures as test passes.
- Hide flaky or skipped tests.
- Generate PR text before validation artifacts exist.

## Exit criteria

This workflow exits when:

- the patch is validated and PR-ready, or
- failures are classified and the task returns to patch-ready or investigation flow.
