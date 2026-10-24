# Two-family development review

Control: 113fd2bb328d5b15ca92be8211630aec6a3798ec (0.16.1), clean.
Doris: 5dbec55b399c2c4323f565bb2c6745cacb574416 (4.1.4.1), clean isolated checkout.
Written after both immutable first planning blockers were imported. Public issue analysis was known
before replay, but no root-cause prose, source path, evaluator label or historical patch was supplied
to the producer. This is development supplementation, never independent held-out.

## 68716: literal folding versus column execution

The exact source contains `StringArithmetic.substringIndex` using left-to-right Java `split`, and
`FunctionSubstringIndex` in `function_string_search.cpp` uses reverse `rfind` for negative counts.
This supports the reported cross-layer responsibility mismatch for self-overlapping delimiters.
It does not establish which layer should change, nor make both files mandatory editable files.
Intended function semantics and compatibility must be approved before a patch scope is chosen.

Existing `function_p0/test_substring_index_columns.groovy` exercises column and dynamic arguments;
its golden exists. It is a suitable minimal authoring candidate, not already-proven defect coverage.
Add literal/column and fold-disabled comparisons for self-overlapping delimiters, plus positive
count, non-overlapping and empty/NULL boundary controls. Do not auto-waive new assertions merely
because a matching function name exists. A separate folding suite is optional if the selected suite
can cover both execution paths; avoid requiring every suite with a substring_index mention.

First planning result: PLANNING_FAILED, no matching rule or fallback for branch-4.1.
Post-freeze `replay investigate` finds both implementation files using only substring_index, but
marks them read-only/unreviewed; golden evidence includes ambiguous repeated tags. It does not
grant an editable Manifest, prove assertion coverage, or replace the first blocker.

## 69490: correlated subquery limit/offset/order semantics

The exact 4.1 source has `EliminateLimitUnderApply` dropping a correlated limit without checking
zero/offset/subquery kind, and `EliminateSortUnderApply` removes sort nodes. The source paths and
reported responsibility are applicable for investigation even though the issue reports master.
Runtime reachability and all expected outputs on this 4.1 baseline remain unknown; do not mark
version applicability confirmed from matching source alone.

`nereids_p0/subquery/subquery_unnesting.groovy` has correlated EXISTS LIMIT 1 checks and an existing
golden. It is a minimal suite-authoring candidate, not coverage for LIMIT 0/OFFSET/IN top-1.
Add the three frozen cases with deterministic result ordering and positive correlated EXISTS LIMIT 1,
uncorrelated subquery and limit-under-aggregate/filter controls. Rule-level tests may also be needed
after the repair design is reviewed; no exact minimal native test list is approved here.

First planning result: PLANNING_FAILED, no matching rule or fallback for branch-4.1.
Post-freeze `replay investigate` returns evidence_required with no files. It interprets the prose
version text `master (reported)` as a callable and excludes EXISTS as background. This exposes a
generic prose/SQL boundary and operator-semantic retrieval gap; preserve the output, do not insert
the known implementation symbols into this frozen input to manufacture a successful replay.

## Follow-up scope, not implementation in this batch

1. Separate SQL extraction from prose/version metadata and recognize bounded relational operators.
2. Diagnose missing semantic-family/branch mapping without inventing file-specific issue routes.
3. Discover source responsibilities and minimal assertion/golden candidates, then require the
   existing review-to-Manifest and independent Executor gates. Do not turn clue hits into edit grants.
4. Any correction gets a new v2 run on the same frozen SQL; preserve both v1 blockers and diagnostic
   outputs. Evaluate adjacent positive/negative cases and 3.1/4.0 non-regression before claiming gain.

No database runtime, Candidate, patch, deployment, commit or new qualification occurred. The labels
and required-test selections below are proposals for human review, not confirmed evaluator labels.
