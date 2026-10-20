# Change Proposal: ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

Change ID: `2026-10-20-alter-table-modify-column-changes-the-length-of-a-distributed-by-hash-column-wit`
Generated at: `2026-10-20T08:45:05Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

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
