# Doris Investigation Flow

> Current Makefile runs are isolated under `.skill-runs/runs/<RUN_ID>/`. Paths below that start with `.skill-runs/` describe the v0.1 logical layout and should be interpreted relative to the current `RUN_DIR`.

## Purpose

Use this workflow when a Doris/CirroData issue is not yet safe to patch. It is the default path for wrong-result, crash, performance regression, planner/runtime uncertainty, or any task without strong reproduction evidence.

The goal is to produce a grounded investigation package:

- task classification
- patch permission decision
- context pack
- regression evidence
- evidence gaps
- next actions

This workflow must not modify Doris source code.

## When to use

Use this workflow when any of the following is true:

- The task mentions wrong result, incorrect SQL result, crash, core dump, NPE, planner exception, performance regression, or nondeterministic behavior.
- `patch_planner.py` returns `investigation_only`, `blocked`, or `human_required`.
- Local regression evidence is `not_reproduced`, `environment_missing`, `skipped`, or unavailable.
- The issue has no minimal reproduction, no expected/actual result, or no failing CI evidence.

## Inputs

Required:

- `CIRRODATA_REPO`: local Doris/CirroData repository path
- `QUERY`: natural-language issue or task description
- `BASE_REF`: comparison branch, usually `origin/branch-3.1`

Optional:

- `.skill-runs/evidence.yaml`
- `.skill-runs/selected-tests.json`
- `.skill-runs/test-runs/test-execution-report.json`
- `.generated/repo-index/*`
- `.generated/repo-index/history-*.jsonl`

## Commands

Recommended Makefile entry:

```bash
make cirrodata-investigation-flow \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="修复 Nereids 下 count distinct 查询结果错误"
```

Equivalent staged commands:

```bash
make cirrodata-patch-plan \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."

make cirrodata-context-pack \
  CIRRODATA_REPO=/path/to/doris

make collect-regression-evidence \
  CIRRODATA_REPO=/path/to/doris \
  REGRESSION_MAX_CANDIDATES=5

make cirrodata-patch-plan \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."

make investigation-note \
  CIRRODATA_REPO=/path/to/doris
```

## Expected artifacts

```text
.skill-runs/
├── patch-plan.json
├── patch-plan.md
├── context-pack/
│   ├── context-pack.json
│   ├── context-pack.md
│   └── snippets/
├── evidence.yaml
├── evidence-candidates/
│   ├── regression-batch-execution-report.md
│   ├── regression-batch-execution-report.json
│   └── regression-candidates/
├── investigation-note.md
├── investigation-plan.json
└── evidence.todo.yaml
```

## Decision rules

### Patch remains blocked

Keep `patch_permission.status = investigation_only` when:

- regression evidence is `not_reproduced`
- regression evidence is `environment_missing`
- regression evidence is `skipped`
- issue evidence is incomplete
- wrong-result reproduction lacks expected/actual result
- the regression runner matched zero suites or multiple suites

### Patch can move forward only with human review

Patch may move to `patch_allowed` only when:

- `evidence.reproduction.status = reproduced`, or
- `evidence.reproduction.status = imported_from_issue`, and
- the evidence contains enough expected/actual behavior to constrain the patch.

Wrong-result patches must not be attempted from heuristic context alone.

## Agent rules

The Agent must:

- Read `patch-plan.md` before `context-pack.md`.
- Read `context-pack.md` before proposing code changes.
- Treat `not_reproduced` as a hard stop for wrong-result patching.
- Prefer `collect_regression_evidence.py` over SQL extraction for Groovy regression tests.
- Use `collect_sql_evidence.py` only for standalone SQL, issue SQL, or debugging.
- Not modify source files in this workflow.

The Agent must not:

- Infer a root cause solely from a matching file name.
- Treat passing candidate tests as proof the issue is fixed.
- Treat `Test 0 suites` or `Test >1 suites` as valid evidence.
- Patch BE runtime files without BE-specific evidence.

## Exit criteria

The flow is complete when one of the following is true:

1. Evidence is sufficient and `patch_planner.py` returns `patch_allowed` or `human_required`.
2. Evidence is insufficient and `investigation-note.md` clearly lists what must be collected next.
3. Local candidates are all `not_reproduced` or `environment_missing`, and the next step is importing issue/CI evidence.

## Next workflow

- If patch is still blocked: collect/import stronger evidence.
- If patch is allowed: run `patch-ready-flow.md`.
- After human or Agent patching: run `post-patch-check.md`.
