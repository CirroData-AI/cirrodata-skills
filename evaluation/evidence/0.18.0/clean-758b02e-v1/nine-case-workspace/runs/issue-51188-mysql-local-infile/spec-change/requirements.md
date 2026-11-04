# Requirements: LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

## Requirements

- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
