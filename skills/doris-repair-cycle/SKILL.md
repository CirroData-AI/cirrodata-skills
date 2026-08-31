---
name: doris-repair-cycle
description: Orchestrate the human-approved CirroData workflow for an Apache Doris issue from evidence and bounded planning through candidate generation, manifest-constrained execution, exact verification, and local delivery closure. Use this as the default public entry point when starting, resuming, inspecting, or deciding the next safe action for a Doris repair run; delegate only the bounded candidate-generation stage to doris-candidate-patch.
---

# Doris Repair Cycle

Use this as the public entry point for a CirroData repair run. Preserve every evidence, manifest, runtime, verification, and human-authorization gate; do not turn the workflow into an unattended repair loop.

## Locate the control plane

Resolve `CIRRODATA_SKILLS_ROOT` in this strict order:

1. Use the existing `CIRRODATA_SKILLS_ROOT` environment variable only when it points to a directory containing both `Makefile` and `scripts/candidate_cycle.py`.
2. Otherwise run `cirrodata-skills root`, use its single-line output, and verify the same markers. This is the required fallback when Hermes or another runtime copied this Skill away from the installed bundle.
3. Otherwise resolve this `SKILL.md` and walk upward until both markers exist.

If all three methods fail, stop as `environment_blocked`. Report that the CirroData wheel must be installed and the `cirrodata-skills` executable must be on `PATH`; do not search unrelated directories or assume the current working directory is the control-plane root.

Run every Make target with the resolved root:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" <target> \
  RUN_ID=<run-id> \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1
```

Treat the target Doris checkout and the control-plane root as different repositories. Write workflow artifacts only under the run directory selected by the control plane.

In Codex this Skill may be invoked as `$doris-repair-cycle`; in Hermes invoke it as `/doris-repair-cycle`. Preserve the same workflow and approval gates in either runtime.

Before starting or resuming, use the same read-only product check in either runtime:

```bash
cirrodata-skills doctor \
  --repo "$CIRRODATA_REPO" \
  --base-ref "$BASE_REF"
```

Add `--runtime-root` or `--regression-jar` only when those optional runtime inputs are part of the
current validation. Stop on `product_installation_blocked`, `input_blocked`, or `environment_blocked`
according to the reported category; do not treat one category as another or repair it by editing source.

## Bind inputs before reading the repository

Require the operator to provide `RUN_ID`, `CIRRODATA_REPO`, `BASE_REF`, `CIRRODATA_WORKSPACE`, a non-empty issue summary, and explicit evidence files. Require every evidence file to be staged under `$CIRRODATA_WORKSPACE/inputs/$RUN_ID/`. Do not search the filesystem, other `.skill-runs`, prior candidates, Git history, issue/PR fixes, or guessed worktrees to fill a missing input.

Before reading source, building an index, or invoking any Make target, run:

```bash
cirrodata-skills bootstrap \
  --workspace "$CIRRODATA_WORKSPACE" \
  --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" \
  --base-ref "$BASE_REF" \
  --query "<reviewed issue summary>" \
  --evidence "$CIRRODATA_WORKSPACE/inputs/$RUN_ID/<evidence-file>"
```

The bootstrap requires a clean worktree whose `HEAD` equals `BASE_REF` and writes `repair-cycle-input.json` under the current run only. If any input is missing, the repository is dirty, a path is outside the contract, or the run already exists, stop as `input_blocked`. Never clean, stash, reset, or choose another repository automatically.

After `environment_blocked` or a tool-permission interruption, run `cirrodata-skills bootstrap-check` with the same four bindings before resuming. Then run the unified status command below. Do not reuse paths learned through exploratory searches. Read only the contract's `allowed_read_roots`.

## Decide where to start

1. Reuse the caller's explicit `RUN_ID` only after `bootstrap-check` succeeds. Do not search other runs for missing artifacts.
2. Run:

   ```bash
   cirrodata-skills status --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
   ```

3. Treat its `authoritative_stage`, blocker category, token requirement, worktree-mutation permission,
   and `next_command` as the default operator view. Execute at most that one next command, then rerun
   `status`. Do not manually combine lower-level reports when the status output is decisive.
4. For a newly bound run whose status is `inputs_bound`, start with `cirrodata-investigation-flow` when
   reproduction or expected/actual evidence is incomplete, or `cirrodata-patch-ready-flow` when reviewed
   issue/CI evidence already establishes the failure. Status deliberately does not guess evidence completeness.
5. Open the named authoritative artifact only to review a reported blocker or human token. Stop on repository,
   base-ref, run identity, lineage, or artifact hash drift.

If the edit manifest reports `localization.decision = ambiguous`, stop before Candidate preparation.
`allowed_files` must be empty in this state. Review the ranked candidate groups in
`patch-apply/patch-apply-plan.md`, choose exactly one stable `group_id`, and regenerate the manifest with:

```bash
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" apply-patch-plan \
  RUN_ID="$RUN_ID" \
  LOCALIZATION_GROUP=<reviewed-group-id>
