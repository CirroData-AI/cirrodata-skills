# Candidate Patch Proposal

- Status: `blocked`
- Decision: `blocked`
- Root cause: EliminateLimitUnderApply removes every correlated limit, discarding zero, OFFSET and row-membership restrictions. The read-only companion EliminateSortUnderApply also unconditionally strips direct/projected sorts. Simply retaining the limit avoids this deletion but does not establish that remaining correlated LIMIT/OFFSET/ORDER BY plans can be decorrelated and executed with all eight approved result assertions.

## Modifications

- None

## Semantic Change

- Before: 
- After: 

## Expected Tests

- `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`

## Blockers

- Insufficient reviewed implementation evidence for a complete success-result Candidate within the one-file scope. A guard-only patch or throwing an unsupported-query error would not satisfy the approved OFFSET, LIMIT 0 and IN top-1 SQL/golden contract. Preserve the Manifest and eight expected assertions; do not expand companions or substitute exception assertions. Further read-only decorrelation/residual-plan investigation and any necessary new scope review are required.
