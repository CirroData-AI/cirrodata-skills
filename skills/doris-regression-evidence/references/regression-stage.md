# Regression evidence reference

Select the smallest repository-native suite that distinguishes actual from expected behavior. Preserve the
exact command, exit status, output, environment, source commit, and artifact lineage. Classify missing JDK,
service, dependency, or deployed-hash mismatches as environment blockers rather than Candidate failures.

Dry run may discover candidates but cannot establish behavioral evidence. A failing suite must not trigger
automatic source rewriting. Return the failure to the normal repair-cycle status machine.
