# CirroData Agent Patch Loop Instructions

Status: **ready_for_human_or_agent_patch**

## Decision

- patch permission, evidence, and file scope gates passed

Next action: **Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full.**

## Candidate attempt

- Attempt ID: `b03ff7d17105577b97f446ca51da7a17a716074320b95225e5f5411506e806e6`
- Attempt number: `1`
- Attempt status: `prepared`
- Immutable manifest SHA-256: `1290a6c7fe6fc3ee6dc6b74b3ef6d63687e34ef0fec3bf5e3a46e9f58cf7f5c1`
- Repair budget: `0/1`

## Safety policy

- This plan does not modify source code by itself.
- Source edits require human review or an external coding agent controlled by this manifest.
- Do not edit files outside `allowed_files`.
- Do not edit any file listed in `forbidden_files`.
- Do not broaden scope without regenerating patch plan, context pack, and patch-edit manifest.
- After any patch, run the post-patch validation command before case-card promotion.

## Change intent

- Summary: Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics. Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; INSERT INTO a VALUES (1, 100), (2, 300); INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);  -- (1) EXISTS with OFFSET: requires at least 2 matching rows SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);  -- (2) EXISTS with LIMIT 0: always false SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);  -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared SELECT a.k FROM a WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1); All three queries return keys 1 and 2. EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.
- Requirements:
  - - The planner and execution result SHALL match the documented expected result for the minimal reproduction case.
  - - Optimizer rewrites SHALL preserve SQL semantics across Nereids and legacy/planner-off comparison paths.
  - - The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
  - - The change SHALL include regression validation or a documented reason why local validation is not possible.
  - - The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
  - - Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Allowed files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`
- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`
- `regression-test/data/nereids_p0/subquery/subquery_unnesting.out`

## Forbidden files

- None recorded

## Required validation

Approved SQL/golden authoring plan (not runtime proof):
```json
[
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_offset_exists",
    "sql": "select a.k from review_limit_a a where exists (select 1 from review_limit_b b where b.k = a.k limit 1 offset 1) order by a.k",
    "sql_sha256": "dc695054393a76d484e285e91078335d3345b82aed534f608467cd2f5e7da3ee",
    "expected_rows": [
      [
        "1"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_zero_exists",
    "sql": "select a.k from review_limit_a a where exists (select 1 from review_limit_b b where b.k = a.k limit 0) order by a.k",
    "sql_sha256": "b62086ef0bd326eee7084039ea030f700d7b177d30b804114008289314f293f9",
    "expected_rows": [],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_top_one_in",
    "sql": "select a.k from review_limit_a a where a.x in (select b.v from review_limit_b b where b.k = a.k order by b.v desc limit 1) order by a.k",
    "sql_sha256": "5c43e49be7f3b0b500dd0fc7a4209b0290066502bc01286d9d2326d2213969ec",
    "expected_rows": [
      [
        "2"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_positive_exists",
    "sql": "select a.k from review_limit_a a where exists (select 1 from review_limit_b b where b.k = a.k limit 1) order by a.k",
    "sql_sha256": "55725f21be75cd43d45ebc479f99786061f3943c8adc1d9e75bfdcf25786def7",
    "expected_rows": [
      [
        "1"
      ],
      [
        "2"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_uncorrelated_zero",
    "sql": "select a.k from review_limit_a a where exists (select 1 from review_limit_b b limit 0) order by a.k",
    "sql_sha256": "2bdf7acf4026bfc857ef9c02c273c63efcabee26395afaef10f002a36e99f914",
    "expected_rows": [],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_uncorrelated_positive",
    "sql": "select a.k from review_limit_a a where exists (select 1 from review_limit_b b limit 1) order by a.k",
    "sql_sha256": "0753935c5f138191b164283f31b425be1a03b3e388ff2250067b445c2d905eb3",
    "expected_rows": [
      [
        "1"
      ],
      [
        "2"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_having_filter",
    "sql": "select a.k from review_limit_a a where exists (select count(*) from review_limit_b b where b.k = a.k having count(*) > 1 limit 1) order by a.k",
    "sql_sha256": "c3bde71ba384e1a883979a7eb55d25d89f4ceee16842ea8d890f694470a74da4",
    "expected_rows": [
      [
        "1"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy",
    "path": "regression-test/data/nereids_p0/subquery/subquery_unnesting.out",
    "blob_id": "535e10059ad7ae289f2c441efa982b826b263157",
    "tag": "review_in_without_limit",
    "sql": "select a.k from review_limit_a a where a.x in (select b.v from review_limit_b b where b.k = a.k order by b.v desc) order by a.k",
    "sql_sha256": "1fb47fcbfb83231843023d2ec573a7a609ffef615eed3487a45cf0692e2adc17",
    "expected_rows": [
      [
        "1"
      ],
      [
        "2"
      ]
    ],
    "status": "authoring_required_not_executed"
  }
]
```

- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`

Commands:

```bash
make cirrodata-post-patch-check
make cirrodata-case-card-full
```

## Current failure analysis

- Overall status: `not_available`
- Dominant category: `None`
- Recommended next action: No failure analysis was found. Run make failure-log-analyzer after validation failures.

## Patch execution checklist

- [ ] Confirm `status` is `ready_for_human_or_agent_patch` before editing source.
- [ ] If status is `validation_incomplete_no_changed_files`, run post-patch validation only after a real patch diff exists, or regenerate a pre-patch plan for patch planning.
- [ ] If status is `validation_incomplete_no_regression_candidates`, do not mark the patch fully validated yet.
- [ ] Open only the allowed files and context-pack files needed for understanding.
- [ ] Make the smallest semantic change that satisfies the spec and evidence.
- [ ] Add or update regression tests only when they are inside allowed scope or explicitly required.
- [ ] Run post-patch validation.
- [ ] If validation fails or is incomplete, run failure-log-analyzer and regenerate this patch-loop plan.
- [ ] Generate full case card after validation or after a blocked/incomplete decision.
