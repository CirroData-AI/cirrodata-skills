# Requirements: Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics. Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; INSERT INTO a VALUES (1, 100), (2, 300); INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);  -- (1) EXISTS with OFFSET: requires at least 2 matching rows SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);  -- (2) EXISTS with LIMIT 0: always false SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);  -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared SELECT a.k FROM a WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1); All three queries return keys 1 and 2. EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.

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
