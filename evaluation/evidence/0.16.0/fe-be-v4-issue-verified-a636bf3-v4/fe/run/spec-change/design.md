# Design Notes: Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.
- For BE/runtime changes, require explicit evidence before reading or modifying BE code.
