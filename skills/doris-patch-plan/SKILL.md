---
name: doris-patch-plan
description: Generate or inspect the conservative evidence-gated patch plan and patch permission for one CirroData Doris run without editing source. This is an explicit compatibility/internal-stage entry point; use it when an operator asks to run, debug, or review patch planning alone, and use doris-repair-cycle for the normal end-to-end repair workflow.
---

# Doris Patch Plan

This compatibility name remains available for explicit stage operation. Use `$doris-repair-cycle` as the default public workflow entry.

## Locate the control plane

Resolve `CIRRODATA_SKILLS_ROOT` in this strict order: (1) accept the existing environment variable only if it contains `Makefile` and `scripts/patch_planner.py`; (2) otherwise run `cirrodata-skills root` and verify those markers; (3) otherwise walk upward from this resolved `SKILL.md` and verify them. The CLI fallback is required for detached Hermes Skill copies. If all methods fail, stop as `environment_blocked`, require an installed CirroData wheel with `cirrodata-skills` on `PATH`, and do not search unrelated directories. Run Make targets with `make -C "$CIRRODATA_SKILLS_ROOT"`; invoke the script by absolute path under that root. Do not depend on the caller's current directory.

For a direct compatibility-stage invocation, set `RUN_DIR="$CIRRODATA_SKILLS_ROOT/.skill-runs/runs/<run-id>"`. Use only absolute paths derived from it below.

## Purpose

Create a conservative patch plan for Doris/CirroData tasks. The plan classifies the task, summarizes evidence, proposes likely root-cause areas, and decides whether patching is allowed.

This skill does not modify source code.

## Tool

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/patch_planner.py"
```

Current stable version:

```text
2026-07-28-v1.9-mysql-local-load-routing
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

- `--pr-check-report $RUN_DIR/pr-check-report.md`
- `--selected-tests-file $RUN_DIR/selected-tests.json`
- `--test-execution-report $RUN_DIR/test-runs/test-execution-report.json`
- `--evidence-file $RUN_DIR/evidence.yaml`

## Command

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/patch_planner.py" \
  --query "..." \
  --repo-dir /path/to/doris \
  --base-ref origin/branch-3.1 \
  --pr-check-report "$RUN_DIR/pr-check-report.md" \
  --selected-tests-file "$RUN_DIR/selected-tests.json" \
  --test-execution-report "$RUN_DIR/test-runs/test-execution-report.json" \
  --evidence-file "$RUN_DIR/evidence.yaml" \
  --output-json "$RUN_DIR/patch-plan.json" \
  --output-md "$RUN_DIR/patch-plan.md"
```

Equivalent Makefile target:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" cirrodata-patch-plan \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."
```

## Outputs

```text
$RUN_DIR/patch-plan.json
$RUN_DIR/patch-plan.md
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
- Stop when the edit manifest reports `localization.decision = ambiguous`; review its candidate groups and
  regenerate with one human-selected `LOCALIZATION_GROUP` instead of combining the groups.

The Agent must not:

- Patch when status is `investigation_only` or `blocked`.
- Invent evidence to satisfy a gate.
- Treat heuristic root-cause candidates as confirmed causes.
- Expand the patch beyond context-pack candidates without human approval.
- Treat multiple close-scoring implementation groups as one editable scope.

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
