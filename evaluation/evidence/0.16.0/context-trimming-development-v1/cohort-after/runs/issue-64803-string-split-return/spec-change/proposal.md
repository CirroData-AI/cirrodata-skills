# Change Proposal: split_by_string with an empty input returns an empty array instead of one empty string.
SELECT split_by_string('', ',');
[]
['']

Change ID: `2026-10-20-split-by-string-with-an-empty-input-returns-an-empty-array-instead-of-one-empty-`
Generated at: `2026-10-20T08:44:24Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

split_by_string with an empty input returns an empty array instead of one empty string.
SELECT split_by_string('', ',');
[]
['']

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
