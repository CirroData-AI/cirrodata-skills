# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

Classification reasons:
- explicit task_type=bugfix
- default classification

Inferred modules: `Catalog`, `Cloud`, `BackupRestore`

## Evidence

### Available

- `task_description` status=`available` source=`query/issue`
  - Task description or issue text is available.
- `evidence_file` status=`available` source=`evidence-file`
  - Structured evidence file is available.
- `reproduction_status` status=`available` source=`evidence-file`
  - reproduction.status=imported_from_issue

### Missing / weak evidence

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.

## Candidate root causes

- **backup_restore_state_and_replica_semantics** layer=`FE Backup/Restore` confidence=`medium`
  - Reason: Backup and restore changes require state persistence, metadata replay, and replica-allocation reconstruction checks.
  - Required next evidence: targeted backup or restore regression; serialization and replay coverage

## Context to read

### Primary
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java` priority=`high` source=`root-cause`
  - Declarative production candidate from backup_restore_state_and_replica_semantics.

### Supporting
- `fe/fe-core/src/main/java/org/apache/doris/backup/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.
- `fe/fe-core/src/test/java/org/apache/doris/backup/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.
- `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.
- `regression-test/suites/backup_restore/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.
- `regression-test/suites/restore_p0/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from backup_restore_state_and_replica_semantics.

### Tests
- `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from backup_restore_state_and_replica_semantics.

## Recommended actions

1. Trace restore properties from statement parsing through job construction and metadata replay.
2. Verify replica allocation reconstruction separately from restore-job property persistence.
3. Prefer targeted RestoreJob/CloudRestoreJob unit coverage plus the narrowest backup/restore regression.

## Validation plan

### Fast
- None

### Medium
- None

### Heavy
- None

## Patch permission

- Status: **patch_allowed**
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Warnings

- No selected-tests JSON was available; run select_tests.py before patch planning.
- No test-execution-report JSON was available; run selected tests before patching when possible.
