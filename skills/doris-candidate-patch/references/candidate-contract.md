# Candidate contract

## Preconditions and read boundary

- Require the bound `repair-cycle-input.json`, `cirrodata.loop-state/v2`, immutable attempt identity,
  repository snapshot, Manifest hash, allowed files, review context, and exact required tests.
- Stop on dirty target paths, repository drift, lineage mismatch, ambiguity, missing localization mappings,
  or Context Pack budget violations. Dropped files are not readable Candidate context.
- Use current evidence and source behavior only. Record concise evidence-backed conclusions, never hidden
  reasoning or an eventual fixing commit/PR.

## Outputs

`candidate.patch` is a standard unified diff restricted to Manifest paths. The proposal input records:

- `decision`: `propose_patch` or `blocked`;
- root cause and current-run plus authorized-repository `evidence_refs`;
- per-file intent and semantic references;
- observable before/after behavior and preserved invariants;
- semantic items, exact Manifest tests, and semantic-to-test coverage;
- the Manifest `regression_test_policy`: modify/create every declared Groovy test file in the Candidate;
- `source_policy.historical_fix_used: false` and `prior_run_candidate_used: false`;
- concrete blockers, empty for a safe proposal.

Evidence references must include one existing path relative to the current run and one plain
repository-relative Manifest-authorized source path. Reject absolute paths, URLs, line suffixes, bootstrap
inputs, candidate outputs, and downstream artifacts.

For `modify_existing` or `create_new`, the Candidate patch must include every declared `test_files` path.
When the declarative rule requires golden output, the paired `regression-test/data/**/*.out` path is part
of the same test unit and must also be patched. An explicit `not_required` decision is allowed only with a
reviewer, timestamp, and concrete human-reviewed reason; it is never inferred automatically. Passing an
unchanged test does not satisfy the authoring contract. Final verification requires the same regression
test and command to fail on the bound base revision and pass after the bound Candidate patch. Both logs,
their hashes, and their observation records must be present in the test-execution artifact lineage.

## Finalize and repair

Before finalization, remove scratch data and run `git apply --check` against the unchanged worktree. The
deterministic finalizer binds hashes, correspondence, exact tests, source policy, and patch applicability.
Finalize once per attempt.

`repair_once` may open attempt 2 only for classified pre-execution Candidate semantic, test-coverage, or
patch-apply defects. Preserve Manifest, inputs, paths, and required tests; address only the returned allowed
categories/codes. Localization, scope, lineage, environment, policy, and post-execution failures are
terminal for this cycle. Attempt 2 cannot open another repair.
