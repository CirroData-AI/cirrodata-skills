# Repair state machine

## Location and input contract

Accept `CIRRODATA_SKILLS_ROOT` only from a verified environment value, `cirrodata-skills root`, or an upward
walk from the resolved Skill file; require the bundle markers. Failure is `environment_blocked`, not license
to search unrelated directories. Placeholders such as `$RUN_ID`, `$CIRRODATA_WORKSPACE`, `$CIRRODATA_REPO`,
and `$BASE_REF` always come from the operator or bound repair input.

Bootstrap requires a clean worktree with `HEAD == BASE_REF`, non-empty issue summary, explicit evidence
inside the current input root, and a new run. Never clean, stash, reset, or choose another repository.

## Stages

```text
evidence -> patch plan/context -> spec/Manifest -> Candidate prepare/generate/finalize
-> human Executor approval/apply -> runtime preflight -> exact tests/reproduction
-> verification -> human commit approval -> committed_local closure
```

Use investigation flow when expected/actual reproduction evidence is incomplete; use patch-ready flow only
for reviewed evidence that establishes the failure. Compatibility Skills are explicit isolated-stage tools.

An ambiguous Manifest must have no allowed files. Select exactly one reviewed stable group and regenerate;
never merge groups. Require zero unmapped tests and one localization mapping per required test.

## Decisions and authority

- `issue_verified`: bound before/after behavior and exact contract passed; commit planning may continue.
- `contractually_verified`: tests passed without full issue binding; no commit token.
- `environment_blocked`: preserve evidence and wait for environment correction.
- `blocked`: stop on scope, lineage, repository, tests, policy, or behavior failure.

Human review is required for Executor and commit tokens. Candidate `repair_once` is limited to classified
pre-execution Candidate-artifact defects and cannot alter scope/tests. Compilation or test failure after apply,
localization errors, environment problems, and policy drift do not authorize source rewriting.

Failure analysis records a bounded next action; it never authorizes automatic post-test repair. External
delivery is recorded only after separately authorized action actually succeeds.

## Read-only investigation when localization is blocked

For missing or ambiguous localization evidence, read the blocker before proposing
`cirrodata-skills replay investigate-v2 --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" --index-dir "$INDEX_DIR"`.
Use only the explicitly selected run and its accurate, clean baseline; `INDEX_DIR` must be the operator-selected
shared repository index with a verified v2 binding. Do not search other runs for an index or build missing inputs
from evaluator labels. A legacy index needs rebuilding through the control plane, not a silent fallback.

This is an explicit read-only diagnostic, not the status command's next repair stage. Keep the blocked state;
do not retry it automatically on unchanged inputs. Preserve its output separately from frozen earlier reports.
Review missing anchors, deferred reads and source responsibility before proposing a new bounded investigation.
Input, lineage, dirty-checkout and permission failures must be resolved first, not bypassed with investigation.
Clues and sampling groups grant no editable files, required tests, Candidate or Executor approval.
