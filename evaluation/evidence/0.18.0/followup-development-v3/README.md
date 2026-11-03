# Same-input development comparison v3 (not clean acceptance)

Base HEAD: `bed7367`; uncommitted product snapshot is bound by
`product-fingerprint.json`. Same 15 frozen inputs and exact source baselines;
verified v2 relation indexes reused. No labels or analyst-selected paths were fed
to prediction. `replay.py` verifies product fingerprint unchanged during replay.

Only the generic `BY (...)` false-function exclusion changed. #66419 loses the
spurious `by` query, remains evidence_required, and still selects no source file.
The other 14 cases retain status, direct terms and selected paths. Overall:
10 clues_found / 5 evidence_required. All 15 schemas validate and all editing/test
permissions remain empty. No runtime executed; no accuracy improvement claimed.

This is not evidence that the five insufficient cases have been resolved. Their
post-prediction source review is separately stored in
`evaluation/global-investigation-labels-v2/followup-draft.json`, with explicit
assistance provenance and no independent approval. Original predictions and
labels were not overwritten. A future clean committed replay is still required.

`inventory.json` binds generated outputs; `provenance.json` also binds the
comparison and orchestration. This README is tracked separately.
