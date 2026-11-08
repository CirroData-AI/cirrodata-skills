# Requirements: Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

## Requirements

- Restore with `reserve_replica = true` SHALL preserve the source replica allocation.
- Restore-job properties SHALL survive FE serialization, restart, and metadata replay.
- Validation SHALL cover replica reconstruction and persisted restore-job state as separate behaviors.
- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
