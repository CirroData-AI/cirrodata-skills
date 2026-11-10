# Requirements: int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

## Requirements

- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
