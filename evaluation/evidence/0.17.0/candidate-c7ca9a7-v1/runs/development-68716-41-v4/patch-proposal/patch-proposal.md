# Candidate Patch Proposal

- Status: `blocked`
- Decision: `propose_patch`
- Root cause: StringArithmetic.substringIndex always splits from the left before selecting negative-count components. For aaa/aa/-1, left scanning consumes the delimiter at index 0 and returns a, whereas a right-side search consumes index 1 and returns the empty suffix. Select non-overlapping occurrences from the requested side, with a widened absolute count to avoid Integer.MIN_VALUE overflow.

## Modifications

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`: Search delimiters from the requested direction and preserve return type and not-enough-occurrences behavior.
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`: Add the reviewed row and all eight exact approved queries before existing cleanup; use statement-local hints without changing session settings.
- `regression-test/data/function_p0/test_substring_index_columns.out`: Append the eight reviewed golden sections, preserving one empty-string row separately from zero rows and keeping NULL as backslash-N.

## Semantic Change

- Before: Negative literal folding chooses left-split occurrences and returns a for the overlapping aaa/aa boundary, unlike BE and column execution.
- After: Candidate uses directional full-width delimiter searches and authors all eight approved literal/column/control SQL and golden pairs; runtime results remain unverified.

## Expected Tests

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`

## Blockers

- git apply check failed: /private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs/development-68716-41-v4/candidate/candidate.patch:106: new blank line at EOF.
+
error: 1 line adds whitespace errors.
