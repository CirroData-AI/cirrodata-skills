# CirroData 0.5.0 unified-entry evidence

This archive freezes the release validation for the shared `cirrodata-skills doctor` and
`cirrodata-skills status` operator entry. It does not change the Candidate, Manifest, Executor,
Verification, commit, push, or upstream approval contracts.

The four required scenarios mean:

1. install the 0.5.0 wheel in isolation, discover all five Skills for Codex and Hermes, and exercise
   both read-only commands;
2. confirm that the unified view does not mutate a Doris worktree or bypass an existing token gate;
3. confirm that installation, input, and runtime blockers remain distinct and cannot authorize commit;
4. bind the new issue 50939 `branch-3.1` blind run to its exact Candidate, runtime, regression, and
   before/after verification evidence while leaving the Doris patch local and uncommitted.

Files below `issue-50939/` are immutable copies of the current-run artifacts used for release review.
They are release evidence only and must never be used as Candidate input for a later run.

Technical scenario completion does not authorize release. The independent `pilot_operator` and
`release_owner` approvals in `release/team-trial-plan.yaml` remain mandatory.
