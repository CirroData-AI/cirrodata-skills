# Script Versions

This is the canonical release-gated inventory of every `scripts/*.py` file that exposes `VERSION` or `SCRIPT_VERSION`. Run `make validate-script-versions` after a version change; it requires both inventories to be complete, exact, duplicate-free, and synchronized.

| Script | Version | Status |
|---|---|---|
| `agent_patch_loop.py` | `2026-10-27-v2.1-reviewed-assertion-handoff` | Stable |
| `apply_patch_plan.py` | `2026-10-27-v2.6-reviewed-mapped-scope` | Stable |
| `artifact_metadata.py` | `2026-07-15-v1.1-yaml-lineage` | Stable |
| `build_history_index.py` | `2026-07-01-v1-history-cochange-index` | Stable |
| `build_release_manifest.py` | `2026-10-21-v2-candidate-fingerprint` | Stable |
| `build_repo_index.py` | `2026-11-06-v2.24-route-guards-and-explicit-test-membership` | Stable |
| `candidate_cycle.py` | `2026-08-31-v1.1-classified-single-pre-execution-repair` | Stable |
| `candidate_failure_contract.py` | `2026-10-27-v1.3-reviewed-assertion-failures` | Stable |
| `candidate_quality_gate.py` | `2026-10-30-v2.9-conditional-golden-order` | Stable |
| `case_card.py` | `2026-07-15-v1.4-patch-execution-lineage` | Stable |
| `collect_regression_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | Stable |
| `collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | Stable |
| `commit_planner.py` | `2026-08-05-v1.2-issue-verified-only` | Stable |
| `compare_localization_reports.py` | `2026-10-21-v1.4-tests-and-immutability-gate` | Stable |
| `context_pack.py` | `2026-10-27-v1.31-semantic-review-contract` | Stable |
| `delivery_status.py` | `2026-08-01-v1-local-first-delivery` | Stable |
| `doris_agent_cli.py` | `2026-06-30-v1-doris-agent-cli` | Stable |
| `evaluate_localization.py` | `2026-09-20-v1.6-replay-provenance` | Stable |
| `failure_log_analyzer.py` | `2026-08-25-v1.5-assertion-first-classification` | Stable |
| `freeze_workflow_release.py` | `2026-07-15-v1.1-run-dir-relative-artifacts` | Stable |
| `generate_localization_predictions.py` | `2026-09-19-v1.1-repository-bound-predictions` | Stable |
| `replay_localization_cohort.py` | `2026-09-20-v1.3-stable-control-plane` | Stable |
| `import_issue_evidence.py` | `2026-09-19-v1.3-sql-null-scalar` | Stable |
| `localization_rules.py` | `2026-10-27-v1.3-reviewed-exact-mappings` | Stable |
| `investigation_note.py` | `2026-07-02-v1.1-investigation-note-autofill` | Stable |
| `patch_executor.py` | `2026-10-27-v1.10-consumed-semantic-review` | Stable |
| `patch_planner.py` | `2026-10-27-v1.26-reviewed-semantic-families` | Stable |
| `patch_proposal.py` | `2026-09-16-v3.5-manifest-v2-regression-unit` | Stable |
| `patch_verifier.py` | `2026-10-06-v3.5-regression-command-binding` | Stable |
| `pr_check.py` | `2026-07-15-v3.2-artifact-lineage` | Stable |
| `release_archive.py` | `2026-09-11-v3-derived-release-evidence` | Stable |
| `release_readiness.py` | `2026-10-21-v3-candidate-bound-approvals` | Stable |
| `route_request.py` | `2026-06-30-v1-knowledge-map-router` | Stable |
| `run_manifest.py` | `2026-07-15-v1-run-manifest-lineage` | Stable |
| `run_selected_tests.py` | `2026-09-16-v3.1-regression-lifecycle-evidence` | Stable |
| `select_tests.py` | `2026-09-20-v2.7-mysql-load-request-routing` | Stable |
| `smoke_installed_release.py` | `2026-09-11-v6-jdk17-auto-detection` | Stable |
| `spec_change.py` | `2026-07-22-v1.2-task-bound-requirements` | Stable |
| `test_runtime_preflight.py` | `2026-10-14-v1.4-topology-dependencies` | Stable |
| `validate_artifact_contract.py` | `2026-11-02-v3.9-investigation-actions` | Stable |
| `validate_knowledge_map.py` | `2026-10-13-v3.5-exact-baseline-overlays` | Stable |
| `validate_localization_debt.py` | `2026-09-10-v1-localization-debt-budget` | Stable |
| `validate_release_bundle.py` | `2026-10-19-v9-read-only-context-bundle` | Stable |
| `validate_release_state.py` | `2026-10-21-v2-current-document-inventory` | Stable |
| `validate_script_versions.py` | `2026-09-09-v1-complete-script-inventory` | Stable |
| `validate_skill_product.py` | `2026-09-10-v3.1-progressive-disclosure-contract` | Stable |
| `validate_team_trial.py` | `2026-10-21-v2-exact-roles-and-scenarios` | Stable |
| `workflow_smoke_test.py` | `2026-07-15-v1.2-run-lineage-validation` | Stable |

## Supported regression commands

Published Skills use the caller-owned workspace wrapper. For direct Makefile use, the repository variable is `CIRRODATA_REPO`:

```bash
make collect-regression-evidence-dry-run CIRRODATA_REPO=/path/to/doris
make collect-regression-evidence CIRRODATA_REPO=/path/to/doris REGRESSION_MAX_CANDIDATES=5
make cirrodata-regression-evidence-flow CIRRODATA_REPO=/path/to/doris \\
  BASE_REF=origin/branch-3.1 QUERY="issue summary"
```

The direct Groovy regression runner is the primary evidence path; SQL extraction is fallback/debug only.
