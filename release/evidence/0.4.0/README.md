# CirroData 0.4.0 team-trial evidence

This directory freezes the local Hermes trial performed with the 0.4.0rc3 wheel. The stable 0.4.0
change set only updates versioning, release documentation, and this evidence archive; it does not
change repair semantics after the approved trial.

## Scenarios

1. `scenario-01`: isolated wheel installation and discovery of all five Codex/Hermes Skills.
2. `scenario-02`: Candidate preparation from reviewed issue evidence with an unchanged clean Doris worktree.
3. `scenario-03`: intentional missing runtime dependencies produce `environment_blocked` and no commit token.
4. `scenario-04`: issue 51062 v6 is `issue_verified`, its runtime is ready, and `test_mod` passes with bound before/after evidence.

The raw reports retain their original absolute paths as provenance strings. Those paths are informational;
the team-trial contract references the archived files in this directory and is independently portable.

## Approvals

- Pilot operator: `kingstar158`, approved at `2026-08-24T01:49:17Z`.
- Release owner: `jijiawei`, approved at `2026-08-24T01:51:31Z`.

Neither approval authorizes automatic tag creation, push, Release publication, or upstream submission.

See `SHA256SUMS` for the copied artifact hashes.
