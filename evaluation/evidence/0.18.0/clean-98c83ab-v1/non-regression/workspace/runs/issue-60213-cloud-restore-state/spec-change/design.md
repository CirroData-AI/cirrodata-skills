# Design Notes: Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- Trace restore properties from statement parsing through job construction and metadata replay.
- Treat replica allocation reconstruction and persisted restore-job state as separate correctness paths.
