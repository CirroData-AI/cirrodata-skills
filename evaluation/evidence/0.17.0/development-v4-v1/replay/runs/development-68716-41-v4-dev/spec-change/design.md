# Design Notes: substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.

## Candidate Files / Reading Scope

- `No candidate files found in artifacts.`

## Implementation Rules

- Start from the selected context pack reading order.
- Prefer tightening preconditions or localized behavior fixes over broad rewrites.
- For FE optimizer/planner changes, verify both rule applicability and semantic preservation.
- For BE/runtime changes, require explicit evidence before reading or modifying BE code.
