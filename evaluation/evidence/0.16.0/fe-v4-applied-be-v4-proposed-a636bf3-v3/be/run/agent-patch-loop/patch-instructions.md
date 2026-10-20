# CirroData Agent Patch Loop Instructions

Status: **ready_for_human_or_agent_patch**

## Decision

- patch permission, evidence, and file scope gates passed

Next action: **Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full.**

## Candidate attempt

- Attempt ID: `95e389a4a6aee20b481350875f70e31d0f3b1179d3452348a0c7edd907618e6a`
- Attempt number: `1`
- Attempt status: `prepared`
- Immutable manifest SHA-256: `ea51113afc1df725495dc3e071aa39a5562317ae0f43b0e750e61c06fdbcdd8f`
- Repair budget: `0/1`

## Safety policy

- This plan does not modify source code by itself.
- Source edits require human review or an external coding agent controlled by this manifest.
- Do not edit files outside `allowed_files`.
- Do not edit any file listed in `forbidden_files`.
- Do not broaden scope without regenerating patch plan, context pack, and patch-edit manifest.
- After any patch, run the post-patch validation command before case-card promotion.

## Change intent

- Summary: Vectorized modulo on a BIGINT column containing the minimal signed integer raises INVALID_ARGUMENT for divisor minus one. Preserve division-by-zero, NULL, ordinary modulo and other signed widths. CREATE TABLE mod_boundary_input (k BIGINT NOT NULL, d BIGINT NOT NULL) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1'); INSERT INTO mod_boundary_input VALUES (-9223372036854775808, -1), (5, 2); SELECT k,d,mod(k,d) FROM mod_boundary_input ORDER BY k; [INVALID_ARGUMENT]Division of minimal signed number by minus one is an undefined behavior, -9223372036854775808 % -1. The remainder values are 0 and 1 with no arithmetic error.
- Requirements:
  - - The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
  - - The change SHALL include regression validation or a documented reason why local validation is not possible.
  - - The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
  - - Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Allowed files

- `be/src/exprs/function/modulo.cpp`
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`

## Forbidden files

- None recorded

## Required validation

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`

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
