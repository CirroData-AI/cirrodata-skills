---
name: doris-repair-cycle
description: Start or resume the human-approved CirroData workflow for one Apache Doris repair run using bounded evidence and explicit gates.
---
# Doris Repair Cycle

For a symlink installation, resolve this Skill's directory (Hermes `skill_view` returns `skill_dir`) to its physical directory and read `../../VERSION` from there. Run `cirrodata-skills --version` in the current Agent terminal before any workflow command. Stop if either check fails or the output differs from `cirrodata-skills <VERSION>`. For doctor, select the current `--agent-runtime`. Only for generic or an install target outside the active profile, pass its Skills-root option with the directory containing the installed link.

Use this default entry for one explicit `RUN_ID`. Resolve `CIRRODATA_SKILLS_ROOT` with
`cirrodata-skills root`; verify `Makefile` and `scripts/candidate_cycle.py`. Keep the control plane, caller-owned workspace, and Doris repository separate. Do not discover missing inputs, other runs, or historical fixes.

Run `cirrodata-skills doctor --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"`, then use the optional issue intake in [references/issue-intake.md](references/issue-intake.md) to configure a project, draft/check one
issue, and resume a selected task. It copies only explicitly named attachments and still binds through the
existing clean-checkout bootstrap contract. For operator handoff, use `cirrodata-skills tasks list --handoff` with the shared workspace, run the printed resume command for the selected task, and open its saved first-pass report with the displayed verified source SHA-256 and status command.

Alternatively stage reviewed evidence under `$CIRRODATA_WORKSPACE/inputs/$RUN_ID/` and bind directly:

```bash
cirrodata-skills bootstrap --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF" --query "reviewed issue summary" \
  --evidence "$CIRRODATA_WORKSPACE/inputs/$RUN_ID/evidence-file"
cirrodata-skills status --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

For resume, run `bootstrap-check` first. Execute only the single `next_command` reported by status through
`cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" ...`, then check status again. Never merge stages,
expand ambiguous groups, or treat Context Pack drops as readable context.

Read [references/repair-state-machine.md](references/repair-state-machine.md) when selecting or reviewing a
stage or proposing read-only investigation after a localization blocker. It defines transitions, approvals and closure.
For branch qualification or repeatable replay, read [references/branch-replay.md](references/branch-replay.md)
for mapping explanations, saved runtime options, environment checks and single-step resume.
For an explicitly requested read-only investigation, read
[references/read-only-investigation.md](references/read-only-investigation.md): use the bound summary to
separate read text, caller explanations and gaps, then select an exact request or record why to stop.
For an unmapped native planning attempt, lodge read-only evidence with `replay scope-intake`, then submit it with `replay scope-prepare --intake-token`. An independent reviewer uses `replay scope-check` and `replay scope-approve` on the proposal token. Run `cirrodata-reviewed-patch-ready` with the approved receipt to produce the native Manifest. See `docs/v0.19.0-scope-review.md` under `cirrodata-skills root` for commands, required citations and existing Manifest review.
Delegate only `ready_for_human_or_agent_patch` to `$doris-candidate-patch`. Compilation, deployment, restart,
Executor apply, commit, push, tag, PR, and issue changes require their existing explicit gates or authority.
Default closure is `committed_local`. The CLI internally uses `make -C "$CIRRODATA_SKILLS_ROOT"` and stores
runtime artifacts only in the caller workspace.
