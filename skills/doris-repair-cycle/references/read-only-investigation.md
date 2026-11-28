# Read-only investigation and stopping

Use this mode when the user asks for source investigation or an existing localization blocker needs
bounded evidence. It does not require a runtime, grant repair permissions, or replace a bound plan with
an approved Manifest. Retain the exact input, source commit/tree, index and prior evidence.

For a bound run, `replay investigate-v2 --index-dir <exact-index>` prints the first-pass JSON and saves
the same bytes and SHA-256 receipt under `inputs/$RUN_ID/first-pass.json` and `first-pass.sha256`.
Run the printed `tasks resume` command for a verified handoff and a copyable investigation-status command.
Redirect stdout to a separate file if an additional export is needed. A different report requires a new run.
Source/test candidates beyond the first-pass budget remain unread.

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

Select one existing `next_requests` entry when it can distinguish a remaining explanation.
`selection_evidence` explains which reported identifier or operation and context appear in the
requested target. Use the match to choose a question, then state what observation would change your
conclusion. For a target with no direct match, identify the specific check it would answer before
using a read. Its
`prepare_command` materializes an explicit request through `replay investigation-proposal`; it does not
read source. Submit the returned action with `replay investigation-action`, then follow
`investigation-status` to read pending fragments or assess already-read evidence. Action and fragment
parents are separate exact hashes. The full status view, without `--summary-only`, retains resume
commands and request templates. Recheck status before appending after an interruption.

To recheck the original binding on resume, pass the same explicit repository and base ref used
for `bootstrap`:

```bash
cirrodata-skills bootstrap-check --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
```

State evidence and counterevidence in the assessment; cite the actual fragment and excerpt hash when
using `explanation_assessments`. A written branch is not proof of which branch runs for the frozen input.
An unresolved receiver, comparator or authorization path remains unknown. Do not infer required tests,
runtime reproduction or a fix from a static helper link.

Choose one address mode for every entry in an explicit request's top-level `fragments` array.
Each entry also requires `path` (relative to the bound repository), `length` (bytes), and `terms`.

| Address you have | Top-level version | Address fields |
| --- | --- | --- |
| Exact byte offset at a UTF-8 boundary | Omit `schema_version` | `offset` (zero-based, including 0 for the start of the file) |
| Exact source line and a code identifier on that line | `cirrodata.fragment-request/v2` | `line_start` (one-based), `anchor_symbol` (also in `terms`), `blob_id` |
| A word in code or SQL text and its occurrence | `cirrodata.fragment-request/v3` | `match_term` (also in `terms`), `occurrence` (one-based), `blob_id` |

Use the blob ID from the bound index or a verified source report. If you have a file-start offset and
a blob ID but no exact line or symbol, the byte-offset request uses only `path`, `offset`, `length` and
`terms`. For a known word but no line, use v3. Literal v3 matching excludes comments and can find
words in SQL strings. Its first occurrence can be a call. Use a generated declaration request when
you need the Groovy declaration and a bound locator is available.

On an address field error, keep the rejected request. Write a new request with one address mode and,
when scheduling an action, bind the new file's SHA-256. Keep the verified action or fragment parent
hash for the command you are retrying. Reads charge the full blob before returning at most 16 KiB.
Repeated reads can charge cache I/O with zero new Git bytes. Keep all attempts in the task record.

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


## Paired installation and retrieval preflight

For an existing sealed engineering or synthetic fixture, run
`cirrodata-skills evaluation prospective-spec --help`. The installed root
includes `docs/prospective-investigation-operator.md` with the spec, two-arm
preparation, joint release and recovery procedure.
