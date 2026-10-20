# CirroData Agent Patch Loop Instructions

Status: **ready_for_human_or_agent_patch**

## Decision

- patch permission, evidence, and file scope gates passed

Next action: **Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full.**

## Candidate attempt

- Attempt ID: `98b0d70fbce5577e14768e4d6385d6a410d2db4faa5c61d75b8bcd7dc5759e6f`
- Attempt number: `1`
- Attempt status: `prepared`
- Immutable manifest SHA-256: `d03ea5ee3a67ad81b05ad15fa0fee491ffeb56ebe108b2ea2b1ea5ce821b28d1`
- Repair budget: `0/1`

## Safety policy

- This plan does not modify source code by itself.
- Source edits require human review or an external coding agent controlled by this manifest.
- Do not edit files outside `allowed_files`.
- Do not edit any file listed in `forbidden_files`.
- Do not broaden scope without regenerating patch plan, context pack, and patch-edit manifest.
- After any patch, run the post-patch validation command before case-card promotion.

## Change intent

- Summary: Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.
- Requirements:
  - - The change SHALL preserve SQL correctness and existing compatibility unless the proposal explicitly says otherwise.
  - - The change SHALL include regression validation or a documented reason why local validation is not possible.
  - - The change SHALL keep patching blocked when reproduction evidence is missing or only `not_reproduced`.
  - - Imported issue/CI evidence SHALL be reviewed by a human before patch merge.

## Allowed files

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- `regression-test/data/ddl_p0/test_create_view_nereids.out`
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`

## Forbidden files

- None recorded

## Required validation

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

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
