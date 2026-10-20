# Requirements: A Nereids CREATE VIEW with a CTE and SELECT star persists an inner column with an outer qualifier.
CREATE VIEW using a grouped CTE and SELECT star, then query the expanded column
Unknown column in AGGREGATE clause
the persisted view uses correctly scoped expanded expressions

## Requirements

- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
