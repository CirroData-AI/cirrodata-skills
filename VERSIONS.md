# CirroData Skills version inventory

`VERSION` is the sole product-version source. Version `0.16.1` was released on 2026-10-23 after clean packaging/readiness, Python 3.10–3.14 CI and fresh candidate-bound role approvals. Tag `v0.16.1` binds `3b9e8329e7d408e5cf77e5445ae97c7ad81c7d53`. Original `0.16.0` assets remain available for rollback; its tag binds `d27839c0547369c9dbcbc314eac76338aaa23a0f`.
Wheel metadata, CLI output, release manifests, the case catalog, and the team-trial plan must agree with it.

Script producer versions are independent artifact-contract identifiers. Their one canonical, machine-checked
inventory is [`scripts/VERSIONS.md`](scripts/VERSIONS.md); the synchronized Chinese copy is
[`scripts/VERSIONS.zh-CN.md`](scripts/VERSIONS.zh-CN.md). Do not duplicate script versions in this file.

Run the version and release governance checks with:

```bash
make validate-script-versions PYTHON=.venv/bin/python
make test PYTHON=.venv/bin/python
```

## Product status

| Product | Status | Evidence claim |
|---|---|---|
| 0.16.1 | released stable | Contract/consistency fixes, clean commit-bound FE/BE Manifest replay; 532 tests, JDK 17 release CI, fresh candidate-bound approvals and final gates passed. No new runtime, held-out or whole-branch claim. |
| 0.16.0 | released stable | Bounded source/assertion review, narrowing-only Manifest handoff, append-only admission reviews and audited context trimming; development/static replay plus historical post-correction qualification, not new held-out or whole-branch qualification. Explanation-list ordering is a disclosed non-behavioral limitation. |
| 0.15.0 | released stable | Evaluation receipts and read-only diagnosis; 11 frozen outcomes revalidated; no independent held-out, precision or new runtime/repair claim. |
| 0.14.0 | released stable | Exact 4.1 FE/BE/basic LOAD observed execution, BE historical closure and two commit-bound controlled recovery handoffs; no whole-branch or held-out claim. |
| 0.13.0 | released stable | Exact 4.0 source/Manifest replays and two historical repair closures; 4.1 source inventory only; no whole-branch or new held-out claim. |
| 0.12.0 | released stable | Classified issue intake, redacted diagnosis, Agent-runtime recovery and two historical workflow qualifications. |
| 0.11.0 | released baseline | Issue drafts, missing-input checks, project configuration and task recovery. |
| 0.10.1 | released baseline | First-use/resume documentation compatibility fixes. |
| 0.10.0 | released baseline | Development-cohort localization replay and post-correction qualification; no independent LOAD held-out claim. |
| 0.9.0 | released stable | Regression authoring and verification closure: Manifest v2, reviewed waivers, atomic suite/golden-output authorization, and bound same-test fail-before/pass-after evidence; no new held-out claim. |
| 0.8.1 | released stable | Compatibility and observability convergence: v1 localization reads, deployment provenance, Python 3.14, release-stage separation, and two read-only regression replays; no new held-out claim. |
| 0.8.0 | released stable | Declarative, branch-scoped localization drives Patch Planner, Context Pack, Manifest, and required tests; seven regression/development cases passed qualification without a new held-out generalization claim. |
| 0.7.0 | released baseline | Skill shape and contract convergence; workflow semantics and authority remain unchanged. |
| 0.6.0 | released baseline | Post-correction FE/BE dual-domain qualification passed. |

The 0.6.0 claim explicitly excludes a fresh two-case held-out generalization pass. The frozen cohort missed
required-test exactness and blocker-accuracy thresholds; corrected cases remain qualification-only. See
[`evaluation/commitments/0.6.0.yaml`](evaluation/commitments/0.6.0.yaml) and
[`release/evidence/0.6.0/README.md`](release/evidence/0.6.0/README.md).

Candidate execution remains single-attempt plus at most one classified pre-execution repair. Build, deploy,
restart, commit, push, tag, and upstream publication require their existing explicit gates or human authority.
