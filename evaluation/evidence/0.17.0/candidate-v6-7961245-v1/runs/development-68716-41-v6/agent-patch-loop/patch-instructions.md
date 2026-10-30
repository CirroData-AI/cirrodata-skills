# CirroData Agent Patch Loop Instructions

Status: **ready_for_human_or_agent_patch**

## Decision

- patch permission, evidence, and file scope gates passed

Next action: **Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full.**

## Candidate attempt

- Attempt ID: `a86102abfa456afef5a6edb14aecedbf2af3a8f332aea283e2a2a0147e09f841`
- Attempt number: `1`
- Attempt status: `prepared`
- Immutable manifest SHA-256: `fc9c1e5be931fed1b62e93331f0eae6bdafb45c69a0db345aaecf0180bfd7dc9`
- Repair budget: `0/1`

## Safety policy

- This plan does not modify source code by itself.
- Source edits require human review or an external coding agent controlled by this manifest.
- Do not edit files outside `allowed_files`.
- Do not edit any file listed in `forbidden_files`.
- Do not broaden scope without regenerating patch plan, context pack, and patch-edit manifest.
- After any patch, run the post-patch validation command before case-card promotion.

## Change intent

- Summary: substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.
- Requirements:
  - - The planner and execution result SHALL match the documented expected result for the minimal reproduction case.
  - - Optimizer rewrites SHALL preserve SQL semantics across Nereids and legacy/planner-off comparison paths.
  - - The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
  - - The change SHALL include regression validation or a documented reason why local validation is not possible.
  - - The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
  - - Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Allowed files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`
- `regression-test/data/function_p0/test_substring_index_columns.out`

## Forbidden files

- None recorded

## Required validation

Approved SQL/golden authoring plan (not runtime proof):
```json
[
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_fold_rightmost",
    "sql": "select /*+ SET_VAR(debug_skip_fold_constant=false, enable_sql_cache=false) */ substring_index('aaa', 'aa', -1)",
    "sql_sha256": "513d972632fe508b43522e4ca9dfd4f05ad7029beecad2319ef5ce3ed39acd82",
    "expected_rows": [
      [
        ""
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_execute_rightmost",
    "sql": "select /*+ SET_VAR(debug_skip_fold_constant=true, enable_sql_cache=false) */ substring_index('aaa', 'aa', -1)",
    "sql_sha256": "4d4839aed691393b53fbae2d4caac3996bca280d3096080c3bcce8a5aef6dca9",
    "expected_rows": [
      [
        ""
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_column_rightmost",
    "sql": "select /*+ SET_VAR(enable_sql_cache=false) */ substring_index(source_str, delimiter, count_val) from test_dynamic_params where id = 11",
    "sql_sha256": "f2e00f479c445c6ca8d8a02cd3b0c19572f6ed85fcca315128d8c1d3e83c8669",
    "expected_rows": [
      [
        ""
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_positive_overlap",
    "sql": "select substring_index('aaa', 'aa', 1)",
    "sql_sha256": "4c879d3c49cfb9f076c50ed806e6f8a429d7ce6efbcdf34e9398501326876f90",
    "expected_rows": [
      [
        ""
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_ordinary_reverse",
    "sql": "select substring_index('a,b,c', ',', -2)",
    "sql_sha256": "17f2c73ad46c6d506e7239175c4b00b4d71f4942660e850d92bd00f0902760a0",
    "expected_rows": [
      [
        "b,c"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_beyond_occurrences",
    "sql": "select substring_index('aaa', 'aa', -5)",
    "sql_sha256": "f9b8a6eb89f86545ef01fb9077e9ce48d925ae9d69fc9efb231b550bcf2c8e4c",
    "expected_rows": [
      [
        "aaa"
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_nullable_control",
    "sql": "select substring_index(cast(null as string), 'aa', -1)",
    "sql_sha256": "33ec1ce88ccd034d23a8a167c336caf14b9c8f598f10ce452aefb7f669c2c18d",
    "expected_rows": [
      [
        null
      ]
    ],
    "status": "authoring_required_not_executed"
  },
  {
    "test_path": "regression-test/suites/function_p0/test_substring_index_columns.groovy",
    "path": "regression-test/data/function_p0/test_substring_index_columns.out",
    "blob_id": "ef023cd37a2956b68e00d3d0bbbea0c450414452",
    "tag": "review_overlap_suffix",
    "sql": "select substring_index('baaab', 'aa', -1)",
    "sql_sha256": "a9c9b9f759cb31e3d84ea6ea9b0bea3de1812dafa43dda45f9e3d9484e241fd6",
    "expected_rows": [
      [
        "b"
      ]
    ],
    "status": "authoring_required_not_executed"
  }
]
```

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`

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
