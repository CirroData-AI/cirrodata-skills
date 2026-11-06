# 脚本版本说明

这是所有声明了 `VERSION` 或 `SCRIPT_VERSION` 的 `scripts/*.py` 文件的规范发布清单。修改脚本版本后运行 `make validate-script-versions`；校验会强制中英文清单完整、精确、无重复且相互同步。

| 脚本 | 版本 | 状态 |
|---|---|---|
| `agent_patch_loop.py` | `2026-10-27-v2.1-reviewed-assertion-handoff` | 稳定 |
| `apply_patch_plan.py` | `2026-10-27-v2.6-reviewed-mapped-scope` | 稳定 |
| `artifact_metadata.py` | `2026-07-15-v1.1-yaml-lineage` | 稳定 |
| `build_history_index.py` | `2026-07-01-v1-history-cochange-index` | 稳定 |
| `build_release_manifest.py` | `2026-10-21-v2-candidate-fingerprint` | 稳定 |
| `build_repo_index.py` | `2026-11-06-v2.24-route-guards-and-explicit-test-membership` | 稳定 |
| `candidate_cycle.py` | `2026-08-31-v1.1-classified-single-pre-execution-repair` | 稳定 |
| `candidate_failure_contract.py` | `2026-10-27-v1.3-reviewed-assertion-failures` | 稳定 |
| `candidate_quality_gate.py` | `2026-10-30-v2.9-conditional-golden-order` | 稳定 |
| `case_card.py` | `2026-07-15-v1.4-patch-execution-lineage` | 稳定 |
| `collect_regression_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | 稳定 |
| `collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | 稳定 |
| `commit_planner.py` | `2026-08-05-v1.2-issue-verified-only` | 稳定 |
| `compare_localization_reports.py` | `2026-10-21-v1.4-tests-and-immutability-gate` | 稳定 |
| `context_pack.py` | `2026-10-27-v1.31-semantic-review-contract` | 稳定 |
| `delivery_status.py` | `2026-08-01-v1-local-first-delivery` | 稳定 |
| `doris_agent_cli.py` | `2026-06-30-v1-doris-agent-cli` | 稳定 |
| `evaluate_localization.py` | `2026-09-20-v1.6-replay-provenance` | 稳定 |
| `failure_log_analyzer.py` | `2026-08-25-v1.5-assertion-first-classification` | 稳定 |
| `freeze_workflow_release.py` | `2026-07-15-v1.1-run-dir-relative-artifacts` | 稳定 |
| `generate_localization_predictions.py` | `2026-09-19-v1.1-repository-bound-predictions` | 稳定 |
| `replay_localization_cohort.py` | `2026-09-20-v1.3-stable-control-plane` | 稳定 |
| `import_issue_evidence.py` | `2026-09-19-v1.3-sql-null-scalar` | 稳定 |
| `localization_rules.py` | `2026-10-27-v1.3-reviewed-exact-mappings` | 稳定 |
| `investigation_note.py` | `2026-07-02-v1.1-investigation-note-autofill` | 稳定 |
| `patch_executor.py` | `2026-10-27-v1.10-consumed-semantic-review` | 稳定 |
| `patch_planner.py` | `2026-10-27-v1.26-reviewed-semantic-families` | 稳定 |
| `patch_proposal.py` | `2026-09-16-v3.5-manifest-v2-regression-unit` | 稳定 |
| `patch_verifier.py` | `2026-10-06-v3.5-regression-command-binding` | 稳定 |
| `pr_check.py` | `2026-07-15-v3.2-artifact-lineage` | 稳定 |
| `release_archive.py` | `2026-09-11-v3-derived-release-evidence` | 稳定 |
| `release_readiness.py` | `2026-10-21-v3-candidate-bound-approvals` | 稳定 |
| `route_request.py` | `2026-06-30-v1-knowledge-map-router` | 稳定 |
| `run_manifest.py` | `2026-07-15-v1-run-manifest-lineage` | 稳定 |
| `run_selected_tests.py` | `2026-09-16-v3.1-regression-lifecycle-evidence` | 稳定 |
| `select_tests.py` | `2026-09-20-v2.7-mysql-load-request-routing` | 稳定 |
| `smoke_installed_release.py` | `2026-09-11-v6-jdk17-auto-detection` | 稳定 |
| `spec_change.py` | `2026-07-22-v1.2-task-bound-requirements` | 稳定 |
| `test_runtime_preflight.py` | `2026-10-14-v1.4-topology-dependencies` | 稳定 |
| `validate_artifact_contract.py` | `2026-11-02-v3.9-investigation-actions` | 稳定 |
| `validate_knowledge_map.py` | `2026-10-13-v3.5-exact-baseline-overlays` | 稳定 |
| `validate_localization_debt.py` | `2026-09-10-v1-localization-debt-budget` | 稳定 |
| `validate_release_bundle.py` | `2026-10-19-v9-read-only-context-bundle` | 稳定 |
| `validate_release_state.py` | `2026-10-21-v2-current-document-inventory` | 稳定 |
| `validate_script_versions.py` | `2026-09-09-v1-complete-script-inventory` | 稳定 |
| `validate_skill_product.py` | `2026-09-10-v3.1-progressive-disclosure-contract` | 稳定 |
| `validate_team_trial.py` | `2026-10-21-v2-exact-roles-and-scenarios` | 稳定 |
| `workflow_smoke_test.py` | `2026-07-15-v1.2-run-lineage-validation` | 稳定 |

## 支持的回归命令

公开 Skill 应使用调用方工作区包装器。直接使用 Makefile 时，仓库变量是 `CIRRODATA_REPO`：

```bash
make collect-regression-evidence-dry-run CIRRODATA_REPO=/path/to/doris
make collect-regression-evidence CIRRODATA_REPO=/path/to/doris REGRESSION_MAX_CANDIDATES=5
make cirrodata-regression-evidence-flow CIRRODATA_REPO=/path/to/doris \\
  BASE_REF=origin/branch-3.1 QUERY="issue summary"
```

直接运行 Groovy regression framework 是主 evidence 路径；SQL 抽取仅用于后备和调试。
