# Read-only investigation and stopping

Use this mode when the user asks for source investigation or an existing localization blocker needs
bounded evidence. It does not require a runtime, grant repair permissions, or replace a bound plan with
an approved Manifest. Retain the exact input, source commit/tree, index and prior evidence.

For a bound run, `replay investigate-v2 --index-dir <exact-index>` prints the first-pass investigation.
Preserve its output as a new file inside the run's input root and record its SHA-256; do not overwrite an
old report. Source/test candidates that exceed the first-pass budget remain unread. Generated questions
can guide later reads; they do not make the first-pass result complete.

Read the concise source-bound view with explicit caller-provided paths and hashes:

```bash
cirrodata-skills replay investigation-status \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --source-report "$SOURCE_REPORT" --source-sha256 "$SOURCE_SHA256" --summary-only
```

`read_facts` cite actual byte ranges, blobs, fragment report hashes and excerpts. These are lexical text
facts. `caller_interpretations` retain support, refutation, disagreement and unknowns without certifying
a root cause. `gaps` retain missing declarations, unresolved receiver/overload, guard inputs and coverage.
Each direction has a generated request or a reason to stop; do not fill a gap with a same-name guess.

Select one existing `next_requests` entry when it can distinguish a remaining explanation. Its
`prepare_command` materializes an explicit request through `replay investigation-proposal`; it does not
read source. Submit the returned action with `replay investigation-action`, then follow
`investigation-status` to read pending fragments or assess already-read evidence. Action and fragment
parents are separate exact hashes. The full status view, without `--summary-only`, retains resume
commands and request templates. Recheck status before appending after an interruption.

State evidence and counterevidence in the assessment; cite the actual fragment and excerpt hash when
using `explanation_assessments`. A written branch is not proof of which branch runs for the frozen input.
An unresolved receiver, comparator or authorization path remains unknown. Do not infer required tests,
runtime reproduction or a fix from a static helper link.

For explicit text-location requests, v3 binds a blob and word/occurrence, excludes comments, and can
locate SQL strings. It charges the full blob before returning at most16KiB. A helper's first occurrence
may be a call rather than a declaration; preserve that limitation. Repeated reads can have zero new Git
bytes while still incurring full cache I/O. Do not reset a run to evade either budget.

When an unresolved pending direction cannot proceed, `investigation-action` accepts a caller-owned
termination input. `terminate_reason` is required; optional `disposition` is `insufficient_evidence` or
`baseline_not_applicable`. The summary marks these **by_caller**, preserves the reason and recommends
no further reads. Cite baseline evidence for an inapplicable decision; a tool failure, drift rejection or
missing runtime is not evidence that the baseline is inapplicable. This disposition is not an independent
quality label. A new action requires a deliberate new choice.

Historical `selected_proposal_id` identifies the generated question actually recorded by the action.
`review_question_id` is a current review template and may change as feedback parents change. Manual
actions have no generated selection ID; do not replace it with a reconstructed template ID.

Stop on binding drift, ambiguous evidence without an exact next address, or exhausted budget. Preserve
failed reads and residual locks for inspection; do not remove locks automatically or grant edit/test
authority. Skills and CLI tests establish engineering behavior; independent review still decides whether
the investigation distinguished useful explanations.
