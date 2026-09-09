---
name: doris-regression-evidence
description: Collect or inspect targeted Doris regression evidence for one already bootstrapped CirroData run without changing source. This explicit compatibility entry is for isolated evidence-stage operation; use doris-repair-cycle normally.
metadata:
  script_versions:
    collect_regression_evidence.py: 2026-07-15-v1.1-artifact-lineage
---

# Doris Regression Evidence

Operate only on an existing caller-owned workspace and bound run. Never invoke scripts directly or write
under `CIRRODATA_SKILLS_ROOT`.

## Required inputs

Obtain explicit `CIRRODATA_WORKSPACE`, `RUN_ID`, Doris repository, and base ref. Resolve
`CIRRODATA_SKILLS_ROOT` with `cirrodata-skills root`, verify the bundle markers, then run:

```bash
cirrodata-skills bootstrap-check \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo /path/to/doris --base-ref origin/branch-3.1
```

Require the current run's bound Context Pack. Stop if run ID, repository state, or parent lineage differs.

## Execute the stage

Prefer dry-run discovery until the operator has authorized the targeted regression environment:

```bash
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" collect-regression-evidence-dry-run \
  RUN_ID="$RUN_ID" CIRRODATA_REPO=/path/to/doris BASE_REF=origin/branch-3.1
```

For authorized real execution, replace the target with `collect-regression-evidence`. Read evidence only
from `$CIRRODATA_WORKSPACE/runs/$RUN_ID/`. Do not extract Groovy SQL as a substitute for running the suite,
and do not write, stage, or commit Doris source.

For candidate selection, classifications, and failure boundaries, read
[references/regression-stage.md](references/regression-stage.md) only when operating or debugging this stage.

Use `make -C "$CIRRODATA_SKILLS_ROOT"` only through the CLI wrapper above; the wrapper maps runtime state
to the caller-owned workspace.
