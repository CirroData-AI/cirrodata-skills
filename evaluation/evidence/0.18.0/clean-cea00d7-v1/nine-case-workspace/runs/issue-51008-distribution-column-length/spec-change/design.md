# Design Notes: ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.
- For BE/runtime changes, require explicit evidence before reading or modifying BE code.
