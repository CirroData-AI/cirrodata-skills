# Change Proposal: LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

Change ID: `2026-11-10-load-data-local-infile-to-a-missing-partition-can-disconnect-the-current-mysql-c`
Generated at: `2026-11-10T13:07:21Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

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
