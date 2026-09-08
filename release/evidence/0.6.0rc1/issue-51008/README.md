# Issue 51008 FE qualification evidence

This record preserves the issue 51008 qualification sequence without bundling sealed evaluator labels,
Candidate inputs, generated Context Packs, Doris source patches, or runtime logs into the release archive.
The immutable external artifacts are represented only by their SHA-256 commitments in
`evaluation/commitments/0.6.0.yaml`.

## Localization result

- Baseline: Apache Doris `branch-3.1` at `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`.
- The failed v1 prediction is retained and not overwritten.
- The corrected v3 Manifest authorizes only
  `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`.
- Its only executable required test is
  `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`.
- Root-cause-group recall and required-test exactness are both `1.0`; unrelated editable production
  files are `0`; the Doris worktree remained unchanged before Executor.

## Runtime result

- After the operator-built FE was deployed and restarted, the original distribution-column ALTER was
  rejected with `Can not modify distribution column[col_varchar]`.
- A control ALTER widening a non-distribution VARCHAR column completed with state `FINISHED`.
- The targeted regression ran under JDK 17 and reported one suite passed, zero failed, zero fatal.
- The initial JDK 23 framework failure is classified as an environment/toolchain mismatch and was
  resolved without changing source or test scope.

## Acceptance boundary

This is a successful FE qualification case. It does not replace either member of the already frozen
0.6.0rc1 cohort and does not alone establish final 0.6.0 dual-case acceptance. A fresh independent
BE or storage-execution case and a newly frozen two-case cohort are still required.
