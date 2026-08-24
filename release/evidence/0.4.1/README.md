# CirroData 0.4.1 maintenance evidence

This archive validates a maintenance-only release. It does not create a new Doris Candidate run and
does not claim that the 0.4.0 repair evidence was produced by 0.4.1.

The four required team-trial scenario identifiers are retained for gate compatibility, but their 0.4.1
meaning is deliberately narrow:

1. install and discover the 0.4.1 wheel in an isolated directory;
2. audit the delta from `v0.4.0` and carry forward Candidate provenance without worktree mutation;
3. run the full control-plane suite, including environment-blocked and commit-gate tests;
4. validate the checksum-bound 0.4.0 issue 51062 archive as carried-forward provenance.

The 0.4.0 pilot and release-owner approvals are not inherited. The 0.4.1 plan requires new, separate
human approvals before release readiness can pass.
