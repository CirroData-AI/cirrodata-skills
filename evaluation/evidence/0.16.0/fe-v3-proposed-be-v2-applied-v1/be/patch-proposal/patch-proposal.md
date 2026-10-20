# Candidate Patch Proposal

- Status: `ready_for_review`
- Decision: `propose_patch`
- Root cause: ModuloNumericImpl evaluates signed BIGINT remainder after a shared guard rejects INT64_MIN/-1. Both vector/constant and scalar kernels need a BIGINT-only minus-one fast path to return zero without executing undefined C++ remainder. The guard is shared with pmod and decimal implementations and must not be changed globally.

## Modifications

- `be/src/exprs/function/modulo.cpp`: Return zero for BIGINT mod divisor -1 in vector/constant and scalar kernels; leave shared guard and other implementations unchanged.
- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`: Replace obsolete BIGINT mod exception expectation and exercise four operand shapes, NULL/zero/ordinary controls, INT and pmod guards.
- `regression-test/data/query_p0/sql_functions/math_functions/test_mod.out`: Add reviewed expected remainder and NULL outputs for the new named regression assertions; these are authored expectations, not recorded runtime results.

## Semantic Change

- Before: BIGINT minimum modulo minus one throws instead of returning zero.
- After: BIGINT mod by minus one returns zero for valid non-NULL rows in all operand shapes without evaluating undefined remainder.

## Expected Tests

- `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
