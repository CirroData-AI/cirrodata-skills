# Change Proposal: On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

Change ID: `2026-10-20-on-branch-3-1-casting-the-fractional-numeric-value-1-01-to-date-incorrectly-retu`
Generated at: `2026-10-20T08:46:28Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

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
