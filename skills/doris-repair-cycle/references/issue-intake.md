# Issue intake and task recovery

Use this optional entry when the operator has supplied a Doris checkout, base ref, and issue facts. Do not
search unrelated issues, workspaces, or historical fixes to fill blanks.

```bash
cirrodata-skills project configure --workspace "$CIRRODATA_WORKSPACE" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
cirrodata-skills issue draft --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --description "reviewed problem" --reproduction-file /path/to/repro.sql \
  --actual "observed result" --expected "expected result" --doris-version "3.1"
cirrodata-skills issue check --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills issue bind --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills tasks list --workspace "$CIRRODATA_WORKSPACE"
cirrodata-skills tasks resume --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

`issue draft` creates `issue.md` and draft metadata only inside the current caller-owned input directory.
For complete input, add `--bind` to `issue draft` or `issue update` to combine draft/check/bind into one step.
Use `issue update` for missing fields and repeat `--attachment /explicit/path` for each extra file.
`issue check` reports missing description, reproduction, actual, expected, and version. Binding an incomplete
draft requires `--allow-incomplete`; this is an acknowledgement, not a new investigation-only permission.
Existing downstream gates decide what can proceed. Never edit a bound draft; use a new RUN_ID.

`project configure --replace` changes defaults for future runs only. `tasks resume` selects exactly one run,
rechecks its original repository and evidence binding, then shows the existing status next action. Before
Executor it requires a clean baseline; after an applied Executor patch it permits a dirty worktree only for
read-only recovery and still requires the original HEAD. After a recorded commit it accepts a descendant
HEAD. Baseline or evidence drift remains blocking. Do not clean or reset automatically. No intake command
executes the next stage or changes Doris source. Direct `bootstrap` remains available.
