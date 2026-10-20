# Requirements: Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.

## Requirements

- The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
- The change SHALL include regression validation or a documented reason why local validation is not possible.
- The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
- Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Evidence Gate

- `reproduced` or `imported_from_issue` evidence can allow a patch plan with human review.
- `not_reproduced`, `environment_missing`, or `unknown` keeps the change in investigation mode for wrong-result issues.
