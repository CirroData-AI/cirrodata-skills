# Design Notes: LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.
- For BE/runtime changes, require explicit evidence before reading or modifying BE code.