```

Do not merge candidate groups or enlarge `allowed_files` to avoid this gate.

For an executable manifest, confirm `localization_trace.unmapped_required_tests` is empty and every
`required_tests` entry has one corresponding mapping. Treat Context Pack `context_budget.max_total_bytes` as
a hard bound; do not read budget-dropped repository files during Candidate generation.

## Orchestrate the repair

Follow this sequence without merging gates:

```text
evidence
  -> patch plan and context pack
  -> spec change and patch-edit manifest
  -> candidate cycle prepare
  -> doris-candidate-patch
  -> candidate cycle finalize
  -> human-reviewed executor token and apply
  -> runtime preflight
  -> exact required tests and issue reproduction
  -> patch verification
  -> human-reviewed commit token
  -> committed_local delivery closure
```

Use the compatibility stage skills only when an operator explicitly requests an individual stage:

- `$doris-patch-plan`: inspect or regenerate conservative patch permission.
- `$doris-context-pack`: inspect or regenerate bounded source/test context.
- `$doris-regression-evidence`: collect Groovy regression evidence.

Do not invoke those compatibility skills merely because their names resemble a substep; the high-level Make workflows already orchestrate them.

## Generate the candidate

Normally follow the command printed by `cirrodata-skills status`. Candidate preparation still resolves to
the installed CLI below, keeping the caller-owned workspace and bootstrap gate active:

```bash
cirrodata-skills make --workspace "$CIRRODATA_WORKSPACE" candidate-cycle \
  CANDIDATE_CYCLE_ACTION=prepare \
  RUN_ID=<run-id> \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1
```

When the state is `ready_for_human_or_agent_patch`, use `$doris-candidate-patch`. That skill may write only the current run's `candidate/candidate.patch` and `candidate/patch-proposal-input.json`; it must not edit the Doris worktree.

Finalize with `CANDIDATE_CYCLE_ACTION=finalize`. Continue only when the deterministic next action is `review_executor`. `repair_once` applies only to explicitly classified pre-execution Candidate-artifact defects and cannot expand the manifest or required tests. Treat localization/scope errors, environment problems, contract/policy drift, and every compile or test failure after executor apply as non-repairable in this cycle; route them upstream or into verification/failure analysis instead of rewriting source.

## Execute and verify

Require human review of every executor approval token. After apply, run runtime preflight before tests. Treat these conclusions distinctly:

- `issue_verified`: exact contract and bound before/after issue behavior passed; commit planning may continue.
- `contractually_verified`: required tests passed but issue behavior was not fully bound; do not issue a commit token.
- `environment_blocked`: preserve evidence and stop until the environment is corrected.
- `blocked`: stop on scope, lineage, repository, test-set, or behavior failure.

Do not automatically compile, deploy, restart FE/BE, commit, push, create a PR, or modify an issue. These remain explicit operator actions. End the default workflow at `committed_local`; record fork or upstream delivery only after a separately authorized external action actually occurred.

## Handle failure

Run the existing failure analyzer and follow its bounded next action. It classifies and records failures but does not authorize an automatic post-test source refinement. Environment, toolchain, and unrelated baseline failures must remain blocked rather than causing source edits.

## Compatibility boundary

Keep `doris-candidate-patch`, `doris-patch-plan`, `doris-context-pack`, and `doris-regression-evidence` available under their existing names. Treat the latter three as explicit compatibility/internal-stage entry points. Do not change their underlying planning, context, or evidence semantics in this product-shape batch.
