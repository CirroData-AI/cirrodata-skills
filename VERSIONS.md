# CirroData Skills version inventory

`VERSION` is the sole product-version source. The source candidate is `0.19.2`. The latest stable release at candidate freeze is `0.19.1`, released on 2026-11-27 (UTC).
The release is bound to `v0.19.1@9969238e2ce9f4280980b6c972a98fe12773bbeb`.
The previous stable `0.19.0` assets remain available for rollback.

The [release notes by version](docs/releases/README.md) link each published tag to its notes and downloads.
The opt-in [0.18.0rc1 preview](docs/releases/v0.18.0-rc1.md) was published on 2026-11-25.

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
| 0.19.2 | candidate | Active Agent installation and terminal version checks, automatic first-pass persistence and verified investigation handoff. [Candidate scope](docs/v0.19.2-release-notes.md). |
| 0.19.1 | released stable | Improved BE fragment selection, thirteen bounded replays and signed trial assets. [Release notes](docs/v0.19.1-release-notes.md). |
| 0.19.0 | released stable | Independently reviewed scope proposals feed the work order's Manifest. Three proposals and two strict Doris regressions passed. The fixed first-pass localization replay was 8/9. Four trials and candidate-bound approvals passed. [Acceptance](docs/v0.19.0-release-acceptance.md). |
| 0.18.1 | released stable | Batch installation recovery, verified investigation handoff and frozen release checks. Four trials passed and both roles approved the published assets. [Acceptance](docs/v0.18.1-release-acceptance.md). |
| 0.18.0 | released stable | Bounded read-only source investigation and recovery. Frozen first-pass duties 8/9; 12 independently scorable cases, with one each in storage/recovery and authorization/transaction. The #66024 historical pair is missing and localization quality for that case is unverified. [Release acceptance](docs/v0.18.0-release-acceptance.md). |
| 0.18.0rc1 | released prerelease | Opt-in read-only source investigation. The preview keeps its own evidence and release tag. |
| 0.17.0 | released stable | Review-gated exact-baseline Manifest/assertion handoff; #68716 strict issue_verified and #69490 baseline-inapplicable blocking. 572 tests, bounded non-regression, six-job CI, final clean package/readiness and fresh candidate-bound approvals passed. Six assets downloaded and verified; no two-repair, held-out or whole-branch claim. |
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
