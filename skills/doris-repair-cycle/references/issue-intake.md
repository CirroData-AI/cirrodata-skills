# Issue intake and task recovery

Use this optional entry when the operator has supplied a Doris checkout, base ref, and issue facts. Do not
search unrelated issues, workspaces, or historical fixes to fill blanks.

```bash
cirrodata-skills project configure --workspace "$CIRRODATA_WORKSPACE" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
cirrodata-skills issue draft --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --problem-type wrong_result --validation-purpose real_issue \
  --description "reviewed problem" --reproduction-file /path/to/repro.sql \
  --actual "observed result" --expected "expected result" --doris-version "3.1"
cirrodata-skills issue check --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills issue bind --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills tasks list --workspace "$CIRRODATA_WORKSPACE"
cirrodata-skills tasks resume --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills tasks diagnose --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

When `CIRRODATA_WORKSPACE`, `RUN_ID`, `CIRRODATA_REPO`, and `BASE_REF` are explicitly set, their matching
flags may be omitted. An unset value remains required; never discover or guess it from the filesystem.

`issue draft` creates `issue.md` and draft metadata only inside the current caller-owned input directory.
New drafts use issue-draft v2. Classify the problem and validation purpose explicitly when the defaults
(`other`, `real_issue`) are too broad. Use repeated `--evidence-kind` values only for evidence the operator
has reviewed. Historical replay and branch qualification require `baseline_commit`; provisional held-out
input requires `frozen_input`. These labels constrain claims and never grant execution authority.
For complete input, add `--bind` to `issue draft` or `issue update` to combine draft/check/bind into one step.
Use `issue update` for missing fields and repeat `--attachment /explicit/path` for each extra file.
Evidence kinds normally accumulate; use `issue update --replace-evidence-kinds` to correct or clear them.
`issue check` reports missing facts and type-aware evidence, plus the allowed claim boundary. Binding an incomplete
draft requires `--allow-incomplete`; this is an acknowledgement, not a new investigation-only permission.
Existing downstream gates decide what can proceed. Never edit a bound draft; use a new RUN_ID.

`project configure --replace` changes defaults for future runs only. `tasks resume` selects exactly one run,
rechecks its original repository and evidence binding, then shows the existing status next action. Before
Executor it requires a clean baseline; after an applied Executor patch it permits a dirty worktree only for
read-only recovery and still requires the original HEAD. After a recorded commit it accepts a descendant
HEAD. Baseline or evidence drift remains blocking. Do not clean or reset automatically. No intake command
executes the next stage or changes Doris source. Direct `bootstrap` remains available.

`tasks list` is workspace-scoped and newest-first. Use its issue reference, summary, stage, and next action
to select a run; do not infer a run from another directory. Project settings and drafts are standalone v1
contracts validated before binding. A failed multi-attachment update must not be treated as a usable draft.
`tasks diagnose` emits a redacted JSON summary for team feedback. It includes classification, gap and blocker
counts, progress, draft revision count, and draft-to-bind time; it excludes issue text/reference, repository
paths, and attachment names. Review the JSON before sharing it outside the team.
