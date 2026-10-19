# Candidate Patch Proposal

- Status: `blocked`
- Decision: `blocked`
- Root cause: BaseViewInfo.createFinalCols constructs inferred and explicitly named catalog columns without propagating output Slot nullability. The current bounded Context Pack does not include the catalog Column API definition needed to verify a safe nullable setter or constructor signature.

## Modifications

- None

## Semantic Change

- Before: Nullable CAST NULL view columns are persisted as NOT NULL.
- After: Not proposed: Column nullability API evidence is missing from authorized Candidate context.

## Expected Tests

- `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`

## Blockers

- Missing authorized catalog Column nullability API definition; prepare a new run with bounded dependency context and obtain fresh review binding before drafting the FE patch.
