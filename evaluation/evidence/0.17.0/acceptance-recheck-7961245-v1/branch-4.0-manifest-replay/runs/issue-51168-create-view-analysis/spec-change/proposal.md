# Change Proposal: A Nereids CREATE VIEW with a CTE and SELECT star persists an inner column with an outer qualifier.
CREATE VIEW using a grouped CTE and SELECT star, then query the expanded column
Unknown column in AGGREGATE clause
the persisted view uses correctly scoped expanded expressions

Change ID: `2026-10-30-a-nereids-create-view-with-a-cte-and-select-star-persists-an-inner-column-with-a`
Generated at: `2026-10-30T06:16:56Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

A Nereids CREATE VIEW with a CTE and SELECT star persists an inner column with an outer qualifier.
CREATE VIEW using a grouped CTE and SELECT star, then query the expanded column
Unknown column in AGGREGATE clause
the persisted view uses correctly scoped expanded expressions

## Change Type

`bugfix`

## Patch Permission

- Status: `patch_allowed`
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`
- Human review required: `True`

## Non-goals

- Do not expand the patch outside the allowed files produced by the patch plan.
- Do not rewrite unrelated planner/runtime behavior while fixing a narrow issue.
- Do not treat `not_reproduced` local evidence as proof that a wrong-result issue is safe to patch.
