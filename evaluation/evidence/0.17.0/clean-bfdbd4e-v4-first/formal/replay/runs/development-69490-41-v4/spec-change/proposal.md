# Change Proposal: Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics. Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; INSERT INTO a VALUES (1, 100), (2, 300); INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);  -- (1) EXISTS with OFFSET: requires at least 2 matching rows SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);  -- (2) EXISTS with LIMIT 0: always false SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);  -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared SELECT a.k FROM a WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1); All three queries return keys 1 and 2. EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.

Change ID: `2026-10-27-nereids-correlated-exists-and-in-subqueries-with-limit-0-offset-or-order-by-limi`
Generated at: `2026-10-27T06:33:45Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics. Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; INSERT INTO a VALUES (1, 100), (2, 300); INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);  -- (1) EXISTS with OFFSET: requires at least 2 matching rows SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);  -- (2) EXISTS with LIMIT 0: always false SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);  -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared SELECT a.k FROM a WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1); All three queries return keys 1 and 2. EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.

## Change Type

`bugfix_wrong_result`

## Patch Permission

- Status: `patch_allowed`
- Reason: Wrong-result evidence was imported from an external issue/CI source; human review remains required. Wrong-result core evidence gate is satisfied; a constrained patch can be attempted with human review.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`
- Human review required: `True`

## Non-goals

- Do not expand the patch outside the allowed files produced by the patch plan.
- Do not rewrite unrelated planner/runtime behavior while fixing a narrow issue.
- Do not treat `not_reproduced` local evidence as proof that a wrong-result issue is safe to patch.
