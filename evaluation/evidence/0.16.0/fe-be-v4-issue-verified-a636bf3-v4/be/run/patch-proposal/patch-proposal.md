# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: ModuloNumericImpl dispatches scalar and vector-constant BIGINT minimum/-1 to the shared FPE guard before returning the mathematically zero remainder. Constant-vector/vector-vector delegate to scalar apply; the shared guard must remain unchanged for other functions and widths.

## Modifications

- `be/src/exprs/function/modulo.cpp`: Handle BIGINT minus-one divisor in mod scalar/vector-constant implementations without modifying shared guard or pmod.
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`: Author shape/NULL/zero/ordinary/promoted-INT expected results while preserving original input dump and pmod control; align golden order.
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`: Author shape/NULL/zero/ordinary/promoted-INT expected results while preserving original input dump and pmod control; align golden order.

## Semantic Change

- Before: BIGINT minimum modulo minus one raises INVALID_ARGUMENT.
- After: BIGINT modulo minus one returns zero for every operand shape, with unchanged NULL/zero/ordinary results and pmod exception.

## Expected Tests

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
