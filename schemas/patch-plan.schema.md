# Patch Plan Schema

> v0.2 note: artifact locations are relative to `.skill-runs/runs/<RUN_ID>/`. The `.skill-runs/...` examples below preserve the v0.1 logical path names.

## Purpose

`patch-plan.json` is the patch-control artifact produced by `patch_planner.py`. It tells the Agent what the task is, what evidence exists, what context to read, what actions to take, and whether patching is allowed.

## Location

```text
.skill-runs/patch-plan.json
.skill-runs/patch-plan.md
```

## Producer

```bash
python3 scripts/patch_planner.py
```

Current stable version:

```text
2026-07-02-v1.3.1-reproduction-status-call-fix
```

## Top-level shape

```json
{
  "version": "2026-07-02-v1.3.1-reproduction-status-call-fix",
  "task": {},
  "evidence": {
    "available": [],
    "missing": []
  },
  "candidate_root_causes": [],
  "context_to_read": {
    "primary": [],
    "supporting": [],
    "deferred": []
  },
  "recommended_actions": [],
  "validation_plan": {},
  "patch_permission": {},
  "warnings": [],
  "inputs": {}
}
```

## `task`

Suggested fields:

```json
{
  "query": "修复 Nereids 下 count distinct 查询结果错误",
  "task_type": "bugfix",
  "risk_type": "wrong_result",
  "modules": ["Nereids", "SQLCorrectness"],
  "base_ref": "origin/branch-3.1"
}
```

## `evidence.available[]`

Each item:

```json
{
  "id": "reproduction_status",
  "status": "weak",
  "detail": "Current environment did not reproduce the wrong result.",
  "source": ".skill-runs/evidence.yaml"
}
```

Common IDs:

```text
task_description
evidence_file
reproduction_status
minimal_reproduction_sql
expected_result
actual_result
explain_nereids_on
explain_nereids_off
pr_check
selected_tests
test_execution
regression_evidence
changed_files
```

## `evidence.missing[]`

Each item:

```json
{
  "id": "changed_files",
  "status": "missing",
  "detail": "No changed files were provided. Planning will be conservative.",
  "source": ""
}
```

Missing evidence does not always block investigation, but can block patching.

## `candidate_root_causes[]`

Each item:

```json
{
  "id": "nereids_plan_generation",
  "layer": "FE optimizer",
  "confidence": "medium",
  "reason": "Task mentions Nereids and count distinct wrong result.",
  "required_next_evidence": ["minimal_reproduction_sql", "expected_result", "actual_result"],
  "production_candidates": ["fe/fe-core/src/main/java/.../Implementation.java"],
  "review_context": ["fe/fe-core/src/main/java/.../related/"],
  "test_candidates": ["regression-test/suites/.../focused_case.groovy"],
  "suggested_context": ["fe/fe-core/src/main/java/...", "regression-test/suites/..."]
}
```

For new v0.8 artifacts, `production_candidates`, `review_context`, and `test_candidates` are the
authoritative typed scopes. `suggested_context` is their flattened compatibility view for older readers;
it must not be used to promote review-only paths into editable Manifest scope. Root causes remain
hypotheses, not facts.

## `context_to_read`

Suggested buckets:

```json
{
  "primary": [
    {
      "path": "fe/fe-core/src/main/java/.../PushDownAggWithDistinctThroughJoinOneSide.java",
      "reason": "Direct SQL hint match.",
      "priority": "high",
      "source": "heuristic"
    }
  ],
  "supporting": [],
  "deferred": []
}
```

## `patch_permission`

Required shape:

```json
{
  "status": "investigation_only",
  "reason": "Current environment did not reproduce the wrong result; keep patching blocked.",
  "required_before_patch": ["reproduction.status=reproduced or imported_from_issue"]
}
```

Allowed statuses:

| Status | Meaning |
|---|---|
| `blocked` | Do not patch. Required gating data is missing. |
| `investigation_only` | Continue investigation only. |
| `patch_allowed` | Patch may be attempted within constraints. |
| `human_required` | Human review or approval required before patch. |

## Permission rules

For wrong-result issues:

```text
reproduction.status = reproduced
  -> patch_allowed or human_required

reproduction.status = imported_from_issue
  -> patch_allowed with human review

reproduction.status = not_reproduced
  -> investigation_only

reproduction.status = environment_missing
  -> investigation_only

reproduction.status = skipped
  -> investigation_only
```

## `validation_plan`

Suggested fields:

```json
{
  "required_tests": [],
  "recommended_tests": [],
  "manual_checks": [],
  "post_patch_commands": []
}
```

## Agent rules

The Agent must:

- Treat `patch_permission.status` as the source of truth.
- Use `context_to_read` to build or inspect the context pack.
- Use `recommended_actions` for next workflow steps.
- Re-run patch planner after evidence changes.

The Agent must not:

- Patch when status is `investigation_only` or `blocked`.
- Upgrade permission without evidence.
- Treat hypotheses as confirmed root causes.
- Ignore `required_before_patch`.
