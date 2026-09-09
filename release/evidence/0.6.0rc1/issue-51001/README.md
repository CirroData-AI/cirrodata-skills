# Issue 51001 BE qualification evidence

This record preserves the issue 51001 qualification sequence without bundling sealed evaluator labels,
Candidate inputs, generated Context Packs, Doris source patches, or runtime logs into the release archive.
The immutable external artifacts are represented only by their SHA-256 commitments in
`evaluation/commitments/0.6.0.yaml`.

## Localization result

- Baseline: Apache Doris `branch-3.1` at `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`.
- The failed v1 prediction is retained and was not overwritten or reinterpreted.
- After the generic routing correction, v2 authorizes the BE date/time computation implementation and
  selects `nereids_p0/sql_functions/datetime_functions/test_date_function.groovy` as its only required test.
- Root-cause-group recall, required-test recall, and required-test precision are `1.0`; unrelated editable
  production files are `0`; the Doris worktree remained unchanged before Executor.

## Runtime result

- After the operator-built BE was deployed and restarted, the original nullable-expression reproduction
  returned `NULL`.
- Arithmetic, cast, nested-function, direct-null, and nullable-column control queries also returned `NULL`.
- Compilation was not repeated because the operator had already built and deployed the BE.
- The full required suite stopped at a pre-existing `dayname` assertion before reaching the new assertion.
  The checked-out baseline hard-codes English day names, while the sole deployed BE reported
  `doris-3.1.4-rc02-Unknown` and returned `星期六`; this is classified as deployed-binary/baseline drift,
  not a Candidate semantic failure.
- `be/src/io/cache/block_file_cache_factory.cpp` remains an operator-declared compatibility-only drift and
  is not admitted to Candidate scope.

## Acceptance boundary

This is a successful routing and online-behavior qualification with targeted regression status
`environment_blocked`. Because v2 was generated after inspecting the failed v1 and applying a general
routing correction, issue 51001 is not a fresh blind held-out member and cannot by itself close final 0.6.0
dual-case acceptance.
