# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: BaseViewInfo.createFinalCols uses the two-argument Column(name, type) constructor in both inferred-name and explicit-name branches. The bound Column API defaults that overload to isAllowNull=false, while its three-argument overload propagates the supplied nullability. Consequently nullable analyzed Slots lose their metadata when view columns are persisted.

## Modifications

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`: Pass each analyzed output Slot nullable flag to the verified three-argument Column constructor in both view column naming branches.
- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`: Add DESC metadata assertions for inferred and explicit names, VARCHAR width and NOT NULL controls; retain all existing view regression checks.
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`: Add nested-CAST view metadata assertions for both naming branches while retaining original star-except and SQL rewrite checks.
- `regression-test/data/ddl_p0/test_create_view_nereids.out`: Add expected NULL/value rows for the new direct CAST view queries without replacing existing golden sections.
- `regression-test/data/view_p0/create_view_star_except_and_cast_to_sql.out`: Add expected NULL/value rows for nested CAST view queries without replacing existing star-except/cast SQL golden sections.

## Semantic Change

- Before: Nullable CAST NULL view columns are persisted as NOT NULL in both naming branches.
- After: Persisted view columns reflect each analyzed Slot nullable flag, including explicitly named view columns.

## Expected Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
