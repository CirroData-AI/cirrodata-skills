# Candidate Cycle State

- Status: `quality_blocked_terminal`
- Attempt: `1`
- Attempt ID: `0d25b6ff31dbe79510259ef3093252be70349c5242c2a58d04a65bafea034d9f`
- Attempt status: `quality_blocked_terminal`
- Repair budget: `0/1`
- Next action: `terminal_blocked`

## Quality blockers

- `contract_or_policy_violation` / `terminal` candidate_declared_blocker: Operator preparation used APPLY_PATCH_PLAN_ARGS instead of the supported APPLY_PATCH_ARGS. The human approval receipt exists but is absent from the prepared Manifest inputs. This policy/Manifest preparation error is terminal for this immutable attempt; no Candidate patch was generated. Continue only in separately reviewed v016-be-modulo-test-review-v4.
