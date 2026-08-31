# Context Pack Schema

> v0.2 note: artifact locations are relative to `.skill-runs/runs/<RUN_ID>/`. The `.skill-runs/...` examples below preserve the v0.1 logical path names.

## Purpose

`context-pack.json` and `context-pack.md` define the limited code/test context an Agent should read for a Doris/CirroData task.

The context pack is a context-slicing artifact, not a patch permission artifact.

## Location

```text
.skill-runs/context-pack/context-pack.json
.skill-runs/context-pack/context-pack.md
.skill-runs/context-pack/snippets/
```

## Producer

```bash
python3 scripts/context_pack.py
```

Current stable version:

```text
2026-08-31-v1.14-context-budget-telemetry
```

## Top-level shape

```json
{
  "version": "2026-08-31-v1.14-context-budget-telemetry",
  "task": {},
  "patch_permission": {},
  "summary": {},
  "context_files": [],
  "selected_tests": {},
  "evidence_gaps": [],
  "agent_instructions": [],
  "context_budget": {},
  "production_expansion": {}
}
```

## `context_budget`

The global budget measures serialized `context_files[]` JSON entries, including snippet text. Ranked files
that cannot fit are omitted from `context_files` and recorded in `dropped_files`; Candidate generation must
not open them as a workaround.

```json
{
  "measurement": "serialized_context_files_json_entries",
  "max_total_bytes": 262144,
  "used_total_bytes": 93520,
  "remaining_bytes": 168624,
  "max_file_read_bytes": 300000,
  "ranked_files_considered": 24,
  "files_included": 12,
  "snippet_trimmed_files": [],
  "dropped_files": []
}
```

## `task`

Mirrors task details from patch plan:

```json
{
  "query": "...",
  "task_type": "bugfix",
  "risk_type": "wrong_result",
  "modules": ["Nereids"]
}
```

## `patch_permission`

Copied from `patch-plan.json`.

Important: context pack must not override patch permission.

## `context_files[]`

Each file item:

```json
{
  "path": "fe/fe-core/src/main/java/.../PushDownAggWithDistinctThroughJoinOneSide.java",
  "score": 123.4,
  "bucket": "production",
  "priority": "high",
  "source": "direct_hint_match",
  "reason": "SQL hint maps to rule class.",
  "matched_terms": ["count", "distinct", "push_down"],
  "symbols": [],
  "snippets": [
    {
      "start_line": 1,
      "end_line": 36,
      "reason": "class definition",
      "text": "..."
    }
  ],
  "suggested_command": ""
}
```

## Context buckets

Suggested `bucket` values:

| Bucket | Meaning |
|---|---|
| `regression` | Regression test or SQL test candidate. |
| `production` | Production source code candidate. |
| `supporting` | Supporting file likely relevant for understanding. |
| `deferred` | Low-confidence or evidence-gated candidate. |
| `docs` | Documentation reference. |

## Priorities

```text
high
medium
low
```

High priority means the Agent should read it early. It does not automatically mean the Agent may edit it.

## `selected_tests`

Shape:

```json
{
  "fast": [],
  "medium": [],
  "heavy": []
}
```

Each test item may include:

```json
{
  "path": "regression-test/suites/.../x.groovy",
  "test_type": "regression_sql",
  "tier": "fast",
  "suggested_command": "bash run-regression-test.sh --run -d ... -s ...",
  "score": 100,
  "confidence": "high",
  "reasons": []
}
```

## `evidence_gaps[]`

Each evidence gap:

```json
{
  "id": "minimal_reproduction_sql",
  "status": "missing",
  "detail": "Wrong-result issue needs a concrete reproduction."
}
```

## `production_expansion`

Suggested shape:

```json
{
  "active_semantic_profiles": {
    "sql_correctness": "high",
    "aggregate_semantics": "high",
    "optimizer_planning": "high",
    "execution_engine": "low"
  },
  "sql_hints": [],
  "selected_production_candidates": [],
  "deferred_be_candidates": [],
  "recommended_reading_order": []
}
```

## Reading order contract

`recommended_reading_order` is the primary Agent guide. It should be short and evidence-aware.

For Nereids wrong-result issues, expected order:

1. direct regression case
2. suspected FE rule
3. related rewrite/planner rule
4. implementation strategy bridge
5. BE/runtime only if evidence indicates BE involvement

## Agent rules

The Agent must:

- Read `context-pack.md` before proposing a patch.
- Follow `recommended_reading_order`.
- Treat BE candidates as deferred unless evidence-backed.
- Treat selected tests as validation candidates, not proof of reproduction.

The Agent must not:

- Use context pack alone to override `patch_permission`.
- Patch all high-scoring files.
- Read the whole repository when snippets are enough.
- Ignore `evidence_gaps`.

## Relationship to regression evidence

Groovy paths in context pack are consumed by `collect_regression_evidence.py`.

The primary runner command should use:

```bash
bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

Do not use SQL extraction as the primary execution path for Groovy files.
