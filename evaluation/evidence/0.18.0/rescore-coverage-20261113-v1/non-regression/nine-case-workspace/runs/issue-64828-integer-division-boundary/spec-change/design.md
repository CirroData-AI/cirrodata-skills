# Design Notes: int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.
- For BE/runtime changes, require explicit evidence before reading or modifying BE code.
