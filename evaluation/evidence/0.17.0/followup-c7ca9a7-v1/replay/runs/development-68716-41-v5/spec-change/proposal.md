# Change Proposal: substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.

Change ID: `2026-10-27-substring-index-with-negative-count-and-a-self-overlapping-delimiter-returns-dif`
Generated at: `2026-10-27T12:44:58Z`
Script version: `2026-07-22-v1.2-task-bound-requirements`

## Summary

substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.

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
