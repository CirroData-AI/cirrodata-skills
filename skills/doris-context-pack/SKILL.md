---
name: doris-context-pack
description: Generate or inspect bounded source and test context for an existing CirroData Doris run; use only for this isolated stage.
metadata:
  script_versions:
    context_pack.py: 2026-11-09-v1.32-navigation-ranking-separation
---

# Doris Context Pack

For a symlink installation, resolve this Skill's directory (Hermes `skill_view` returns `skill_dir`) to its physical directory and read `../../VERSION` from there. Run `cirrodata-skills --version` in the current Agent terminal before any workflow command. Stop if either check fails or the output differs from `cirrodata-skills <VERSION>`. For doctor, select the current `--agent-runtime`. Only for generic or an install target outside the active profile, pass its Skills-root option with the directory containing the installed link.

Operate only on an existing caller-owned workspace and bound run. Never invoke scripts directly or write under `CIRRODATA_SKILLS_ROOT`.

Obtain explicit `CIRRODATA_WORKSPACE`, `RUN_ID`, Doris repository, and base ref. Resolve
`CIRRODATA_SKILLS_ROOT` with `cirrodata-skills root`; verify the expected bundle markers. Then run:

```bash
cirrodata-skills bootstrap-check \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo /path/to/doris --base-ref origin/branch-3.1
```

Require a bound current-run plan and commit/tree/content-bound index; rebuild legacy indexes. Stop if the contract, repository state, run ID,
or parent lineage differs.

```bash
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" cirrodata-context-pack \
  RUN_ID="$RUN_ID" CIRRODATA_REPO=/path/to/doris BASE_REF=origin/branch-3.1
```

Read output only from `$CIRRODATA_WORKSPACE/runs/$RUN_ID/context-pack/`. Follow its reading order and byte
budget. Selected production files are context, not edit permission; dropped files must not be opened to
silently expand scope. An investigation-only plan remains investigation-only.

For ranking and reading guidance, read
[references/context-selection.md](references/context-selection.md) only when reviewing or debugging selection.

Use `make -C "$CIRRODATA_SKILLS_ROOT"` only through the CLI wrapper above; the wrapper maps runtime state
to the caller-owned workspace.
