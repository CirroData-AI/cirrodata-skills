# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: The baseline FE substringIndex splits the input from the left for both positive and negative counts. With a self-overlapping delimiter, that selects different occurrences than searching from the right: aaa split by aa leaves a, while the reviewed negative-count behavior selects the delimiter at index 1 and leaves an empty suffix. Handle negative counts using a bounded reverse search and widen before negation, without changing the BE implementation.

## Modifications

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`: Use right-to-left full-delimiter searches for negative counts while retaining the positive split behavior, insufficient-occurrence result and string type.
- `regression-test/data/function_p0/test_substring_index_columns.out`: Insert the exact eight reviewed golden sections before existing sections, retaining null and one-empty-string rows and avoiding a new blank EOF.
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`: Insert the reviewed id=11 row and eight exact SQL/tag assertions before existing table cleanup; only statement-local fold/cache hints are used.

## Semantic Change

- Before: Literal FE folding scans delimiter occurrences from the left and can disagree with the right-side BE/column result for negative counts and overlapping delimiters.
- After: The new Candidate searches from the right for negative counts and implements all eight approved literal SQL/golden assertions; results have not been executed.

## Expected Tests

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`
