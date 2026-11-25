# Offline localization evaluation

This directory measures localization and test-selection quality without making historical patches
available to Candidate generation.

The [0.18.0 stable release work plan](plans/v0.18.0-stable.md) records the published RC1,
the remaining stable-release decision and the local evidence retention inventory.

## Isolation model

- `inputs/` contains only reviewed issue descriptions and reproductions. A Candidate run may receive
  one copied input file, never the dataset directory.
- `labels/` contains evaluator-only domains, root-cause groups, required tests, and final status.
- `predictions/` must be frozen and hashed before the evaluator opens any label.
- Regression labels may be checked into this repository for deterministic development tests, but they
  must not appear in Candidate `allowed_read_roots`.
- Sealed held-out labels are not checked into the control-plane repository. Only their SHA-256
  commitments may be recorded; the release evaluator receives the separate label directory after the
  two predictions are frozen.
- Historical patches and diffs are forbidden as Candidate inputs in every split.
- `evaluation/` is intentionally source-checkout-only and excluded from release wheels. Prediction
  generation must use an installed control plane whose allowed read roots do not contain this directory.
- Baseline predictions may cite checksum-bound manifests and verification reports as evaluator
  provenance; the scorer verifies those hashes, but never exposes the cited artifacts to Candidate input.

The 0.5.1 baseline is retrospective and uses only checksum-bound manifests and verification reports.
It is not a held-out generalization claim. In particular, it records missing context-byte telemetry and
any over-broad required-test selection honestly rather than rewriting the baseline.

Run the baseline with:

```bash
make evaluate-localization-baseline
```

The baseline command only re-scores immutable historical predictions. The non-regression command first
generates new label-blind predictions with the current router and localization-rules hash, scores them only
after all predictions are frozen, and rejects per-case root-cause recall or editable-scope regressions:

```bash
make evaluate-localization-non-regression
```

For the slower repository-backed replay, prepare a clean Doris checkout at the dataset's exact
`repository.base_ref`, choose a new empty caller-owned workspace, and run:

```bash
make evaluate-localization-repository \
  LOCALIZATION_REPLAY_REPO=/path/to/clean/frozen/doris \
  LOCALIZATION_REPLAY_WORKSPACE=/tmp/cirrodata-localization-replay
```

This generates bound Patch Plan, Context Pack, Spec Change, and Manifest v2 artifacts for every case,
validates the strict `patch-ready` profile, freezes predictions before loading labels, and rejects any
Doris worktree mutation. The replay also binds the control-plane worktree state and fails if that state
changes while cases are being generated; the evaluator rejects a prediction set with mixed provenance.

The checked-in executable development cohort now contains nine cases and machine-checks coverage of
FE analysis, Nereids rewrite, BE vectorized execution, storage/state recovery, load, and schema change.
Every case has already influenced development, so this is a current-code non-regression gate—not a new
held-out generalization claim. Issue 66419 is development-only because its public discussion names the
root-cause files and repair scope. Repository-backed Context Pack/Manifest replay is available; issue 51204
is recorded separately as post-correction qualification and cannot replace a fresh LOAD held-out case.

The frozen 0.6.0 cohort contains two externally labelled cases, but it missed required-test exactness and
blocker-accuracy thresholds. The release commitment therefore records only post-correction FE/BE
qualification and explicitly excludes a fresh held-out generalization claim. Corrected qualification cases
must never be promoted retroactively into the blind cohort.

Held-out input, prediction, label, and evaluator artifacts remain outside this repository. Their immutable
hashes and cohort status are recorded under `commitments/`. The checked-in routing matrix under
`tests/fixtures/` protects interactions among declarative rules, but is ordinary deterministic regression
coverage—not a substitute for a larger sealed evaluation cohort.

## Split lifecycle

Every case has exactly one tier: `regression`, `development`, `held_out`, or `qualification`.
Promotion into `held_out` is forbidden. When a held-out input, prediction, failure, or label is used to
diagnose or tune routing, that case is permanently downgraded to `development`; deleting the diagnostic
record, changing its identifier, or moving its label cannot restore held-out status. Qualification proves
post-correction domain behavior only and must never be reported as blind generalization.
