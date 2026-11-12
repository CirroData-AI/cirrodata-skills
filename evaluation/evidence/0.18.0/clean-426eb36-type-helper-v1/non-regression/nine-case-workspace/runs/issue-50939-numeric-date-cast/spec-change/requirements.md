# Requirements: On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

## Requirements

- The planner and execution result SHALL match the documented expected result for the minimal reproduction case.
- Optimizer rewrites SHALL preserve SQL semantics across Nereids and legacy/planner-off comparison paths.
- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
