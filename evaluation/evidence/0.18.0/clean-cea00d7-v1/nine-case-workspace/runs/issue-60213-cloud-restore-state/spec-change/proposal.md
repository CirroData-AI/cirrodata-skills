# Change Proposal: Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

Change ID: `2026-11-05-cloud-restore-must-preserve-source-replica-allocation-and-persist-reserve-replic`
Generated at: `2026-11-05T01:29:57Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

## Change Type

`bugfix_backup_restore`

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
