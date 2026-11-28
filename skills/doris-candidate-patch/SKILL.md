---
name: doris-candidate-patch
description: Create a bounded candidate patch for an already prepared CirroData Doris run without modifying the target worktree.
---

# Doris Candidate Patch

For a symlink installation, resolve this Skill's directory (Hermes `skill_view` returns `skill_dir`) to its physical directory and read `../../VERSION` from there. Run `cirrodata-skills --version` in the current Agent terminal before any workflow command. Stop if either check fails or the output differs from `cirrodata-skills <VERSION>`. For doctor, select the current `--agent-runtime`. Only for generic or an install target outside the active profile, pass its Skills-root option with the directory containing the installed link.

Generate Candidate artifacts only; never apply them to the Doris worktree. Use `doris-repair-cycle` for
normal orchestration and invoke this Skill only at `ready_for_human_or_agent_patch`.

Resolve `CIRRODATA_SKILLS_ROOT` with `cirrodata-skills root` and verify `Makefile` plus
`scripts/candidate_cycle.py`. Use only the explicit caller-owned workspace, bound `RUN_ID`, repository, and
base ref. Run `bootstrap-check`, then prepare through the CLI wrapper:

```bash
cirrodata-skills bootstrap-check --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" candidate-cycle \
  CANDIDATE_CYCLE_ACTION=prepare RUN_ID="$RUN_ID" CIRRODATA_REPO="$CIRRODATA_REPO" BASE_REF="$BASE_REF"
```

Read only contract-authorized current-run artifacts and Context Pack files. Write only
`candidate/candidate.patch` and `candidate/patch-proposal-input.json`; temporary copies belong under
`candidate/.scratch/` and must be removed. Never inspect historical fixes or prior candidates, expand the
Manifest, edit/stage/clean the repository, run builds, deploy, restart, commit, or publish.

Read [references/candidate-contract.md](references/candidate-contract.md) before drafting or finalizing; it
defines proposal fields, evidence references, exact-test coverage, finalization, and the sole repair attempt.

Finalize with the same CLI wrapper and `CANDIDATE_CYCLE_ACTION=finalize`. Continue only on
`review_executor`; obey `repair_once` exactly once, otherwise stop. The CLI internally uses
`make -C "$CIRRODATA_SKILLS_ROOT"` while keeping all runtime state in the caller workspace.
