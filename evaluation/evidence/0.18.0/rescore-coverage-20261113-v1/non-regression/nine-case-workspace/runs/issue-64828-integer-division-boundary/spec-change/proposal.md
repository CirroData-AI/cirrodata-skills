# Change Proposal: int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

Change ID: `2026-11-12-int-divide-of-the-minimum-bigint-table-value-by-minus-one-causes-the-be-to-exit-`
Generated at: `2026-11-12T07:26:19Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

## Change Type

`bugfix_crash`

## Patch Permission

- Status: `investigation_only`
- Reason: Crash/memory bug lacks sanitizer/core stack evidence.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`
- Human review required: `True`

## Non-goals

- Do not expand the patch outside the allowed files produced by the patch plan.
- Do not rewrite unrelated planner/runtime behavior while fixing a narrow issue.
- Do not treat `not_reproduced` local evidence as proof that a wrong-result issue is safe to patch.
