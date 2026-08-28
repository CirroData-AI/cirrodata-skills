# CirroData 0.5.1 maintenance evidence

This archive validates a maintenance-only release for GitHub issue #1. It does not create a new Doris
Candidate run and does not claim that the 0.5.0 issue 50939 evidence was produced by 0.5.1.

The four required team-trial scenario identifiers retain deliberately narrow maintenance meanings:

1. install the 0.5.1 wheel in isolation for Codex, Hermes, and generic directories, and reproduce the
   user-level pip data layout;
2. audit the delta from `v0.5.0` and confirm no repair-semantic path changed;
3. run the full control-plane suite, including environment-blocked and commit-gate coverage;
4. validate the checksum-bound 0.5.0 issue 50939 archive as carried-forward provenance.

The pre-approval wheel is evidence for technical review only. The formal wheel must be rebuilt from a
clean approved commit with `source_dirty=false`. The 0.5.0 approvals are not inherited; 0.5.1 requires
new, separate pilot-operator and release-owner approvals.
