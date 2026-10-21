# 0.16.0 release evidence

Both release roles explicitly approved 0.16.0 on 2026-10-21. Final clean-commit gates must pass before
tag/Release creation. Four legacy scenario IDs are retained for
contract compatibility; their exact validation kinds are declared in the plan and receipts. Static
replay, controlled tests and read-only audit of historical closures are not new live trial claims.

Large evaluator inputs, labels, patches and runtime archives remain under `evaluation/evidence/0.16.0/`
and are excluded from release bundles. This directory contains small audit receipts with original
commit/hash references. Original archives and failed comparisons must not be rewritten.

Known limitation: 26 observed explanation rows differ only in identifier/symbol list ordering across
processes. Structured choices, scores, input/source hashes, required tests and authority bindings match;
byte-identical explanations are not promised. This limit was disclosed before the approval request.

`SHA256SUMS` covers the files in this directory except itself. `approvals.json` records the explicit
0.16.0 statements and approved candidate. Final packaging must bind its own clean source commit;
the earlier preparation manifest remains bound to its original commit and is not overwritten.
