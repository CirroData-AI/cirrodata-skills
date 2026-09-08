# Script Versions

This file records the currently validated script versions under `scripts/` for the Doris/CirroData repo-level coding agent workflow.

Generated from the current uploaded `scripts/*.py` snapshots.

## Current stable baseline

| Script | Version | Role | Status |
|---|---|---|---|
| `build_history_index.py` | `2026-07-01-v1-history-cochange-index` | Build git history co-change index for test selection. | Stable |
| `build_repo_index.py` | `2026-07-01-v2.8-tree-sitter-child-api-fix` | Build repo file/symbol/test index with optional tree-sitter extraction. | Stable |
| `case_card.py` | `2026-06-30-v1-case-card-generator` | Generate reusable case cards from route, PR, evidence, and test artifacts. | Stable |
| `collect_regression_evidence.py` | `2026-07-03-v1.0.6-suite-dir-selector-placeholders` | Run top-N Doris Groovy regression candidates directly through `run-regression-test.sh`; write reproduction matrix and `evidence.yaml`. | Stable / primary evidence path |
| `collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | Extract SQL from regression cases or issue SQL and optionally execute with mysql client. | Fallback / debug path |
| `context_pack.py` | `2026-09-08-v1.19-date-interval-alias-routing` | Build focused context packs and map equivalent date-interval function spellings to repository-native implementations and tests. | Stable |
| `doris_agent_cli.py` | `2026-06-30-v1-doris-agent-cli` | Local command-style entry points for route and PR check. | Stable |
| `investigation_note.py` | `2026-07-02-v1.1-investigation-note-autofill` | Convert investigation-only plans into evidence collection notes and todo templates. | Stable |
| `import_issue_evidence.py` | `2026-09-02-v1.2-localization-input` | Import flat evidence files or nested `cirrodata.localization-input/v1` reproduction fields. | Stable |
| `apply_patch_plan.py` | `2026-09-08-v1.18-scalar-function-required-tests` | Generate conservative manifests and minimize named scalar-function validation to the focused repository-native SQL regression. | Stable |
| `patch_executor.py` | `2026-09-04-v1.6-required-compound-scope` | Apply quality-gated patches and accept reviewed `required_compound_scope` manifests. | Stable |
| `patch_planner.py` | `2026-09-08-v1.13-scalar-null-semantics-routing` | Route named scalar-function return-value and NULL-semantics failures to BE vectorized execution without FE/catalog/load keyword drift. | Stable |
| `pr_check.py` | `2026-07-02-v3-test-execution-report` | PR readiness checker with selected test execution report integration. | Stable |
| `route_request.py` | `2026-06-30-v1-knowledge-map-router` | Route task/query/diff to knowledge-map modules, risks, tests, and docs. | Stable |
| `run_selected_tests.py` | `2026-07-01-v1.2-env-expansion-bash-path-fix` | Execute selected test plan and capture structured test run reports. | Stable |
| `select_tests.py` | `2026-07-01-v2-history-cochange-selector` | Select fast/medium/heavy tests from repo index and history co-change evidence. | Stable |
| `validate_knowledge_map.py` | `2026-06-29-v3-false-positive-fix` | Validate knowledge-map YAML schema, references, and optional repo paths. | Stable |

## Recommended workflow status

### Primary evidence path

Use `collect_regression_evidence.py` as the primary path for Doris Groovy regression evidence.

Recommended runner command:

```bash
bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

Reason:

- It runs the Doris regression framework directly.
- It preserves suite setup, SQL blocks, assertions, helper functions, and framework behavior.
- It avoids re-implementing the Groovy regression DSL in Python.
- It prevents false positives from SQL extraction without setup.

### SQL extraction path

Keep `collect_sql_evidence.py` as a fallback/debug tool only.

Use it for:

- issue-provided SQL snippets;
- quick mysql-client reproduction attempts;
- generating minimal SQL evidence skeletons;
- debugging extracted SQL candidates.

Do not use it as the main path for executing arbitrary Doris Groovy regression suites.

## Patch gate policy

Current expected behavior:

| Evidence source/status | Patch permission |
|---|---|
| `regression_runner` + `reproduced` | `patch_allowed` with human review |
| `regression_runner` + `not_reproduced` | `investigation_only` |
| `regression_runner` + `environment_missing` | `investigation_only` |
| `regression_runner` + `reproduced_candidate_failure` | `investigation_only` unless manually confirmed |
| `imported_from_issue` | `patch_allowed` with human review |
| `pending_execution` / `skipped` / unknown | `investigation_only` |

