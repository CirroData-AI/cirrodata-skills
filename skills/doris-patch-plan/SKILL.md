# Skill: Doris Patch Plan

## Purpose

Create a conservative patch plan for Doris/CirroData tasks. The plan classifies the task, summarizes evidence, proposes likely root-cause areas, and decides whether patching is allowed.

This skill does not modify source code.

## Tool

```bash
python3 scripts/patch_planner.py
```

Current stable version:

```text
2026-07-02-v1.3.1-reproduction-status-call-fix
```

## When to use

Use this skill:

- after routing or PR checking
- before generating a context pack
- after evidence collection
- after selected test execution
- before any patch attempt
- after a patch to re-evaluate readiness

## Inputs

Required:

- `--query`
- `--repo-dir`
- `--base-ref`

Recommended:

- `--pr-check-report .skill-runs/pr-check-report.md`
- `--selected-tests-file .skill-runs/selected-tests.json`
- `--test-execution-report .skill-runs/test-runs/test-execution-report.json`
- `--evidence-file .skill-runs/evidence.yaml`

## Command

```bash
python3 scripts/patch_planner.py \
  --query "..." \
  --repo-dir /path/to/doris \
  --base-ref origin/branch-3.1 \
  --pr-check-report .skill-runs/pr-check-report.md \
  --selected-tests-file .skill-runs/selected-tests.json \
  --test-execution-report .skill-runs/test-runs/test-execution-report.json \
  --evidence-file .skill-runs/evidence.yaml \
  --output-json .skill-runs/patch-plan.json \
  --output-md .skill-runs/patch-plan.md
```

Equivalent Makefile target:

```bash
make doris-patch-plan \
  DORIS_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."
```

## Outputs

```text
.skill-runs/patch-plan.json
.skill-runs/patch-plan.md
```

## Patch permission states

| State | Meaning |
|---|---|
| `blocked` | Do not patch. Required inputs or policy gates are missing. |
| `investigation_only` | Continue investigation; no source modification. |
| `patch_allowed` | Patch may be attempted within context and evidence constraints. |
| `human_required` | Human approval is required before patching. |

## Evidence gate rules

For wrong-result, crash, and performance-sensitive issues:

- `reproduction.status = reproduced` may allow patching.
- `reproduction.status = imported_from_issue` may allow patching with human review.
- `reproduction.status = not_reproduced` keeps patching blocked.
- `reproduction.status = environment_missing` keeps patching blocked.
- `reproduction.status = skipped` keeps patching blocked.
- Missing expected/actual result keeps wrong-result patching blocked.

## Agent instructions

The Agent must:

- Read `patch-plan.md` before proposing code changes.
- Treat `patch_permission.status` as authoritative.
- Use the plan to drive context selection and evidence collection.
- Re-run the planner after evidence changes.
- Re-run the planner after test execution.

The Agent must not:

- Patch when status is `investigation_only` or `blocked`.
- Invent evidence to satisfy a gate.
- Treat heuristic root-cause candidates as confirmed causes.
- Expand the patch beyond context-pack candidates without human approval.

## Typical flows

### Investigation flow

```text
patch_planner -> context_pack -> collect_regression_evidence -> patch_planner -> investigation_note
```

### Patch-ready flow

```text
import_issue_evidence -> spec_change -> patch_planner -> context_pack -> apply_patch_plan
```

### Post-patch flow

```text
run_selected_tests -> collect_regression_evidence -> pr_check -> patch_planner
```

## Failure handling

If `patch_allowed` appears despite `not_reproduced`, inspect evidence parsing immediately. This is a gate bug.

If `changed_files` is missing, it is a conservative warning before patching, not proof the task is invalid.

If test execution failed, patch planner should downgrade or require investigation unless the failure is clearly unrelated and documented.
