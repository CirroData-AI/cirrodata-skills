# Requirements: split_by_string with an empty input returns an empty array instead of one empty string.
SELECT split_by_string('', ',');
[]
['']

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
