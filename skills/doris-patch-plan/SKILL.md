---
name: doris-patch-plan
description: Generate or inspect the bounded patch plan for an existing CirroData Doris run; use only for the isolated planning stage.
metadata:
  script_versions:
    patch_planner.py: 2026-10-27-v1.26-reviewed-semantic-families
---

# Doris Patch Plan

For a symlink installation, resolve this Skill's directory (Hermes `skill_view` returns `skill_dir`) to its physical directory and read `../../VERSION` from there. Run `cirrodata-skills --version` in the current Agent terminal before any workflow command. Stop if either check fails or the output differs from `cirrodata-skills <VERSION>`. For doctor, select the current `--agent-runtime`. Only for generic or an install target outside the active profile, pass its Skills-root option with the directory containing the installed link.

Operate only on an existing caller-owned workspace and bound run. Never invoke scripts directly or write under `CIRRODATA_SKILLS_ROOT`.

Obtain explicit `CIRRODATA_WORKSPACE`, `RUN_ID`, Doris repository, and base ref from the operator or the run's `repair-cycle-input.json`. Resolve `CIRRODATA_SKILLS_ROOT` with `cirrodata-skills root`; verify it
contains `Makefile` and `scripts/patch_planner.py`.

Before planning, run:

```bash
cirrodata-skills bootstrap-check \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo /path/to/doris --base-ref origin/branch-3.1
```
Stop as `input_blocked` if the bootstrap contract is absent, unbound, or mismatched.

```bash
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" cirrodata-patch-plan \
  RUN_ID="$RUN_ID" CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 QUERY="reviewed issue summary"
```
Read outputs only from `$CIRRODATA_WORKSPACE/runs/$RUN_ID/`. Require every artifact to have bound lineage
for this run. `blocked` and `investigation_only` never authorize source edits. If localization is ambiguous,
stop for one reviewed group selection; do not combine candidate groups.

For detailed states, evidence gates, and failure handling, read
[references/planning-stage.md](references/planning-stage.md) only when reviewing or debugging this stage.

Use `make -C "$CIRRODATA_SKILLS_ROOT"` only through the CLI wrapper above; the wrapper owns the writable
`RUNS_ROOT` and `INDEX_DIR` mapping.
