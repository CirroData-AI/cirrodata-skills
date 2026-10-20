# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: createFinalCols constructs catalog Column with a two-argument constructor that defaults isAllowNull=false; neither output Slot nullability is propagated. Same-baseline Column exposes a constructor taking isAllowNull.

## Modifications

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`: Propagate existing output nullable metadata without altering binding or serialization.
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`: Author native metadata assertions and ordered expected-value blocks while preserving every original test and golden block.
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`: Author native metadata assertions and ordered expected-value blocks while preserving every original test and golden block.
- `regression-test/data/ddl_p0/test_create_view_nereids.out`: Author native metadata assertions and ordered expected-value blocks while preserving every original test and golden block.
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`: Author native metadata assertions and ordered expected-value blocks while preserving every original test and golden block.

## Semantic Change

- Before: Both inferred and explicitly named nullable view outputs are persisted as NOT NULL.
- After: Nullable CAST NULL outputs retain nullable VARCHAR(512) metadata and NULL values; nonnullable literal controls remain NOT NULL.

## Expected Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
