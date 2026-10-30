# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: StringArithmetic.substringIndex on the exact baseline always splits from the left before selecting a suffix for negative counts. A self-overlapping delimiter therefore chooses a different occurrence than right-to-left evaluation: aaa/aa/-1 folds to a instead of the reviewed empty suffix. Select negative-count occurrences from the right in this FE method without changing BE or expanding the approved scope.

## Modifications

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`: Handle negative counts in substringIndex with lastIndexOf starting at the rightmost possible delimiter; move left by the complete delimiter width and widen the negated count. Preserve positive split semantics and return the original literal when matches run out.
- `regression-test/data/function_p0/test_substring_index_columns.out`: Place the eight exact reviewed expected blocks between the second and third original sql blocks, matching call order. Preserve old rows and original EOF bytes, including exact empty-string and NULL encodings; these are expectations, not observed outputs.
- `regression-test/suites/function_p0/test_substring_index_columns.groovy`: Before the third existing qt_sql, insert id=11 and the eight exact reviewed literal SQL/tag assertions; delete only id=11 before the original query so its result stays unchanged. Keep statement hints local and existing cleanup intact.

## Semantic Change

- Before: Negative-count FE folding selects from a left-to-right split, which can disagree with the reviewed rightmost occurrence behavior.
- After: The Candidate searches full delimiter occurrences from the right for negative counts and authors the exact eight approved assertions in a forward-reachable golden layout; no SQL has been executed.

## Expected Tests

- `regression-test/suites/function_p0/test_substring_index_columns.groovy`
