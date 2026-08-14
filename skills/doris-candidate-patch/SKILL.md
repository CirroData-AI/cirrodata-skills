---
name: doris-candidate-patch
description: Generate a reviewable Apache Doris candidate patch and proposal draft from a ready CirroData run without modifying the target worktree. Use when a run has patch evidence, a context pack, a spec change, and an executable patch-edit manifest, and an agent needs to analyze the bounded source context, produce candidate.patch plus patch-proposal-input.json, or return an explicit no-safe-patch blocker before manifest-constrained execution.
---

# Doris Candidate Patch

Generate the Candidate Patch artifacts; do not apply them to the Doris worktree.

Use `doris-repair-cycle` as the default public workflow entry. Invoke this Skill directly only for the bounded candidate-generation stage of an already prepared run (`$doris-candidate-patch` in Codex or `/doris-candidate-patch` in Hermes).

## Locate the control plane

Resolve `CIRRODATA_SKILLS_ROOT` in this strict order: (1) accept the existing environment variable only if it contains `Makefile` and `scripts/candidate_cycle.py`; (2) otherwise run `cirrodata-skills root` and verify those markers; (3) otherwise walk upward from this resolved `SKILL.md` and verify them. The CLI fallback is required for detached Hermes Skill copies. If all methods fail, stop as `environment_blocked`, require an installed CirroData wheel with `cirrodata-skills` on `PATH`, and do not search unrelated directories. Run every Make command below with `make -C "$CIRRODATA_SKILLS_ROOT"`; never depend on the caller's current directory.

## Preconditions

1. Reuse one explicit `RUN_ID` for the whole attempt.
2. Run `make -C "$CIRRODATA_SKILLS_ROOT" candidate-cycle CANDIDATE_CYCLE_ACTION=prepare RUN_ID=<id> CIRRODATA_REPO=<repo>`.
3. Read `<RUN_DIR>/agent-patch-loop/loop-state.json` and require status `ready_for_human_or_agent_patch`.
4. Require `cirrodata.loop-state/v2`; copy no attempt fields into the draft, but treat `candidate_generation.attempt` as the immutable identity and budget for this generation.
5. Treat `candidate_generation.repository`, `scope`, and `validation` as authoritative.
6. Stop if the target repository state differs from the recorded state, the manifest hash differs from `attempt.manifest_sha256`, or an editable target is already dirty.

## Analyze

1. Read only the current run's evidence, spec change, manifest, context pack, and candidate instructions.
2. Follow the context pack reading order. Read full repository files only when they are editable or listed as review-only context.
3. Do not inspect an old run's candidate artifacts or the target issue's eventual fixing commit/PR.
4. Form a concise root-cause judgment from current evidence and source behavior. Record evidence references, not hidden chain-of-thought.
5. Prefer the smallest semantic change. Do not add a path that is absent from the manifest allowlist.

## Generate

Write only inside the current run's `candidate/` directory:

- `candidate.patch`: standard text unified diff with `diff --git` headers.
- `patch-proposal-input.json`: root cause, per-file intent, semantic before/after, invariants, exact expected tests, semantic-to-test coverage, evidence references, and source-policy declarations.

Do not edit, stage, commit, stash, switch, reset, or clean the target Doris repository. Do not compile, deploy, restart services, push, or create a PR.

For a safe candidate, use this draft shape:

```json
{
  "decision": "propose_patch",
  "root_cause": "concise evidence-backed diagnosis",
  "modifications": [{"path": "repo/path", "intent": "semantic intent", "semantic_refs": ["behavior-1"]}],
  "semantic_change": {
    "before": "observable behavior before",
    "after": "observable behavior after",
    "invariants": ["behavior that must remain unchanged"]
  },
  "semantic_items": [
    {"id": "behavior-1", "kind": "behavior", "description": "observable behavior introduced or preserved"}
  ],
  "expected_tests": ["exact manifest required test"],
  "test_coverage": [
    {
      "semantic_ref": "behavior-1",
      "tests": ["exact manifest required test"],
      "rationale": "how the assertions distinguish the fixed behavior from the old behavior"
    }
  ],
  "evidence_refs": ["current-run artifact or repository path"],
  "source_policy": {
    "historical_fix_used": false,
    "prior_run_candidate_used": false
  },
  "blockers": []
}
```

If no safe patch can be produced, omit `candidate.patch` and write:

```json
{
  "decision": "blocked",
  "root_cause": "known diagnosis or remaining uncertainty",
  "modifications": [],
  "semantic_change": {"before": "", "after": "", "invariants": []},
  "expected_tests": [],
  "evidence_refs": ["evidence supporting the blocker"],
  "source_policy": {
    "historical_fix_used": false,
    "prior_run_candidate_used": false
  },
  "blockers": ["specific reason a safe patch cannot be generated"]
}
```

## Finalize

Run the unified finalizer:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" candidate-cycle \
  CANDIDATE_CYCLE_ACTION=finalize \
  RUN_ID=<id> \
  CIRRODATA_REPO=<repo>
```

The deterministic finalizer binds the proposal to the current attempt and checks repository binding, immutable manifest scope, proposal correspondence, exact tests, source policy, and `git apply --check`. It then runs the Candidate Quality Gate and returns exactly one next action: `review_executor`, `repair_once`, or `terminal_blocked`. Only `review_executor` may proceed to human-reviewed executor preflight.

## Repair a rejected candidate

If the next action is `repair_once`, run:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" candidate-cycle \
  CANDIDATE_CYCLE_ACTION=repair \
  RUN_ID=<id> \
  CIRRODATA_REPO=<repo>
```

The operator archives attempt #1 and opens attempt #2 with the same manifest and input hashes. Read the new `attempt-02-prepared.json`, then revise only `candidate.patch` and `patch-proposal-input.json` to address its recorded repairable blockers. Finalize once more through the unified command. Never edit attempt identity, relax the manifest, change required tests, or edit source to make validation pass. Attempt #2 cannot open another repair; another rejection becomes `exhausted` or terminal. If the required edit falls outside the manifest, stop and regenerate upstream routing/context/manifest artifacts with human review.
