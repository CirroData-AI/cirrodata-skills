# 0.5.1 localization baseline

This baseline is retrospective evidence for measuring 0.6.0 localization changes. It is not a
held-out generalization result and must not be used as Candidate input.
Its adjacent `dataset.yaml` freezes the original two-case membership so expansion of the active
development cohort cannot silently change the historical score.

Run it from a source checkout with:

```bash
make evaluate-localization-baseline PYTHON=.venv/bin/python
```

The frozen baseline records:

- root-cause group recall: `1.0`;
- unrelated production files admitted to the Manifest: `0`;
- exact required-test selection: `0.5`;
- blocker and final verification status accuracy: `1.0`;
- worktree immutability before Executor: `1.0`;
- compile and targeted regression pass rate for environment-ready cases: `1.0`;
- Context Pack byte telemetry: unavailable in the 0.5.1 archives.

The required-test gap is intentional: issue 51062 selected a production regression test plus two
helper/unit-test paths, while the reviewed minimum required set contains only the regression test.
The baseline must remain unchanged so later improvements are measurable.

Acceptance for 0.6.0 requires a separate sealed held-out cohort with one FE case and one BE or
storage-execution case. The checked-in regression labels cannot satisfy that gate.
