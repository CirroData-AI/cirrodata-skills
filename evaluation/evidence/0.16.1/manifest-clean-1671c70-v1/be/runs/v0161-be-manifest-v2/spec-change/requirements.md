# Requirements: Vectorized modulo on a BIGINT column containing the minimal signed integer raises INVALID_ARGUMENT for divisor minus one. Preserve division-by-zero, NULL, ordinary modulo and other signed widths. CREATE TABLE mod_boundary_input (k BIGINT NOT NULL, d BIGINT NOT NULL) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1'); INSERT INTO mod_boundary_input VALUES (-9223372036854775808, -1), (5, 2); SELECT k,d,mod(k,d) FROM mod_boundary_input ORDER BY k; [INVALID_ARGUMENT]Division of minimal signed number by minus one is an undefined behavior, -9223372036854775808 % -1. The remainder values are 0 and 1 with no arithmetic error.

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
