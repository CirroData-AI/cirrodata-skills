# Change Proposal: On branch-3.1, vectorized modulo raises INVALID_ARGUMENT for the minimum signed INT value divided by minus one. Modulo should return zero instead of inheriting signed division overflow behavior.
SELECT MOD(CAST(-2147483648 AS INT), CAST(-1 AS TINYINT));
Division of minimal signed number by minus one is an undefined behavior.
0

Change ID: `2026-11-10-on-branch-3-1-vectorized-modulo-raises-invalid-argument-for-the-minimum-signed-i`
Generated at: `2026-11-10T13:10:06Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

On branch-3.1, vectorized modulo raises INVALID_ARGUMENT for the minimum signed INT value divided by minus one. Modulo should return zero instead of inheriting signed division overflow behavior.
SELECT MOD(CAST(-2147483648 AS INT), CAST(-1 AS TINYINT));
Division of minimal signed number by minus one is an undefined behavior.
0

## Change Type

`bugfix_wrong_result`

## Patch Permission

- Status: `patch_allowed`
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`
- Human review required: `True`

## Non-goals

- Do not expand the patch outside the allowed files produced by the patch plan.
- Do not rewrite unrelated planner/runtime behavior while fixing a narrow issue.
- Do not treat `not_reproduced` local evidence as proof that a wrong-result issue is safe to patch.