## Stable end-to-end flow

```text
route / pr-check
  -> patch_planner
  -> context_pack
  -> collect_regression_evidence
  -> patch_planner gate
```

Expected artifacts:

```text
.skill-runs/patch-plan.json
.skill-runs/patch-plan.md
.skill-runs/context-pack/context-pack.json
.skill-runs/context-pack/context-pack.md
.skill-runs/evidence-candidates/regression-batch-execution-report.md
.skill-runs/evidence-candidates/regression-batch-execution-report.json
.skill-runs/evidence.yaml
```

## Makefile targets

The current Makefile should expose these regression-evidence targets:

```bash
make collect-regression-evidence-dry-run \
  DORIS_REPO=/path/to/doris

make collect-regression-evidence \
  DORIS_REPO=/path/to/doris \
  REGRESSION_MAX_CANDIDATES=5

make doris-regression-evidence-flow \
  DORIS_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="修复 Nereids 下 count distinct 查询结果错误"
```

Default runner:

```makefile
REGRESSION_RUNNER_CMD ?= bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

## Maintenance rules

1. Every script must expose either `VERSION` or `SCRIPT_VERSION`.
2. Every version change should update this file in the same commit.
3. Regression evidence collection should prefer direct Groovy runner execution over SQL extraction.
4. `collect_sql_evidence.py` should not grow into a full Groovy DSL interpreter.
5. Patch automation must never bypass `patch_planner.py` reproduction/evidence gates.
6. Generated artifacts under `.skill-runs/` and `.generated/` should remain git-ignored.

## 2026-08-01 Candidate quality and delivery closure

| Script | Version | Contract |
|---|---|---|
| `candidate_quality_gate.py` | `2026-08-01-v1-candidate-quality-gate` | Binds root-cause evidence, manifest scope, per-file intent, semantic test coverage, source policy, and candidate hashes before executor approval. |
| `delivery_status.py` | `2026-08-01-v1-local-first-delivery` | Records `committed_local`, `pushed_fork`, or separately authorized `submitted_upstream`; local commit is the default stop. |
| `patch_executor.py` | `2026-08-01-v1.3-quality-gate-bound-approval` | Requires a passed Candidate Quality Gate and includes its SHA-256 in the approval token. |
| `patch_proposal.py` | `2026-08-01-v2.1-quality-coverage-contract` | Preserves explicit semantic-to-test coverage from the candidate draft. |
| `validate_artifact_contract.py` | `2026-08-01-v1.7-quality-and-delivery-contracts` | Validates Candidate Quality Gate and delivery closure artifacts and profiles. |

## 2026-08-31 Classified pre-execution Candidate repair

| Script | Version | Contract |
|---|---|---|
| `candidate_failure_contract.py` | `2026-08-31-v1-candidate-failure-contract` | Normalizes Candidate blocker categories and permits repair only for exact pre-execution Candidate-artifact defects. |
| `patch_proposal.py` | `2026-08-31-v3.3-classified-pre-execution-repair` | Emits classified blocker details and a pre-execution failure summary. |
| `candidate_quality_gate.py` | `2026-08-31-v2.2-classified-pre-execution-repair` | Distinguishes localization, semantics, test coverage, patch/compile, environment, and contract failures before executor approval. |
| `candidate_cycle.py` | `2026-08-31-v1.1-classified-single-pre-execution-repair` | Opens at most one repair with immutable Manifest/tests and exact allowed categories/codes; post-execution failures cannot enter it. |

## 2026-09-01 Function value-semantics localization

| Script | Version | Contract |
|---|---|---|
| `patch_planner.py` | `2026-09-01-v1.11-function-value-semantics-routing` | Routes scalar/JSON function result and NULL-semantics bugs to BE vectorized execution unless explicit FE analysis, binding, rewrite, or planning evidence exists. |
| `apply_patch_plan.py` | `2026-09-01-v1.15-compound-diagnostic-localization` | Keeps exact function-named regression peers, preserves camel-case diagnostic types, and focuses compound plan/expression diagnostics on files and tests naming the most specific type. |
| `context_pack.py` | `2026-09-01-v1.15-compound-diagnostic-basename` | Prioritizes source and test basenames naming the most specific type in a compound planner diagnostic over incidental import matches. |

## Next planned scripts

Recommended next additions:

| Script | Purpose |
|---|---|
| `import_issue_evidence.py` | Convert issue/CI evidence into standard `evidence.yaml`. |
| `agent_patch_loop.py` | Later-stage controlled loop: apply edits, run evidence/tests, update plan. |
