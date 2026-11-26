# CirroData Skill Makefile
#
# Place this file at the project root:
#   cirrodata-skills/Makefile
#
# Directory layout expected:
#   cirrodata-skills/
#   ├── knowledge-map/          # versioned knowledge assets
#   ├── scripts/                # versioned executable scripts only
#   ├── examples/               # versioned golden cases / reviewed case cards
#   ├── .generated/             # generated repo/test indexes, ignored by Git
#   └── .skill-runs/            # local runtime outputs, ignored by Git
#
# Team usage:
#   make validate CIRRODATA_REPO=/path/to/repo
#   make cirrodata-route QUERY="修复 Nereids 下 count distinct 查询结果错误"
#   make cirrodata-pr-check CIRRODATA_REPO=/path/to/repo QUERY="修复 Nereids 下 count distinct 查询结果错误"
#   make repo-index CIRRODATA_REPO=/path/to/repo
#   make select-tests-from-diff CIRRODATA_REPO=/path/to/repo QUERY="修复 Nereids 下 count distinct 查询结果错误"
#
# Output policy:
#   Runtime reports are written to .skill-runs/ by default.
#   Do not write generated reports into scripts/.

PYTHON ?= python3
CIRRODATA_REPO ?= $(shell pwd)/../cirrodata
BASE_REF ?= origin/branch-3.1
TARGET_BRANCH ?=
KNOWLEDGE_MAP_DIR ?= ./knowledge-map
ifeq ($(origin RUN_ID), undefined)
RUN_ID := $(shell date -u +%Y%m%dT%H%M%SZ)-$(shell $(PYTHON) -c "import uuid; print(uuid.uuid4().hex[:8])")
endif
RUNS_ROOT ?= ./.skill-runs/runs
CIRRODATA_WORKSPACE ?=
REQUIRE_REPAIR_BOOTSTRAP ?= 0
ifeq ($(origin RUN_DIR), undefined)
RUN_DIR := $(RUNS_ROOT)/$(RUN_ID)
else ifeq ($(origin RUN_DIR), environment)
RUN_DIR := $(RUNS_ROOT)/$(RUN_ID)
endif
WORKFLOW_NAME ?= ad_hoc
RUN_MANIFEST ?= $(RUN_DIR)/run-manifest.json
ARTIFACT_INVENTORY ?= $(RUN_DIR)/artifact-inventory.json
export RUN_ID RUNS_ROOT RUN_DIR WORKFLOW_NAME
INDEX_DIR ?= ./.generated/repo-index
FORMAT ?= markdown
QUERY ?=
TASK_TYPE ?=
STRICT ?= 0
TEST_REPORT ?= $(TEST_RUN_DIR)/test-execution-report.md
PR_DESCRIPTION ?=
REVIEW_COMMENTS ?=
CHANGED_FILES ?=
DIFF_FILE ?=
TITLE ?= CirroData development case
SOURCE_TYPE ?= other
CASE_ID ?= cirrodata-case-card
MAX_COMMITS ?= 2000
MIN_SUPPORT ?= 2
HISTORY_SINCE ?=

VALIDATION_REPORT ?= $(RUN_DIR)/validation-report.md
ROUTE_REPORT ?= $(RUN_DIR)/route-report.md
PR_CHECK_REPORT ?= $(RUN_DIR)/pr-check-report.md
PR_CHECK_JSON ?= $(RUN_DIR)/pr-check-report.json
CASE_CARD_OUTPUT ?= $(RUN_DIR)/case-card.yaml
CASE_CARD_MD ?= $(RUN_DIR)/case-card.md
CASE_CARD_JSON ?= $(RUN_DIR)/case-card.json
CASE_CARD_FORMAT ?=
SELECTED_TESTS_REPORT ?= $(RUN_DIR)/selected-tests.md
SELECTED_TESTS_JSON ?= $(RUN_DIR)/selected-tests.json
TEST_RUN_DIR ?= $(RUN_DIR)/test-runs
TEST_TIERS ?= fast
TEST_TIMEOUT_SEC ?= 1200
TEST_MAX_TESTS ?= 3
TEST_ENV_FILE ?= $(RUN_DIR)/test-env.sh
TEST_EXECUTION_REPORT ?= $(TEST_RUN_DIR)/test-execution-report.json
ISSUE_REPRODUCTION_BEFORE ?=
ISSUE_REPRODUCTION_AFTER ?=
ISSUE_REPRODUCTION_ARGS = $(if $(ISSUE_REPRODUCTION_BEFORE),--reproduction-before "$(ISSUE_REPRODUCTION_BEFORE)",) $(if $(ISSUE_REPRODUCTION_AFTER),--reproduction-after "$(ISSUE_REPRODUCTION_AFTER)",)
CHANGED_FILES_OUTPUT ?= $(RUN_DIR)/changed-files.txt
HISTORY_SUMMARY ?= $(INDEX_DIR)/history-summary.json
HISTORY_REPORT ?= $(INDEX_DIR)/history-test-map-report.md
PATCH_PLAN_JSON ?= $(RUN_DIR)/patch-plan.json
PATCH_PLAN_MD ?= $(RUN_DIR)/patch-plan.md
EVIDENCE_FILE ?= $(RUN_DIR)/evidence.yaml
EVIDENCE_CANDIDATES_DIR ?= $(RUN_DIR)/evidence-candidates
REGRESSION_EVIDENCE_REPORT ?= $(EVIDENCE_CANDIDATES_DIR)/regression-batch-execution-report.md
REGRESSION_EVIDENCE_JSON ?= $(EVIDENCE_CANDIDATES_DIR)/regression-batch-execution-report.json
# Post-patch regression evidence must not overwrite imported/source evidence.yaml.
# evidence.yaml is the patch-gate input; post-patch-evidence.yaml is validation output.
POST_PATCH_EVIDENCE_FILE ?= $(RUN_DIR)/post-patch-evidence.yaml
POST_PATCH_EVIDENCE_CANDIDATES_DIR ?= $(RUN_DIR)/post-patch-evidence-candidates
POST_PATCH_REGRESSION_EVIDENCE_REPORT ?= $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)/regression-batch-execution-report.md
POST_PATCH_REGRESSION_EVIDENCE_JSON ?= $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)/regression-batch-execution-report.json
CASE_CARD_REGRESSION_JSON ?= $(if $(wildcard $(POST_PATCH_REGRESSION_EVIDENCE_JSON)),$(POST_PATCH_REGRESSION_EVIDENCE_JSON),$(REGRESSION_EVIDENCE_JSON))
REGRESSION_MAX_CANDIDATES ?= 5
REGRESSION_TIMEOUT_SEC ?= 1800
REGRESSION_RUNNER_CMD ?= bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
REGRESSION_EVIDENCE_ARGS ?=
# Optional newline-separated .groovy candidates file for targeted regression validation.
# Use this for real issue/post-patch validation when context-pack cannot infer precise suites.
REGRESSION_CANDIDATES_FILE ?=
REGRESSION_CANDIDATES_ARG = $(if $(REGRESSION_CANDIDATES_FILE),--candidates-file $(REGRESSION_CANDIDATES_FILE),)
CONTEXT_PACK_DIR ?= $(RUN_DIR)/context-pack
CONTEXT_PACK_JSON ?= $(CONTEXT_PACK_DIR)/context-pack.json
CONTEXT_PACK_MD ?= $(CONTEXT_PACK_DIR)/context-pack.md
CONTEXT_MAX_FILES ?= 11
CONTEXT_MAX_TOTAL_BYTES ?= 262144
CONTEXT_SNIPPET_LINES ?= 36
CONTEXT_MAX_PRODUCTION_FILES ?= 12
INVESTIGATION_NOTE_MD ?= $(RUN_DIR)/investigation-note.md
INVESTIGATION_PLAN_JSON ?= $(RUN_DIR)/investigation-plan.json
EVIDENCE_TODO ?= $(RUN_DIR)/evidence.todo.yaml

# External issue / CI evidence import.
# These are optional individually, but import-issue-evidence requires at least one
# evidence input file or URL to be provided.
ISSUE_EVIDENCE ?=
CI_LOG ?=
REPRO_SQL ?=
EXPECTED_RESULT ?=
ACTUAL_RESULT ?=
EXPLAIN_ON ?=
EXPLAIN_OFF ?=
ISSUE_URL ?=
CI_URL ?=
EVIDENCE_SOURCE ?= issue_or_ci
EVIDENCE_CONFIDENCE ?= medium
EVIDENCE_NOTE ?=
IMPORTED_EVIDENCE_REPORT ?= $(RUN_DIR)/imported-issue-evidence.md
IMPORT_EVIDENCE_ARGS ?=

# OpenSpec-style change artifacts.
SPEC_CHANGE_DIR ?= $(RUN_DIR)/spec-change
SPEC_CHANGE_JSON ?= $(SPEC_CHANGE_DIR)/spec-change.json
SPEC_CHANGE_ID ?=
SPEC_CHANGE_TITLE ?=

# Controlled patch manifest artifacts. apply-patch-plan does not modify source code.
PATCH_APPLY_DIR ?= $(RUN_DIR)/patch-apply
PATCH_APPLY_PLAN_MD ?= $(PATCH_APPLY_DIR)/patch-apply-plan.md
PATCH_EDIT_MANIFEST ?= $(PATCH_APPLY_DIR)/patch-edit-manifest.json
APPLY_PATCH_ARGS ?=
LOCALIZATION_GROUP ?=
REGRESSION_TEST_ACTION ?= auto
REGRESSION_TEST_PATH ?=
REGRESSION_NOT_REQUIRED_REASON ?=
REGRESSION_WAIVER_REVIEWER ?=
REGRESSION_WAIVER_REVIEWED_AT ?=
REGRESSION_GOLDEN_OUTPUT ?=
PATCH_INPUT ?=
PATCH_EXECUTION_DIR ?= $(RUN_DIR)/patch-execution
PATCH_EXECUTION_REPORT ?= $(PATCH_EXECUTION_DIR)/patch-execution-report.json
PATCH_EXECUTOR_APPROVAL_TOKEN ?=
PATCH_EXECUTOR_ARGS ?=
PATCH_VERIFICATION_DIR ?= $(RUN_DIR)/patch-verification
PATCH_VERIFICATION_REPORT ?= $(PATCH_VERIFICATION_DIR)/patch-verification-report.json
PATCH_VERIFIER_ARGS ?=
REPOSITORY_DRIFT_DECLARATION ?=
PATCH_PROPOSAL_INPUT ?=
PATCH_PROPOSAL_DIR ?= $(RUN_DIR)/patch-proposal
PATCH_PROPOSAL_JSON ?= $(PATCH_PROPOSAL_DIR)/patch-proposal.json
PATCH_PROPOSAL_ARGS ?=
CANDIDATE_QUALITY_DIR ?= $(RUN_DIR)/candidate-quality
CANDIDATE_QUALITY_REPORT ?= $(CANDIDATE_QUALITY_DIR)/candidate-quality-report.json
CANDIDATE_QUALITY_ARGS ?=
CANDIDATE_DIR ?= $(RUN_DIR)/candidate
CANDIDATE_PATCH ?= $(CANDIDATE_DIR)/candidate.patch
CANDIDATE_PROPOSAL_INPUT ?= $(CANDIDATE_DIR)/patch-proposal-input.json
CANDIDATE_CYCLE_ACTION ?= status
CANDIDATE_CYCLE_ARGS ?=
TEST_RUNTIME_DIR ?= $(RUN_DIR)/test-runtime
TEST_RUNTIME_REPORT ?= $(TEST_RUNTIME_DIR)/test-runtime-preflight.json
TEST_RUNTIME_ARGS ?=
REGRESSION_FRAMEWORK_JAR ?=
RUNTIME_ROOT ?=
BUILD_FE_ARTIFACT ?=
DEPLOYED_FE_ARTIFACT ?=
BUILD_FE_COMMON_ARTIFACT ?=
DEPLOYED_FE_COMMON_ARTIFACT ?=
BUILD_BE_ARTIFACT ?=
DEPLOYED_BE_ARTIFACT ?=
SOURCE_COMMIT ?=
DEPLOYED_SOURCE_COMMIT ?=
DEPLOYED_FE_VERSION ?=
DEPLOYED_BE_VERSION ?=
FE_START_TIME ?=
BE_START_TIME ?=
REQUIRE_DEPLOYMENT_PROVENANCE ?=
COMMIT_PLAN_DIR ?= $(RUN_DIR)/commit-plan
COMMIT_PLAN_REPORT ?= $(COMMIT_PLAN_DIR)/commit-plan.json
COMMIT_MESSAGE ?=
COMMIT_APPROVAL_TOKEN ?=
COMMIT_PLANNER_ARGS ?=
DELIVERY_STATUS_DIR ?= $(RUN_DIR)/delivery-status
DELIVERY_STATUS_REPORT ?= $(DELIVERY_STATUS_DIR)/delivery-status.json
DELIVERY_STATE ?= committed_local
DELIVERY_REMOTE_URL ?=
DELIVERY_REMOTE_REF ?=
DELIVERY_PULL_REQUEST_URL ?=
DELIVERY_STATUS_ARGS ?=

# Patch planner phase. Use pre_patch for initial patch planning and post_patch after source edits.
PATCH_PHASE ?= pre_patch

# Failure log analysis. Normal workflow should write logs under $(RUN_DIR);
# manual inputs are fallback/debug only.
LOG_DIR ?= $(RUN_DIR)/logs
COMMAND_LOG_DIR ?= $(LOG_DIR)/commands
FAILURE_ANALYSIS_MD ?= $(RUN_DIR)/failure-analysis.md
FAILURE_ANALYSIS_JSON ?= $(RUN_DIR)/failure-analysis.json
AGENT_PATCH_LOOP_DIR ?= $(RUN_DIR)/agent-patch-loop
AGENT_LOOP_STATE_JSON ?= $(AGENT_PATCH_LOOP_DIR)/loop-state.json
AGENT_PATCH_LOOP_ARGS ?=

# Workflow release freeze artifacts.
RELEASE_ID ?= $(shell date +%Y-%m-%d-workflow-v0.1)
RELEASES_DIR ?= $(RUN_DIR)/releases
RELEASE_DIR ?= $(RELEASES_DIR)/$(RELEASE_ID)
WORKFLOW_ACCEPTANCE_MD ?= $(RELEASE_DIR)/workflow-acceptance.md
WORKFLOW_RELEASE_TGZ ?= $(RELEASES_DIR)/$(RELEASE_ID).tar.gz
FREEZE_WORKFLOW_ARGS ?=

# Workflow smoke test artifacts. This validates control-plane reports without running Doris tests.
WORKFLOW_SMOKE_REPORT_MD ?= $(RUN_DIR)/workflow-smoke-test.md
WORKFLOW_SMOKE_REPORT_JSON ?= $(RUN_DIR)/workflow-smoke-test.json
WORKFLOW_SMOKE_ARGS ?=
WORKFLOW_LINEAGE_ARGS ?= --require-lineage
# Prefer post-patch regression evidence for post-patch checks; fall back to normal evidence-candidates.
FAILURE_EVIDENCE_DIR ?= $(if $(wildcard $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)),$(POST_PATCH_EVIDENCE_CANDIDATES_DIR),$(EVIDENCE_CANDIDATES_DIR))
COMPILE_LOG ?=
REGRESSION_LOG ?=
EXTRA_LOG ?=
FAILURE_ANALYZER_ARGS ?=
ARTIFACT_PROFILE ?= core
RELEASE_DIST_DIR ?= ./dist
RELEASE_SMOKE_DIR ?= /tmp/cirrodata-skills-release-smoke
RELEASE_VERSION ?= $(shell tr -d '[:space:]' < VERSION)
RELEASE_WHEEL ?= $(RELEASE_DIST_DIR)/cirrodata_skills-$(RELEASE_VERSION)-py3-none-any.whl
RELEASE_MANIFEST ?= $(RELEASE_DIST_DIR)/release-manifest.json
RELEASE_ARCHIVE ?= $(RELEASE_DIST_DIR)/cirrodata-skills-$(RELEASE_VERSION)-release.tar.gz
RELEASE_CHECKSUMS ?= $(RELEASE_DIST_DIR)/release-checksums.txt
RELEASE_READINESS ?= $(RELEASE_DIST_DIR)/release-readiness.json
TEAM_TRIAL_PLAN ?= release/team-trial-plan.yaml
RELEASE_READINESS_ARGS ?=
TEAM_TRIAL_REPORT ?= $(RELEASE_DIST_DIR)/team-trial-report.json
# Build with the caller's normal Python rather than the test virtualenv. A test
# environment may intentionally omit setuptools even when it can run the suite.
RELEASE_BUILD_PYTHON ?= python3
LOCALIZATION_EVAL_DATASET ?= evaluation/baselines/0.5.1/dataset.yaml
LOCALIZATION_EVAL_PREDICTIONS ?= evaluation/baselines/0.5.1/predictions
LOCALIZATION_EVAL_LABELS ?= evaluation/datasets/regression-v1/labels
LOCALIZATION_EVAL_REPORT ?= .generated/evaluation/localization-baseline-0.5.1.json
LOCALIZATION_CURRENT_DATASET ?= evaluation/datasets/regression-v1/dataset.yaml
LOCALIZATION_NON_REGRESSION_BASELINE ?= evaluation/baselines/0.10.0/localization-non-regression-baseline.json
LOCALIZATION_CURRENT_PREDICTIONS ?= .generated/evaluation/current-predictions
LOCALIZATION_CURRENT_REPORT ?= .generated/evaluation/localization-current.json
LOCALIZATION_COMPARISON_REPORT ?= .generated/evaluation/localization-non-regression.json
LOCALIZATION_REPLAY_REPO ?=
LOCALIZATION_REPLAY_WORKSPACE ?= /tmp/cirrodata-localization-replay
LOCALIZATION_REPLAY_REPORT ?= .generated/evaluation/localization-repository-replay.json
LOCALIZATION_REPLAY_EVALUATION ?= .generated/evaluation/localization-repository-current.json
LOCALIZATION_TARGET_BRANCH ?= branch-3.1

.PHONY: help prepare-run-dir prepare-index-dir check-repair-cycle-bootstrap init-run snapshot-run verify-run validate-artifacts validate-artifacts-strict validate-skills validate-script-versions validate-release-state validate-localization-debt build-release release-manifest validate-release release-smoke-test release-check release-archive validate-release-archive validate-team-trial team-trial-gate release-package release-readiness evaluate-localization-baseline evaluate-localization-current evaluate-localization-non-regression evaluate-localization-repository collect-changed-files test validate validate-strict validate-no-repo \
	cirrodata-route cirrodata-pr-check cirrodata-pr-check-files cirrodata-pr-check-diff \
	cirrodata-case-card cirrodata-case-card-full repo-index repo-index-ast history-index select-tests select-tests-from-diff \
	select-tests-json test-env run-selected-tests run-selected-tests-dry-run \
	cirrodata-patch-plan cirrodata-context-pack investigation-note cirrodata-investigation-flow \
	cirrodata-investigation-flow-dry-run cirrodata-regression-evidence-flow \
	cirrodata-post-patch-check cirrodata-post-patch-check-dry-run \
	import-issue-evidence check-issue-evidence-inputs spec-change check-spec-change-inputs \
	apply-patch-plan check-apply-patch-inputs candidate-patch-prepare candidate-patch-finalize candidate-cycle candidate-cycle-prepare candidate-cycle-finalize candidate-cycle-repair candidate-cycle-status patch-proposal candidate-quality-gate test-runtime-preflight patch-executor-preflight patch-executor-apply check-patch-executor-inputs patch-verifier patch-executor-verify-flow commit-plan-preflight commit-plan-execute delivery-status cirrodata-patch-ready-flow \
	collect-regression-evidence collect-regression-evidence-dry-run collect-post-patch-regression-evidence collect-post-patch-regression-evidence-dry-run \
	failure-log-analyzer failure-log-analyzer-strict agent-patch-loop generate-failure-fixtures clean-failure-analysis \
	clean-reports clean-evidence clean-context clean-spec-change clean-patch-apply clean-patch-execution clean-test-runs clean-runtime clean-index clean-generated clean-all-generated show-reports freeze-workflow-release workflow-smoke-test workflow-smoke-test-strict verify-tools

help:
	@echo "CirroData Skill commands"
	@echo ""
	@echo "Run ID: $(RUN_ID)"
	@echo "Runtime output directory: $(RUN_DIR)"
	@echo "Use RUN_ID=<existing-id> to continue or inspect an existing workflow run."
	@echo ""
	@echo "Run lineage:"
	@echo "  make init-run CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1 WORKFLOW_NAME=investigation QUERY='...'"
	@echo "  make snapshot-run RUN_ID=<run-id>"
	@echo "  make verify-run RUN_ID=<run-id>"
	@echo "  make validate-artifacts RUN_ID=<run-id>"
	@echo "  make validate-artifacts-strict RUN_ID=<run-id> ARTIFACT_PROFILE=patch-ready"
	@echo ""
	@echo "Validation:"
	@echo "  make test"
	@echo "  make validate CIRRODATA_REPO=/path/to/repo"
	@echo "  make validate-strict CIRRODATA_REPO=/path/to/repo"
	@echo "  make validate-no-repo"
	@echo "  make validate-skills"
	@echo "  make build-release"
	@echo "  make release-manifest"
	@echo "  make validate-release"
	@echo "  make release-smoke-test"
	@echo "  make release-check"
	@echo "  make release-package"
	@echo "  make validate-team-trial"
	@echo "  make team-trial-gate TEAM_TRIAL_PLAN=/path/to/completed-plan.yaml"
	@echo "  make release-readiness TEAM_TRIAL_PLAN=/path/to/completed-plan.yaml"
	@echo "  make evaluate-localization-baseline  # source checkout only; labels are never bundled"
	@echo "  make evaluate-localization-non-regression  # regenerate with current rules and compare"
	@echo "  make evaluate-clue-impact                 # source-only controlled four-clue comparison"
	@echo "  make evaluate-localization-repository LOCALIZATION_REPLAY_REPO=/clean/frozen/doris"
	@echo ""
	@echo "Routing:"
	@echo "  make cirrodata-route QUERY=\"修复 Nereids 下 count distinct 查询结果错误\""
	@echo ""
	@echo "PR check:"
	@echo "  make cirrodata-pr-check CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1 QUERY=\"...\""
	@echo "    Includes $(TEST_EXECUTION_REPORT) when present."
	@echo "  make cirrodata-pr-check-files CHANGED_FILES=/tmp/changed-files.txt QUERY=\"...\""
	@echo "  make cirrodata-pr-check-diff DIFF_FILE=/tmp/patch.diff QUERY=\"...\""
	@echo ""
	@echo "Case card:"
	@echo "  make cirrodata-case-card QUERY=\"...\" TITLE=\"Fix xxx\" SOURCE_TYPE=bugfix CASE_ID=fix-xxx"
	@echo ""
	@echo "Repo index and test selection:"
	@echo "  make repo-index CIRRODATA_REPO=/path/to/repo"
	@echo "  make repo-index-ast CIRRODATA_REPO=/path/to/repo"
	@echo "  make history-index CIRRODATA_REPO=/path/to/repo MAX_COMMITS=2000 MIN_SUPPORT=2"
	@echo "  make select-tests QUERY=\"修复 Nereids 下 count distinct 查询结果错误\""
	@echo "  make select-tests-from-diff CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1 QUERY=\"...\""
	@echo "  make select-tests-json QUERY=\"...\""
	@echo ""
	@echo "Test execution:"
	@echo "  make test-env  # auto-detects JAVA_HOME on macOS when possible"
	@echo "  make run-selected-tests-dry-run CIRRODATA_REPO=/path/to/repo TEST_TIERS=fast"
	@echo "  make run-selected-tests CIRRODATA_REPO=/path/to/repo TEST_TIERS=fast TEST_MAX_TESTS=1"
	@echo ""
	@echo "Regression evidence:"
	@echo "  make collect-regression-evidence-dry-run CIRRODATA_REPO=/path/to/repo"
	@echo "  make collect-regression-evidence CIRRODATA_REPO=/path/to/repo REGRESSION_MAX_CANDIDATES=5"
	@echo "  make collect-regression-evidence CIRRODATA_REPO=/path/to/repo REGRESSION_CANDIDATES_FILE=.skill-runs/manual-evidence/regression-candidates.txt"
	@echo "    Default runner: $(REGRESSION_RUNNER_CMD)"
	@echo "  make cirrodata-regression-evidence-flow CIRRODATA_REPO=/path/to/repo QUERY='...'"
	@echo ""
	@echo "Workflows:"
	@echo "  make cirrodata-investigation-flow-dry-run CIRRODATA_REPO=/path/to/repo QUERY='...'"
	@echo "  make cirrodata-investigation-flow CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1 QUERY='...'"
	@echo "  make cirrodata-post-patch-check-dry-run CIRRODATA_REPO=/path/to/repo QUERY='...'"
	@echo "  make cirrodata-post-patch-check CIRRODATA_REPO=/path/to/repo QUERY='...'"
	@echo "  make cirrodata-patch-ready-flow CIRRODATA_REPO=/path/to/repo QUERY='...' ISSUE_EVIDENCE=issue.md"
	@echo ""
	@echo "Workflow release freeze:"
	@echo "  make freeze-workflow-release RELEASE_ID=2026-07-14-workflow-v0.1 QUERY='...'"
	@echo "    Writes $(WORKFLOW_ACCEPTANCE_MD) and $(WORKFLOW_RELEASE_TGZ)"
	@echo "  make workflow-smoke-test CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1"
	@echo "    Writes $(WORKFLOW_SMOKE_REPORT_MD) and $(WORKFLOW_SMOKE_REPORT_JSON)"
	@echo ""
	@echo "Issue evidence / spec / patch manifest:"
	@echo "  make import-issue-evidence ISSUE_EVIDENCE=issue.md REPRO_SQL=repro.sql EXPECTED_RESULT=expected.txt ACTUAL_RESULT=actual.txt"
	@echo "  make spec-change QUERY='...'"
	@echo "  make apply-patch-plan"
	@echo "  make candidate-patch-prepare RUN_ID=<run-id> CIRRODATA_REPO=/path/to/doris"
	@echo "  make candidate-patch-finalize RUN_ID=<run-id> CIRRODATA_REPO=/path/to/doris"
	@echo "  make candidate-cycle CANDIDATE_CYCLE_ACTION=prepare|finalize|repair|status RUN_ID=<run-id> CIRRODATA_REPO=/path/to/doris"
	@echo "  make candidate-quality-gate RUN_ID=<run-id> CIRRODATA_REPO=/path/to/doris"
	@echo "  make patch-executor-preflight PATCH_INPUT=/path/to/change.patch RUN_ID=<run-id>"
	@echo "  make patch-executor-apply PATCH_INPUT=/path/to/change.patch RUN_ID=<run-id> PATCH_EXECUTOR_APPROVAL_TOKEN=<token>"
	@echo "  make patch-executor-verify-flow RUN_ID=<run-id> CIRRODATA_REPO=/path/to/applied/worktree INDEX_DIR=/path/to/index"
	@echo "  make patch-proposal RUN_ID=<run-id> PATCH_INPUT=/path/to/patch PATCH_PROPOSAL_INPUT=/path/to/draft.json"
	@echo "  make test-runtime-preflight RUN_ID=<run-id> CIRRODATA_REPO=/path/to/worktree"
	@echo "  make commit-plan-preflight RUN_ID=<run-id> CIRRODATA_REPO=/path/to/worktree COMMIT_MESSAGE='...'"
	@echo "  make commit-plan-execute RUN_ID=<run-id> CIRRODATA_REPO=/path/to/worktree COMMIT_APPROVAL_TOKEN=<token>"
	@echo "  make delivery-status RUN_ID=<run-id> CIRRODATA_REPO=/path/to/worktree DELIVERY_STATE=committed_local"
	@echo ""
	@echo "Failure log analysis:"
	@echo "  make failure-log-analyzer          # auto-scan $(RUN_DIR)/logs, current test-runs, and $(FAILURE_EVIDENCE_DIR)"
	@echo "  make failure-log-analyzer-strict   # return non-zero when failures are found"
	@echo "  make generate-failure-fixtures     # create synthetic logs for analyzer smoke test"
	@echo "  make failure-log-analyzer EXTRA_LOG=/path/to/ci-log"
	@echo ""
	@echo "Patch planning and investigation:"
	@echo "  make cirrodata-patch-plan CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1 QUERY='...'"
	@echo "  make cirrodata-context-pack CIRRODATA_REPO=/path/to/repo BASE_REF=origin/branch-3.1"
	@echo "  make investigation-note"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean-reports       # remove report files, keep indexes"
	@echo "  make clean-evidence      # remove evidence artifacts only"
	@echo "  make clean-context       # remove context pack only"
	@echo "  make clean-spec-change   # remove spec-change artifacts only"
	@echo "  make clean-patch-apply   # remove patch manifest artifacts only"
	@echo "  make clean-patch-execution # remove patch execution reports and rollback material"
	@echo "  make clean-failure-analysis # remove failure analysis outputs only"
	@echo "  make clean-test-runs     # remove selected-test execution logs only"
	@echo "  make clean-runtime       # remove $(RUN_DIR)"
	@echo "  make clean-index         # remove $(INDEX_DIR)"
	@echo "  make clean-generated     # remove ./.generated"
	@echo "  make clean-all-generated # remove runtime and generated artifacts"
	@echo ""
	@echo "Reports:"
	@echo "  validation: $(VALIDATION_REPORT)"
	@echo "  route:      $(ROUTE_REPORT)"
	@echo "  pr-check:   $(PR_CHECK_REPORT)"
	@echo "  case-card:  $(CASE_CARD_OUTPUT)"
	@echo "  case-card-md: $(CASE_CARD_MD)"
	@echo "  tests:      $(SELECTED_TESTS_REPORT)"
	@echo "  tests-json: $(SELECTED_TESTS_JSON)"
	@echo "  test-run:   $(TEST_EXECUTION_REPORT)"
	@echo "  patch-plan: $(PATCH_PLAN_MD)"
	@echo "  context:    $(CONTEXT_PACK_MD)"
	@echo "  invest:     $(INVESTIGATION_NOTE_MD)"
	@echo "  evidence:   $(EVIDENCE_FILE)"
	@echo "  post-patch evidence: $(POST_PATCH_EVIDENCE_FILE)"
	@echo "  regression evidence: $(REGRESSION_EVIDENCE_REPORT)"
	@echo "  evidence-todo: $(EVIDENCE_TODO)"
	@echo "  imported evidence: $(IMPORTED_EVIDENCE_REPORT)"
	@echo "  spec-change: $(SPEC_CHANGE_DIR)"
	@echo "  patch-apply: $(PATCH_APPLY_DIR)"
	@echo "  patch-execution: $(PATCH_EXECUTION_REPORT)"
	@echo "  failure analysis: $(FAILURE_ANALYSIS_MD)"
	@echo "  failure analysis JSON: $(FAILURE_ANALYSIS_JSON)"
	@echo "  repo-index: $(INDEX_DIR)"
	@echo "  history:    $(HISTORY_REPORT)"
	@echo ""
	@echo "Direct script equivalent:"
	@echo "  $(PYTHON) scripts/pr_check.py --repo-dir /path/to/repo --query \"...\""

prepare-run-dir:
	@mkdir -p $(RUN_DIR)

prepare-index-dir:
	@mkdir -p $(INDEX_DIR)

check-repair-cycle-bootstrap:
	@if [ "$(REQUIRE_REPAIR_BOOTSTRAP)" = "1" ]; then \
		if [ -z "$(CIRRODATA_WORKSPACE)" ]; then \
			echo "ERROR: CIRRODATA_WORKSPACE is required for the public repair cycle"; \
			exit 2; \
		fi; \
		$(PYTHON) -m cirrodata_skills.cli bootstrap-check \
			--workspace "$(CIRRODATA_WORKSPACE)" \
			--run-id "$(RUN_ID)" \
			--repo "$(CIRRODATA_REPO)" \
			--base-ref "$(BASE_REF)"; \
	fi

validate-skills:
	$(PYTHON) scripts/validate_skill_product.py --root $(CURDIR)

validate-script-versions:
	$(PYTHON) scripts/validate_script_versions.py --root $(CURDIR)

validate-release-state:
	$(PYTHON) scripts/validate_release_state.py --root $(CURDIR)

validate-localization-debt:
	$(PYTHON) scripts/validate_localization_debt.py --root $(CURDIR)

build-release:
	@mkdir -p $(RELEASE_DIST_DIR)
	$(RELEASE_BUILD_PYTHON) -m pip wheel --no-deps --wheel-dir $(RELEASE_DIST_DIR) .

release-manifest: build-release
	@test -f "$(RELEASE_WHEEL)" || (echo "ERROR: release wheel is missing: $(RELEASE_WHEEL)" && exit 2)
	$(PYTHON) scripts/build_release_manifest.py --wheel $(RELEASE_WHEEL) --output $(RELEASE_MANIFEST)

validate-release: release-manifest
	@test -f "$(RELEASE_WHEEL)" || (echo "ERROR: release wheel is missing: $(RELEASE_WHEEL)" && exit 2)
	@test -f "$(RELEASE_MANIFEST)" || (echo "ERROR: release manifest is missing: $(RELEASE_MANIFEST)" && exit 2)
	$(PYTHON) scripts/validate_release_bundle.py --wheel $(RELEASE_WHEEL) --manifest $(RELEASE_MANIFEST)

release-smoke-test: validate-release
	@test -f "$(RELEASE_WHEEL)" || (echo "ERROR: release wheel is missing: $(RELEASE_WHEEL)" && exit 2)
	$(PYTHON) scripts/smoke_installed_release.py --wheel $(RELEASE_WHEEL) --work-dir $(RELEASE_SMOKE_DIR) --python $(PYTHON) --force

release-check: validate-skills validate-script-versions validate-localization-debt test release-smoke-test

release-archive: validate-release
	$(PYTHON) scripts/release_archive.py build --wheel $(RELEASE_WHEEL) --manifest $(RELEASE_MANIFEST) --archive $(RELEASE_ARCHIVE) --checksums $(RELEASE_CHECKSUMS) --root $(CURDIR)

validate-release-archive: release-archive
	$(PYTHON) scripts/release_archive.py validate --wheel $(RELEASE_WHEEL) --manifest $(RELEASE_MANIFEST) --archive $(RELEASE_ARCHIVE) --checksums $(RELEASE_CHECKSUMS) --root $(CURDIR)

validate-team-trial:
	$(PYTHON) scripts/validate_team_trial.py --plan $(TEAM_TRIAL_PLAN) --json-output $(TEAM_TRIAL_REPORT)

team-trial-gate:
	$(PYTHON) scripts/validate_team_trial.py --plan $(TEAM_TRIAL_PLAN) --require-passed --json-output $(TEAM_TRIAL_REPORT)

release-package: release-check validate-release-archive

# Detached acceptance signs existing bytes. Rebuilding here would change the signed object.
ifeq ($(strip $(RELEASE_READINESS_ARGS)),)
release-readiness: release-package
endif
release-readiness:
	$(PYTHON) scripts/release_readiness.py --root $(CURDIR) --wheel $(RELEASE_WHEEL) --manifest $(RELEASE_MANIFEST) --archive $(RELEASE_ARCHIVE) --checksums $(RELEASE_CHECKSUMS) --team-trial-plan $(TEAM_TRIAL_PLAN) --team-trial-report $(TEAM_TRIAL_REPORT) --output $(RELEASE_READINESS) $(RELEASE_READINESS_ARGS)

init-run: prepare-run-dir
	$(PYTHON) scripts/run_manifest.py init \
		--run-dir $(RUN_DIR) \
		--manifest $(RUN_MANIFEST) \
		--run-id "$(RUN_ID)" \
		--workflow "$(WORKFLOW_NAME)" \
		--query "$(QUERY)" \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)"

snapshot-run: prepare-run-dir
	$(PYTHON) scripts/run_manifest.py snapshot \
		--run-dir $(RUN_DIR) \
		--manifest $(RUN_MANIFEST) \
		--inventory $(ARTIFACT_INVENTORY)

verify-run: prepare-run-dir
	$(PYTHON) scripts/run_manifest.py verify \
		--run-dir $(RUN_DIR) \
		--manifest $(RUN_MANIFEST) \
		--inventory $(ARTIFACT_INVENTORY) \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)"

validate-artifacts: prepare-run-dir
	$(PYTHON) scripts/validate_artifact_contract.py \
		--schema-dir schemas \
		--run-dir $(RUN_DIR)

validate-artifacts-strict: prepare-run-dir
	$(PYTHON) scripts/validate_artifact_contract.py \
		--schema-dir schemas \
		--run-dir $(RUN_DIR) \
		--strict \
		--profile $(ARTIFACT_PROFILE)

collect-changed-files: prepare-run-dir
	$(PYTHON) scripts/run_manifest.py changed-files \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)" \
		--output $(CHANGED_FILES_OUTPUT)

test:
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py' -v

.PHONY: evaluate-index-ranking evaluate-clue-impact
INDEX_RANKING_REPORT ?= $(if $(CIRRODATA_WORKSPACE),$(CIRRODATA_WORKSPACE)/evaluation/index-ranking-current.json,.generated/evaluation/index-ranking-current.json)
evaluate-index-ranking:
	$(PYTHON) -m cirrodata_skills.index_evaluation --dataset evaluation/index-ranking-v1/dataset.yaml --output $(INDEX_RANKING_REPORT)

CLUE_IMPACT_REPORT ?= $(if $(CIRRODATA_WORKSPACE),$(CIRRODATA_WORKSPACE)/evaluation/clue-impact-current.json,$(if $(filter command,$(origin RUNS_ROOT)),$(abspath $(RUNS_ROOT)/../evaluation/clue-impact-current.json),.generated/evaluation/clue-impact-current.json))
evaluate-clue-impact:
	@test -f evaluation/clue-impact-v1/evaluate.py || (echo "ERROR: clue comparison requires a source checkout; evaluator labels are not installed" && exit 2)
	$(PYTHON) evaluation/clue-impact-v1/evaluate.py --control-root "$(CURDIR)" --dataset evaluation/clue-impact-v1/dataset.yaml --labels evaluation/clue-impact-v1/labels.yaml --output "$(CLUE_IMPACT_REPORT)"

evaluate-localization-baseline:
	$(PYTHON) scripts/evaluate_localization.py \
		--dataset $(LOCALIZATION_EVAL_DATASET) \
		--predictions-dir $(LOCALIZATION_EVAL_PREDICTIONS) \
		--labels-root $(LOCALIZATION_EVAL_LABELS) \
		--source-root $(CURDIR) \
		--output $(LOCALIZATION_EVAL_REPORT)

evaluate-localization-current:
	$(PYTHON) scripts/generate_localization_predictions.py \
		--dataset $(LOCALIZATION_CURRENT_DATASET) \
		--output-dir $(LOCALIZATION_CURRENT_PREDICTIONS) \
		--root $(CURDIR)
	$(PYTHON) scripts/evaluate_localization.py \
		--dataset $(LOCALIZATION_CURRENT_DATASET) \
		--predictions-dir $(LOCALIZATION_CURRENT_PREDICTIONS) \
		--labels-root $(LOCALIZATION_EVAL_LABELS) \
		--source-root $(CURDIR) \
		--output $(LOCALIZATION_CURRENT_REPORT)

evaluate-localization-non-regression: evaluate-localization-current
	$(PYTHON) scripts/compare_localization_reports.py \
		--baseline $(LOCALIZATION_NON_REGRESSION_BASELINE) \
		--current $(LOCALIZATION_CURRENT_REPORT) \
		--output $(LOCALIZATION_COMPARISON_REPORT)

evaluate-localization-repository:
	@test -n "$(LOCALIZATION_REPLAY_REPO)" || (echo "ERROR: LOCALIZATION_REPLAY_REPO is required" && exit 2)
	$(PYTHON) scripts/replay_localization_cohort.py \
		--dataset $(LOCALIZATION_CURRENT_DATASET) \
		--repo-dir $(LOCALIZATION_REPLAY_REPO) \
		--workspace $(LOCALIZATION_REPLAY_WORKSPACE) \
		--output $(LOCALIZATION_REPLAY_REPORT) \
		--target-branch $(LOCALIZATION_TARGET_BRANCH)
	$(PYTHON) scripts/evaluate_localization.py \
		--dataset $(LOCALIZATION_CURRENT_DATASET) \
		--predictions-dir $(LOCALIZATION_REPLAY_WORKSPACE)/predictions \
		--labels-root $(LOCALIZATION_EVAL_LABELS) \
		--source-root $(LOCALIZATION_REPLAY_WORKSPACE) \
		--output $(LOCALIZATION_REPLAY_EVALUATION)

validate: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(CIRRODATA_REPO) \
		--report $(VALIDATION_REPORT)

validate-strict: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(CIRRODATA_REPO) \
		--report $(VALIDATION_REPORT) \
		--strict

validate-no-repo: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--report $(VALIDATION_REPORT)

cirrodata-route: prepare-run-dir
	$(PYTHON) scripts/route_request.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--query "$(QUERY)" \
		--format $(FORMAT) \
		--output $(ROUTE_REPORT)

cirrodata-pr-check: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(CIRRODATA_REPO) \
		--base-ref $(BASE_REF) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT) \
		--json-output $(PR_CHECK_JSON)

cirrodata-pr-check-files: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--changed-files-file $(CHANGED_FILES) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT) \
		--json-output $(PR_CHECK_JSON)

cirrodata-pr-check-diff: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--diff-file $(DIFF_FILE) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT) \
		--json-output $(PR_CHECK_JSON)

# Generate a patch plan for the next Agent coding step.
# This target does not modify source code. It decides whether patching is allowed,
# what evidence is missing, what context should be read, and which tests should validate the patch.
cirrodata-patch-plan: prepare-run-dir
	$(PYTHON) scripts/patch_planner.py \
		--query "$(QUERY)" \
		$(if $(TASK_TYPE),--task-type $(TASK_TYPE),) \
		--repo-dir $(CIRRODATA_REPO) \
		--base-ref $(BASE_REF) \
		$(if $(TARGET_BRANCH),--target-branch $(TARGET_BRANCH),) \
		$(if $(SCOPE_REVIEW),--scope-review "$(SCOPE_REVIEW)",) \
		--patch-phase $(PATCH_PHASE) \
		--changed-files-file $(CHANGED_FILES_OUTPUT) \
		$(if $(wildcard $(PR_CHECK_REPORT)),--pr-check-report $(PR_CHECK_REPORT),) \
		--selected-tests-file $(SELECTED_TESTS_JSON) \
		--test-execution-report $(TEST_EXECUTION_REPORT) \
		--evidence-file $(EVIDENCE_FILE) \
		--output-json $(PATCH_PLAN_JSON) \
		--output-md $(PATCH_PLAN_MD)


# Build a compact context pack for the next Agent reading step.
# This target does not modify source code. It reads patch-plan.json and repo index,
# then writes context-pack.json/context-pack.md under $(CONTEXT_PACK_DIR).
cirrodata-context-pack: prepare-run-dir
	$(PYTHON) scripts/context_pack.py \
		--patch-plan $(PATCH_PLAN_JSON) \
		--repo-dir $(CIRRODATA_REPO) \
		--index-dir $(INDEX_DIR) \
		--base-ref $(BASE_REF) \
		$(if $(wildcard $(CHANGED_FILES_OUTPUT)),--changed-files-file $(CHANGED_FILES_OUTPUT),) \
		--output-dir $(CONTEXT_PACK_DIR) \
		--max-files $(CONTEXT_MAX_FILES) \
		--max-total-context-bytes $(CONTEXT_MAX_TOTAL_BYTES) \
		--snippet-lines $(CONTEXT_SNIPPET_LINES) \
		--max-production-expansion-files $(CONTEXT_MAX_PRODUCTION_FILES) \
		$(if $(READ_ONLY_CONTEXT_REQUEST),--read-only-context-request "$(READ_ONLY_CONTEXT_REQUEST)",)

# Generate an evidence collection note when patch_plan says investigation_only.
# It writes investigation-note.md, investigation-plan.json, and evidence.todo.yaml.
investigation-note: prepare-run-dir
	$(PYTHON) scripts/investigation_note.py \
		--patch-plan $(PATCH_PLAN_JSON) \
		--context-pack $(CONTEXT_PACK_JSON) \
		--output-md $(INVESTIGATION_NOTE_MD) \
		--output-json $(INVESTIGATION_PLAN_JSON) \
		--output-evidence $(EVIDENCE_TODO)

# Convenience flow for evidence-gated tasks.
# Sequence:
#   patch plan -> context pack -> regression evidence -> patch plan gate refresh -> investigation note.
# This target is intentionally implemented as recursive make calls so cirrodata-patch-plan runs twice:
# once before context generation and once after evidence.yaml is produced.
cirrodata-investigation-flow: WORKFLOW_NAME = investigation
cirrodata-investigation-flow: check-repair-cycle-bootstrap init-run
	$(MAKE) cirrodata-patch-plan
	$(MAKE) repo-index
	$(MAKE) cirrodata-context-pack
	$(MAKE) collect-regression-evidence
	$(MAKE) cirrodata-patch-plan
	$(MAKE) investigation-note
	$(MAKE) validate-artifacts
	$(MAKE) snapshot-run
	@echo "Investigation note:        $(INVESTIGATION_NOTE_MD)"
	@echo "Regression evidence report: $(REGRESSION_EVIDENCE_REPORT)"
	@echo "Evidence file:             $(EVIDENCE_FILE)"
	@echo "Patch plan:                $(PATCH_PLAN_MD)"
	@echo 'Archive: make cirrodata-case-card-full QUERY="$(QUERY)"'

# Dry-run variant of the investigation flow. It verifies regression runner commands
# without writing evidence.yaml from the regression runner.
cirrodata-investigation-flow-dry-run: WORKFLOW_NAME = investigation_dry_run
cirrodata-investigation-flow-dry-run: init-run
	$(MAKE) cirrodata-patch-plan
	$(MAKE) cirrodata-context-pack
	$(MAKE) collect-regression-evidence-dry-run
	$(MAKE) investigation-note
	$(MAKE) validate-artifacts
	$(MAKE) snapshot-run
	@echo "Dry-run regression evidence report: $(REGRESSION_EVIDENCE_REPORT)"

# Dry-run CirroData regression evidence collection.
# This prints the exact regression runner commands without writing evidence.yaml.
collect-regression-evidence-dry-run: prepare-run-dir
	@mkdir -p $(EVIDENCE_CANDIDATES_DIR)
	$(PYTHON) scripts/collect_regression_evidence.py \
		--repo-dir $(CIRRODATA_REPO) \
		--context-pack $(CONTEXT_PACK_JSON) \
		$(REGRESSION_CANDIDATES_ARG) \
		--output-dir $(EVIDENCE_CANDIDATES_DIR) \
		--output-evidence $(EVIDENCE_FILE) \
		--max-candidates $(REGRESSION_MAX_CANDIDATES) \
		--runner-cmd '$(REGRESSION_RUNNER_CMD)' \
		--timeout-sec $(REGRESSION_TIMEOUT_SEC) \
		--dry-run \
		--force \
		$(REGRESSION_EVIDENCE_ARGS)

# Execute top-N CirroData Groovy regression candidates from context-pack and write evidence.yaml.
# Default runner uses CirroData regression framework with both directory and suite selector:
#   bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
collect-regression-evidence: prepare-run-dir
	@mkdir -p $(EVIDENCE_CANDIDATES_DIR)
	$(PYTHON) scripts/collect_regression_evidence.py \
		--repo-dir $(CIRRODATA_REPO) \
		--context-pack $(CONTEXT_PACK_JSON) \
		$(REGRESSION_CANDIDATES_ARG) \
		--output-dir $(EVIDENCE_CANDIDATES_DIR) \
		--output-evidence $(EVIDENCE_FILE) \
		--max-candidates $(REGRESSION_MAX_CANDIDATES) \
		--runner-cmd '$(REGRESSION_RUNNER_CMD)' \
		--timeout-sec $(REGRESSION_TIMEOUT_SEC) \
		--force \
		$(REGRESSION_EVIDENCE_ARGS)

# Execute post-patch regression candidates without overwriting imported/source evidence.yaml.
# Use this from cirrodata-post-patch-check. The gate evidence remains $(EVIDENCE_FILE),
# while validation evidence is written to $(POST_PATCH_EVIDENCE_FILE).
collect-post-patch-regression-evidence: prepare-run-dir
	@mkdir -p $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)
	$(PYTHON) scripts/collect_regression_evidence.py \
		--repo-dir $(CIRRODATA_REPO) \
		--context-pack $(CONTEXT_PACK_JSON) \
		$(REGRESSION_CANDIDATES_ARG) \
		--output-dir $(POST_PATCH_EVIDENCE_CANDIDATES_DIR) \
		--output-evidence $(POST_PATCH_EVIDENCE_FILE) \
		--max-candidates $(REGRESSION_MAX_CANDIDATES) \
		--runner-cmd '$(REGRESSION_RUNNER_CMD)' \
		--timeout-sec $(REGRESSION_TIMEOUT_SEC) \
		--allow-no-candidates \
		--force \
		$(REGRESSION_EVIDENCE_ARGS)

collect-post-patch-regression-evidence-dry-run: prepare-run-dir
	@mkdir -p $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)
	$(PYTHON) scripts/collect_regression_evidence.py \
		--repo-dir $(CIRRODATA_REPO) \
		--context-pack $(CONTEXT_PACK_JSON) \
		$(REGRESSION_CANDIDATES_ARG) \
		--output-dir $(POST_PATCH_EVIDENCE_CANDIDATES_DIR) \
		--output-evidence $(POST_PATCH_EVIDENCE_FILE) \
		--max-candidates $(REGRESSION_MAX_CANDIDATES) \
		--runner-cmd '$(REGRESSION_RUNNER_CMD)' \
		--timeout-sec $(REGRESSION_TIMEOUT_SEC) \
		--allow-no-candidates \
		--dry-run \
		--force \
		$(REGRESSION_EVIDENCE_ARGS)

# Convenience flow for evidence-gated tasks: plan -> context -> run regression evidence.
# Rerun cirrodata-patch-plan after this target to apply the newly written evidence.yaml gate.
cirrodata-regression-evidence-flow: WORKFLOW_NAME = regression_evidence
cirrodata-regression-evidence-flow: init-run
	$(MAKE) cirrodata-patch-plan
	$(MAKE) cirrodata-context-pack
	$(MAKE) collect-regression-evidence
	$(MAKE) validate-artifacts
	$(MAKE) snapshot-run
	@echo "Regression evidence report: $(REGRESSION_EVIDENCE_REPORT)"
	@echo "Evidence file:              $(EVIDENCE_FILE)"
	@echo "Next: make cirrodata-patch-plan CIRRODATA_REPO=$(CIRRODATA_REPO) BASE_REF=$(BASE_REF) QUERY="$(QUERY)""

# Post-patch validation flow for a local source-code change.
# Sequence:
#   select tests from diff -> write JSON plan -> run selected tests -> run regression evidence
#   -> PR check -> patch plan gate refresh.
# Use this after a human or Agent has modified CirroData source files.
cirrodata-post-patch-check: WORKFLOW_NAME = post_patch
cirrodata-post-patch-check: init-run
	$(MAKE) select-tests-from-diff
	$(MAKE) select-tests-json
	$(MAKE) run-selected-tests
	$(MAKE) cirrodata-pr-check
	$(MAKE) cirrodata-patch-plan PATCH_PHASE=post_patch
	$(MAKE) cirrodata-context-pack
	$(MAKE) collect-post-patch-regression-evidence
	$(MAKE) failure-log-analyzer || true
	$(MAKE) agent-patch-loop
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=post-patch
	$(MAKE) snapshot-run
	@echo "Selected tests:            $(SELECTED_TESTS_REPORT)"
	@echo "Test execution report:     $(TEST_EXECUTION_REPORT)"
	@echo "Post-patch regression evidence report: $(POST_PATCH_REGRESSION_EVIDENCE_REPORT)"
	@echo "Post-patch evidence file: $(POST_PATCH_EVIDENCE_FILE)"
	@echo "PR check report:           $(PR_CHECK_REPORT)"
	@echo "Patch plan:                $(PATCH_PLAN_MD)"
	@echo "Failure analysis:          $(FAILURE_ANALYSIS_MD)"

# Dry-run variant of post-patch validation. It selects tests and verifies commands
# without executing selected tests or regression suites.
cirrodata-post-patch-check-dry-run: WORKFLOW_NAME = post_patch_dry_run
cirrodata-post-patch-check-dry-run: init-run
	$(MAKE) select-tests-from-diff
	$(MAKE) select-tests-json
	$(MAKE) run-selected-tests-dry-run
	$(MAKE) cirrodata-pr-check
	$(MAKE) cirrodata-patch-plan PATCH_PHASE=post_patch
	$(MAKE) cirrodata-context-pack
	$(MAKE) collect-post-patch-regression-evidence-dry-run
	$(MAKE) failure-log-analyzer || true
	$(MAKE) agent-patch-loop
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=post-patch
	$(MAKE) snapshot-run
	@echo "Dry-run selected tests:     $(SELECTED_TESTS_JSON)"
	@echo "Dry-run regression report:  $(REGRESSION_EVIDENCE_REPORT)"

# Validate external issue / CI evidence input variables before importing.
# This prevents Python tracebacks for missing sample files and gives a friendly Makefile error.
check-issue-evidence-inputs:
	@if [ -z "$(ISSUE_EVIDENCE)$(CI_LOG)$(REPRO_SQL)$(EXPECTED_RESULT)$(ACTUAL_RESULT)$(EXPLAIN_ON)$(EXPLAIN_OFF)$(ISSUE_URL)$(CI_URL)" ]; then \
		echo "ERROR: no issue evidence input provided."; \
		echo "Provide at least one of:"; \
		echo "  ISSUE_EVIDENCE=issue.md"; \
		echo "  CI_LOG=ci.log"; \
		echo "  REPRO_SQL=repro.sql EXPECTED_RESULT=expected.txt ACTUAL_RESULT=actual.txt"; \
		echo "  ISSUE_URL=https://... or CI_URL=https://..."; \
		exit 2; \
	fi
	@for f in "$(ISSUE_EVIDENCE)" "$(CI_LOG)" "$(REPRO_SQL)" "$(EXPECTED_RESULT)" "$(ACTUAL_RESULT)" "$(EXPLAIN_ON)" "$(EXPLAIN_OFF)"; do \
		if [ -n "$$f" ] && [ ! -f "$$f" ]; then \
			echo "ERROR: evidence input file not found: $$f"; \
			echo "Fix the path or omit that variable."; \
			exit 2; \
		fi; \
	done

# Import external issue / CI / human evidence into $(EVIDENCE_FILE).
# This target does not execute SQL and does not prove root cause.
# It standardizes already available evidence and marks it as imported_from_issue.
import-issue-evidence: prepare-run-dir check-issue-evidence-inputs
	$(PYTHON) scripts/import_issue_evidence.py \
		$(if $(ISSUE_EVIDENCE),--issue-file "$(ISSUE_EVIDENCE)",) \
		$(if $(CI_LOG),--ci-log-file "$(CI_LOG)",) \
		$(if $(REPRO_SQL),--sql-file "$(REPRO_SQL)",) \
		$(if $(EXPECTED_RESULT),--expected-file "$(EXPECTED_RESULT)",) \
		$(if $(ACTUAL_RESULT),--actual-file "$(ACTUAL_RESULT)",) \
		$(if $(EXPLAIN_ON),--explain-on-file "$(EXPLAIN_ON)",) \
		$(if $(EXPLAIN_OFF),--explain-off-file "$(EXPLAIN_OFF)",) \
		$(if $(ISSUE_URL),--issue-url "$(ISSUE_URL)",) \
		$(if $(CI_URL),--ci-url "$(CI_URL)",) \
		$(if $(EVIDENCE_NOTE),--note "$(EVIDENCE_NOTE)",) \
		--source $(EVIDENCE_SOURCE) \
		--confidence $(EVIDENCE_CONFIDENCE) \
		--output-evidence $(EVIDENCE_FILE) \
		--report $(IMPORTED_EVIDENCE_REPORT) \
		--force \
		$(IMPORT_EVIDENCE_ARGS)
	@echo "Imported evidence: $(IMPORTED_EVIDENCE_REPORT)"
	@echo "Evidence file:     $(EVIDENCE_FILE)"
	@echo "Post-patch evidence: $(POST_PATCH_EVIDENCE_FILE)"
	@echo "Case card regression JSON: $(CASE_CARD_REGRESSION_JSON)"
	@echo "Imported evidence: $(IMPORTED_EVIDENCE_REPORT)"
	@echo "Spec change dir:   $(SPEC_CHANGE_DIR)"
	@echo "Spec change JSON:  $(SPEC_CHANGE_JSON)"
	@echo "Patch apply plan:  $(PATCH_APPLY_PLAN_MD)"
	@echo "Edit manifest:     $(PATCH_EDIT_MANIFEST)"
	@echo "Patch execution:   $(PATCH_EXECUTION_REPORT)"

check-spec-change-inputs:
	@if [ ! -f "$(PATCH_PLAN_JSON)" ]; then \
		echo "ERROR: missing patch plan: $(PATCH_PLAN_JSON)"; \
		echo "Run: make cirrodata-patch-plan CIRRODATA_REPO=/path/to/repo QUERY='...'"; \
		exit 2; \
	fi
	@if [ ! -f "$(CONTEXT_PACK_JSON)" ]; then \
		echo "ERROR: missing context pack: $(CONTEXT_PACK_JSON)"; \
		echo "Run: make cirrodata-context-pack CIRRODATA_REPO=/path/to/repo"; \
		exit 2; \
	fi

# Generate OpenSpec-style change artifacts from patch plan, context pack, and evidence.
# This target writes proposal.md, requirements.md, design.md, validation.md, and spec-change.json.
spec-change: prepare-run-dir check-spec-change-inputs
	$(PYTHON) scripts/spec_change.py \
		--query "$(QUERY)" \
		$(if $(SPEC_CHANGE_ID),--change-id "$(SPEC_CHANGE_ID)",) \
		$(if $(SPEC_CHANGE_TITLE),--title "$(SPEC_CHANGE_TITLE)",) \
		--patch-plan $(PATCH_PLAN_JSON) \
		--context-pack $(CONTEXT_PACK_JSON) \
		--evidence $(EVIDENCE_FILE) \
		--regression-report-json $(REGRESSION_EVIDENCE_JSON) \
		--output-dir $(SPEC_CHANGE_DIR) \
		--force
	@echo "Spec change dir:  $(SPEC_CHANGE_DIR)"
	@echo "Spec change JSON: $(SPEC_CHANGE_JSON)"

check-apply-patch-inputs:
	@if [ ! -f "$(PATCH_PLAN_JSON)" ]; then \
		echo "ERROR: missing patch plan: $(PATCH_PLAN_JSON)"; \
		exit 2; \
	fi
	@if [ ! -f "$(CONTEXT_PACK_JSON)" ]; then \
		echo "ERROR: missing context pack: $(CONTEXT_PACK_JSON)"; \
		exit 2; \
	fi
	@if [ ! -f "$(SPEC_CHANGE_JSON)" ]; then \
		echo "ERROR: missing spec change: $(SPEC_CHANGE_JSON)"; \
		echo "Run: make spec-change QUERY='...'"; \
		exit 2; \
	fi

# Generate a controlled patch edit manifest.
# This target does not modify source code. It only writes a human-reviewable manifest.
apply-patch-plan: prepare-run-dir check-apply-patch-inputs
	$(PYTHON) scripts/apply_patch_plan.py \
		--patch-plan $(PATCH_PLAN_JSON) \
		--context-pack $(CONTEXT_PACK_JSON) \
		--spec-change $(SPEC_CHANGE_JSON) \
		--evidence $(EVIDENCE_FILE) \
		--output-dir $(PATCH_APPLY_DIR) \
		--force \
		$(if $(LOCALIZATION_GROUP),--select-localization-group $(LOCALIZATION_GROUP),) \
		--regression-test-action $(REGRESSION_TEST_ACTION) \
		$(if $(REGRESSION_TEST_PATH),--regression-test-path $(REGRESSION_TEST_PATH),) \
		$(if $(REGRESSION_NOT_REQUIRED_REASON),--regression-not-required-reason "$(REGRESSION_NOT_REQUIRED_REASON)",) \
		$(if $(REGRESSION_WAIVER_REVIEWER),--regression-waiver-reviewer "$(REGRESSION_WAIVER_REVIEWER)",) \
		$(if $(REGRESSION_WAIVER_REVIEWED_AT),--regression-waiver-reviewed-at "$(REGRESSION_WAIVER_REVIEWED_AT)",) \
		$(if $(REGRESSION_GOLDEN_OUTPUT),--regression-golden-output "$(REGRESSION_GOLDEN_OUTPUT)",) \
		$(APPLY_PATCH_ARGS)
	@echo "Patch apply plan:  $(PATCH_APPLY_PLAN_MD)"
	@echo "Edit manifest:     $(PATCH_EDIT_MANIFEST)"

check-patch-executor-inputs:
	@if [ -z "$(PATCH_INPUT)" ]; then \
		echo "ERROR: PATCH_INPUT is required and must point to a reviewed unified diff."; \
		exit 2; \
	fi
	@if [ ! -f "$(PATCH_INPUT)" ]; then \
		echo "ERROR: patch input not found: $(PATCH_INPUT)"; \
		exit 2; \
	fi
	@if [ ! -f "$(PATCH_EDIT_MANIFEST)" ]; then \
		echo "ERROR: patch edit manifest not found: $(PATCH_EDIT_MANIFEST)"; \
		exit 2; \
	fi
	@if [ ! -f "$(PATCH_PROPOSAL_JSON)" ]; then \
		echo "ERROR: ready patch proposal not found: $(PATCH_PROPOSAL_JSON)"; \
		exit 2; \
	fi
	@if [ ! -f "$(CANDIDATE_QUALITY_REPORT)" ]; then \
		echo "ERROR: passed candidate quality report not found: $(CANDIDATE_QUALITY_REPORT)"; \
		exit 2; \
	fi

patch-executor-preflight: prepare-run-dir check-patch-executor-inputs
	$(PYTHON) scripts/patch_executor.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--proposal "$(PATCH_PROPOSAL_JSON)" \
		--quality-report "$(CANDIDATE_QUALITY_REPORT)" \
		--patch "$(PATCH_INPUT)" \
		--output-dir "$(PATCH_EXECUTION_DIR)" \
		--force \
		$(PATCH_EXECUTOR_ARGS)

patch-executor-apply: prepare-run-dir check-patch-executor-inputs
	@if [ -z "$(PATCH_EXECUTOR_APPROVAL_TOKEN)" ]; then \
		echo "ERROR: PATCH_EXECUTOR_APPROVAL_TOKEN is required. Run patch-executor-preflight and review its report first."; \
		exit 2; \
	fi
	$(PYTHON) scripts/patch_executor.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--proposal "$(PATCH_PROPOSAL_JSON)" \
		--quality-report "$(CANDIDATE_QUALITY_REPORT)" \
		--patch "$(PATCH_INPUT)" \
		--output-dir "$(PATCH_EXECUTION_DIR)" \
		--execute \
		--approval-token "$(PATCH_EXECUTOR_APPROVAL_TOKEN)" \
		--force \
		$(PATCH_EXECUTOR_ARGS)

patch-verifier: prepare-run-dir
	$(PYTHON) scripts/patch_verifier.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--execution-report "$(PATCH_EXECUTION_REPORT)" \
		--test-runtime-report "$(TEST_RUNTIME_REPORT)" \
		--test-execution-report "$(TEST_EXECUTION_REPORT)" \
		--output-dir "$(PATCH_VERIFICATION_DIR)" \
		$(if $(REPOSITORY_DRIFT_DECLARATION),--repository-drift-declaration "$(REPOSITORY_DRIFT_DECLARATION)",) \
		--force \
		$(PATCH_VERIFIER_ARGS)

patch-proposal: prepare-run-dir
	$(PYTHON) scripts/patch_proposal.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--proposal-input "$(PATCH_PROPOSAL_INPUT)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--loop-state "$(AGENT_LOOP_STATE_JSON)" \
		--patch "$(PATCH_INPUT)" \
		--output-dir "$(PATCH_PROPOSAL_DIR)" \
		--force \
		$(PATCH_PROPOSAL_ARGS)

candidate-quality-gate: prepare-run-dir
	$(PYTHON) scripts/candidate_quality_gate.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--proposal "$(PATCH_PROPOSAL_JSON)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--patch "$(CANDIDATE_PATCH)" \
		--output-dir "$(CANDIDATE_QUALITY_DIR)" \
		--force \
		$(CANDIDATE_QUALITY_ARGS)

candidate-patch-prepare: prepare-run-dir
	$(MAKE) agent-patch-loop AGENT_PATCH_LOOP_ARGS="--strict --require-repo-binding"
	@mkdir -p $(CANDIDATE_DIR)
	@echo "Candidate instructions: $(AGENT_PATCH_LOOP_DIR)/patch-instructions.md"
	@echo "Candidate patch output: $(CANDIDATE_PATCH)"
	@echo "Proposal draft output:  $(CANDIDATE_PROPOSAL_INPUT)"

candidate-patch-finalize: prepare-run-dir
	$(MAKE) patch-proposal \
		PATCH_INPUT="$(if $(wildcard $(CANDIDATE_PATCH)),$(CANDIDATE_PATCH),)" \
		PATCH_PROPOSAL_INPUT="$(CANDIDATE_PROPOSAL_INPUT)"
	$(MAKE) candidate-quality-gate
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=patch-proposed

candidate-cycle: candidate-cycle-$(CANDIDATE_CYCLE_ACTION)

candidate-cycle-prepare: check-repair-cycle-bootstrap candidate-patch-prepare
	$(PYTHON) scripts/candidate_cycle.py \
		--action prepare \
		--repo-dir "$(CIRRODATA_REPO)" \
		--loop-state "$(AGENT_LOOP_STATE_JSON)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--candidate-patch "$(CANDIDATE_PATCH)" \
		--proposal-input "$(CANDIDATE_PROPOSAL_INPUT)" \
		--proposal-dir "$(PATCH_PROPOSAL_DIR)" \
		--quality-dir "$(CANDIDATE_QUALITY_DIR)" \
		--candidate-dir "$(CANDIDATE_DIR)" \
		$(CANDIDATE_CYCLE_ARGS)

candidate-cycle-finalize: prepare-run-dir
	$(PYTHON) scripts/candidate_cycle.py \
		--action finalize \
		--repo-dir "$(CIRRODATA_REPO)" \
		--loop-state "$(AGENT_LOOP_STATE_JSON)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--candidate-patch "$(CANDIDATE_PATCH)" \
		--proposal-input "$(CANDIDATE_PROPOSAL_INPUT)" \
		--proposal-dir "$(PATCH_PROPOSAL_DIR)" \
		--quality-dir "$(CANDIDATE_QUALITY_DIR)" \
		--candidate-dir "$(CANDIDATE_DIR)" \
		$(CANDIDATE_CYCLE_ARGS)

candidate-cycle-repair: prepare-run-dir
	$(PYTHON) scripts/candidate_cycle.py \
		--action repair \
		--repo-dir "$(CIRRODATA_REPO)" \
		--loop-state "$(AGENT_LOOP_STATE_JSON)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--candidate-patch "$(CANDIDATE_PATCH)" \
		--proposal-input "$(CANDIDATE_PROPOSAL_INPUT)" \
		--proposal-dir "$(PATCH_PROPOSAL_DIR)" \
		--quality-dir "$(CANDIDATE_QUALITY_DIR)" \
		--candidate-dir "$(CANDIDATE_DIR)" \
		$(CANDIDATE_CYCLE_ARGS)

candidate-cycle-status: prepare-run-dir
	$(PYTHON) scripts/candidate_cycle.py \
		--action status \
		--loop-state "$(AGENT_LOOP_STATE_JSON)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		--candidate-patch "$(CANDIDATE_PATCH)" \
		--proposal-input "$(CANDIDATE_PROPOSAL_INPUT)" \
		--proposal-dir "$(PATCH_PROPOSAL_DIR)" \
		--quality-dir "$(CANDIDATE_QUALITY_DIR)" \
		--candidate-dir "$(CANDIDATE_DIR)" \
		$(CANDIDATE_CYCLE_ARGS)

test-runtime-preflight: prepare-run-dir
	$(PYTHON) scripts/test_runtime_preflight.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--manifest "$(PATCH_EDIT_MANIFEST)" \
		$(if $(wildcard $(PATCH_EXECUTION_REPORT)),--patch-execution-report "$(PATCH_EXECUTION_REPORT)",) \
		$(if $(JAVA_HOME),--java-home "$(JAVA_HOME)",) \
		$(if $(REGRESSION_FRAMEWORK_JAR),--regression-framework-jar "$(REGRESSION_FRAMEWORK_JAR)",) \
		$(if $(RUNTIME_ROOT),--runtime-root "$(RUNTIME_ROOT)",) \
		$(if $(BUILD_FE_ARTIFACT),--build-fe-artifact "$(BUILD_FE_ARTIFACT)",) \
		$(if $(DEPLOYED_FE_ARTIFACT),--deployed-fe-artifact "$(DEPLOYED_FE_ARTIFACT)",) \
		$(if $(BUILD_FE_COMMON_ARTIFACT),--build-fe-common-artifact "$(BUILD_FE_COMMON_ARTIFACT)",) \
		$(if $(DEPLOYED_FE_COMMON_ARTIFACT),--deployed-fe-common-artifact "$(DEPLOYED_FE_COMMON_ARTIFACT)",) \
		$(if $(BUILD_BE_ARTIFACT),--build-be-artifact "$(BUILD_BE_ARTIFACT)",) \
		$(if $(DEPLOYED_BE_ARTIFACT),--deployed-be-artifact "$(DEPLOYED_BE_ARTIFACT)",) \
		$(if $(SOURCE_COMMIT),--source-commit "$(SOURCE_COMMIT)",) \
		$(if $(DEPLOYED_SOURCE_COMMIT),--deployed-source-commit "$(DEPLOYED_SOURCE_COMMIT)",) \
		$(if $(DEPLOYED_FE_VERSION),--deployed-fe-version "$(DEPLOYED_FE_VERSION)",) \
		$(if $(DEPLOYED_BE_VERSION),--deployed-be-version "$(DEPLOYED_BE_VERSION)",) \
		$(if $(FE_START_TIME),--fe-start-time "$(FE_START_TIME)",) \
		$(if $(BE_START_TIME),--be-start-time "$(BE_START_TIME)",) \
		$(if $(filter 1 true yes,$(REQUIRE_DEPLOYMENT_PROVENANCE)),--require-deployment-provenance,) \
		--output-dir "$(TEST_RUNTIME_DIR)" \
		--force \
		$(TEST_RUNTIME_ARGS)

# Continue an already-approved patch execution without refreshing its run identity:
# manifest required_tests -> exact selected-test plan -> execution -> contractual verification.
patch-executor-verify-flow: prepare-run-dir
	$(MAKE) test-runtime-preflight
	$(MAKE) select-tests-json
	$(MAKE) run-selected-tests TEST_TIERS=all TEST_MAX_TESTS=100
	$(MAKE) patch-verifier
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=patch-verified
	$(MAKE) snapshot-run
	@echo "Patch verification report: $(PATCH_VERIFICATION_REPORT)"

commit-plan-preflight: prepare-run-dir
	$(PYTHON) scripts/commit_planner.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--verification-report "$(PATCH_VERIFICATION_REPORT)" \
		$(if $(COMMIT_MESSAGE),--commit-message "$(COMMIT_MESSAGE)",) \
		--output-dir "$(COMMIT_PLAN_DIR)" \
		--force \
		$(COMMIT_PLANNER_ARGS)

commit-plan-execute: prepare-run-dir
	@if [ -z "$(COMMIT_APPROVAL_TOKEN)" ]; then echo "ERROR: COMMIT_APPROVAL_TOKEN is required"; exit 2; fi
	$(PYTHON) scripts/commit_planner.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--verification-report "$(PATCH_VERIFICATION_REPORT)" \
		$(if $(COMMIT_MESSAGE),--commit-message "$(COMMIT_MESSAGE)",) \
		--output-dir "$(COMMIT_PLAN_DIR)" \
		--execute \
		--approval-token "$(COMMIT_APPROVAL_TOKEN)" \
		--force \
		$(COMMIT_PLANNER_ARGS)

delivery-status: prepare-run-dir
	$(PYTHON) scripts/delivery_status.py \
		--repo-dir "$(CIRRODATA_REPO)" \
		--commit-plan "$(COMMIT_PLAN_REPORT)" \
		--delivery-state "$(DELIVERY_STATE)" \
		$(if $(DELIVERY_REMOTE_URL),--remote-url "$(DELIVERY_REMOTE_URL)",) \
		$(if $(DELIVERY_REMOTE_REF),--remote-ref "$(DELIVERY_REMOTE_REF)",) \
		$(if $(DELIVERY_PULL_REQUEST_URL),--pull-request-url "$(DELIVERY_PULL_REQUEST_URL)",) \
		--output-dir "$(DELIVERY_STATUS_DIR)" \
		--force \
		$(DELIVERY_STATUS_ARGS)
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=run-closed

# Patch-ready workflow for cases with imported external evidence.
# Sequence:
#   import issue evidence -> patch plan -> context pack -> spec change -> patch manifest.
# It still does not edit source code. apply-patch-plan may remain blocked when gates are not satisfied.
.PHONY: cirrodata-reviewed-patch-ready
cirrodata-reviewed-patch-ready: check-repair-cycle-bootstrap
	@test -n "$(SCOPE_REVIEW)" || { echo "SCOPE_REVIEW must point to the independent approval"; exit 2; }
	$(PYTHON) -m cirrodata_skills.scope_publication --run "$(RUN_DIR)" --repo "$(CIRRODATA_REPO)" --approval "$(SCOPE_REVIEW)" --make "$(MAKE)" \
		--outputs "$(PATCH_PLAN_JSON)" "$(PATCH_PLAN_MD)" "$(CONTEXT_PACK_DIR)" "$(SPEC_CHANGE_DIR)" "$(PATCH_APPLY_DIR)"

cirrodata-patch-ready-flow: WORKFLOW_NAME = patch_ready
cirrodata-patch-ready-flow: check-repair-cycle-bootstrap init-run
	$(MAKE) import-issue-evidence
	$(MAKE) cirrodata-patch-plan
	$(MAKE) repo-index
	$(MAKE) cirrodata-context-pack
	$(MAKE) spec-change
	$(MAKE) apply-patch-plan
	$(MAKE) validate-artifacts-strict ARTIFACT_PROFILE=patch-ready
	$(MAKE) snapshot-run
	@echo "Imported evidence: $(IMPORTED_EVIDENCE_REPORT)"
	@echo "Patch plan:        $(PATCH_PLAN_MD)"
	@echo "Context pack:      $(CONTEXT_PACK_MD)"
	@echo "Spec change:       $(SPEC_CHANGE_DIR)"
	@echo "Patch apply plan:  $(PATCH_APPLY_PLAN_MD)"
	@echo "Edit manifest:     $(PATCH_EDIT_MANIFEST)"
	@echo 'Archive: make cirrodata-case-card-full QUERY="$(QUERY)"'

# Generate a local case card from the latest route/pr-check outputs and flow artifacts.
# By default it reads evidence.yaml, patch-plan.json, context-pack.json, spec-change.json,
# patch-edit-manifest.json, and regression-batch-execution-report.json when present.
# After human review, copy accepted cards to examples/case-cards/.
cirrodata-case-card: prepare-run-dir
	$(PYTHON) scripts/case_card.py \
		--route-report $(ROUTE_REPORT) \
		--pr-check-report $(PR_CHECK_REPORT) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_REPORT)),--test-report-file $(TEST_REPORT),) \
		--test-execution-report-json $(TEST_EXECUTION_REPORT) \
		--failure-analysis-json $(FAILURE_ANALYSIS_JSON) \
		--agent-loop-state-json $(AGENT_LOOP_STATE_JSON) \
		--patch-execution-report-json $(PATCH_EXECUTION_REPORT) \
		$(if $(REVIEW_COMMENTS),--review-comments-file $(REVIEW_COMMENTS),) \
		--changed-files-file $(if $(CHANGED_FILES),$(CHANGED_FILES),$(CHANGED_FILES_OUTPUT)) \
		--evidence-file $(EVIDENCE_FILE) \
		--patch-plan-json $(PATCH_PLAN_JSON) \
		--context-pack-json $(CONTEXT_PACK_JSON) \
		--spec-change-json $(SPEC_CHANGE_JSON) \
		--spec-change-dir $(SPEC_CHANGE_DIR) \
		--patch-edit-manifest $(PATCH_EDIT_MANIFEST) \
		--regression-report-json $(CASE_CARD_REGRESSION_JSON) \
		--query "$(QUERY)" \
		--title "$(TITLE)" \
		--source-type "$(SOURCE_TYPE)" \
		$(if $(CASE_CARD_FORMAT),--format $(CASE_CARD_FORMAT),) \
		--output $(CASE_CARD_OUTPUT)
	@echo "Case card: $(CASE_CARD_OUTPUT)"

# Archive the full current workflow state as both YAML and Markdown case cards.
# Use this after cirrodata-investigation-flow or cirrodata-patch-ready-flow.
cirrodata-case-card-full: prepare-run-dir
	$(MAKE) cirrodata-case-card CASE_CARD_OUTPUT=$(CASE_CARD_OUTPUT) CASE_CARD_FORMAT=yaml
	$(MAKE) cirrodata-case-card CASE_CARD_OUTPUT=$(CASE_CARD_MD) CASE_CARD_FORMAT=markdown
	$(MAKE) cirrodata-case-card CASE_CARD_OUTPUT=$(CASE_CARD_JSON) CASE_CARD_FORMAT=json
	@echo "Full case card YAML: $(CASE_CARD_OUTPUT)"
	@echo "Full case card MD:   $(CASE_CARD_MD)"
	@echo "Full case card JSON: $(CASE_CARD_JSON)"


# Build a lightweight repository index used by dynamic context/test selection.
# Output is written to .generated/repo-index by default and should not be committed.
repo-index: prepare-index-dir
	$(PYTHON) scripts/build_repo_index.py \
		--repo-dir $(CIRRODATA_REPO) \
		--output-dir $(INDEX_DIR)

# Build repository index with optional tree-sitter AST enhancement.
# Requires optional dependencies, for example:
#   python3 -m pip install tree-sitter tree-sitter-language-pack
repo-index-ast: prepare-index-dir
	$(PYTHON) scripts/build_repo_index.py \
		--repo-dir $(CIRRODATA_REPO) \
		--output-dir $(INDEX_DIR) \
		--enable-tree-sitter

# Build git-history co-change index for dynamic test selection.
# Output is written under $(INDEX_DIR):
#   history-test-map.jsonl, history-file-test-map.jsonl, history-summary.json, history-test-map-report.md
history-index: prepare-index-dir
	$(PYTHON) scripts/build_history_index.py \
		--repo-dir $(CIRRODATA_REPO) \
		--output-dir $(INDEX_DIR) \
		--max-commits $(MAX_COMMITS) \
		--min-support $(MIN_SUPPORT) \
		$(if $(HISTORY_SINCE),--since "$(HISTORY_SINCE)",)

# Select tests using the existing repository index and optional query text.
# Run `make repo-index` first when the index is missing or stale.
select-tests: prepare-run-dir
	$(PYTHON) scripts/select_tests.py \
		--index-dir $(INDEX_DIR) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--query "$(QUERY)" \
		--format markdown \
		--output $(SELECTED_TESTS_REPORT)

# Capture changed files from the current branch, then select tests from the index.
select-tests-from-diff: prepare-run-dir
	$(MAKE) collect-changed-files
	$(PYTHON) scripts/select_tests.py \
		--index-dir $(INDEX_DIR) \
		--changed-files-file $(CHANGED_FILES_OUTPUT) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--query "$(QUERY)" \
		--format markdown \
		--output $(SELECTED_TESTS_REPORT)

# Generate JSON selected-test plan for run_selected_tests.py.
# This uses $(CHANGED_FILES_OUTPUT) when it exists; run select-tests-from-diff first for diff-based selection.
select-tests-json: prepare-run-dir
	$(PYTHON) scripts/select_tests.py \
		--index-dir $(INDEX_DIR) \
		$(if $(wildcard $(CHANGED_FILES_OUTPUT)),--changed-files-file $(CHANGED_FILES_OUTPUT),) \
		$(if $(wildcard $(PATCH_EDIT_MANIFEST)),--patch-edit-manifest $(PATCH_EDIT_MANIFEST),) \
		--query "$(QUERY)" \
		--format json \
		--output $(SELECTED_TESTS_JSON)

# Write a reusable test execution environment file for run_selected_tests.py.
# Important: run_selected_tests.py expects plain KEY=VALUE lines, not shell syntax.
# Therefore this file intentionally does not contain export, comments, if blocks, or command substitutions.
test-env: prepare-run-dir
	@JAVA_HOME_VALUE="$(JAVA_HOME)"; \
	if [ -z "$$JAVA_HOME_VALUE" ] && [ -x /usr/libexec/java_home ]; then \
		JAVA_HOME_VALUE="$$(/usr/libexec/java_home -v 17 2>/dev/null || /usr/libexec/java_home 2>/dev/null || true)"; \
	fi; \
	{ \
		echo "JAVA_HOME=$$JAVA_HOME_VALUE"; \
		if [ -n "$$JAVA_HOME_VALUE" ]; then \
			echo "PATH=$$JAVA_HOME_VALUE/bin:$$PATH"; \
		else \
			echo "PATH=$$PATH"; \
		fi; \
	} > $(TEST_ENV_FILE); \
	chmod 600 $(TEST_ENV_FILE); \
	echo "Test env written to $(TEST_ENV_FILE)"

# Dry-run selected tests without executing commands.
# Clean previous selected-test reports/logs first so failure analysis cannot read stale logs.
run-selected-tests-dry-run: prepare-run-dir test-env
	@rm -rf $(TEST_RUN_DIR)/logs
	@rm -f $(TEST_EXECUTION_REPORT) $(TEST_RUN_DIR)/test-execution-report.md
	@mkdir -p $(TEST_RUN_DIR)
	$(PYTHON) scripts/run_selected_tests.py \
		--repo-dir $(CIRRODATA_REPO) \
		--selected-tests-file $(SELECTED_TESTS_JSON) \
		--tier $(TEST_TIERS) \
		--output-dir $(TEST_RUN_DIR) \
		--timeout-sec $(TEST_TIMEOUT_SEC) \
		--max-tests $(TEST_MAX_TESTS) \
		--env-file $(TEST_ENV_FILE) \
		$(ISSUE_REPRODUCTION_ARGS) \
		--dry-run

# Execute selected tests from $(SELECTED_TESTS_JSON).
# Defaults are conservative: fast tier, max 3 tests, 1200 seconds per command.
# Clean previous selected-test reports/logs first so failure analysis cannot read stale logs.
run-selected-tests: prepare-run-dir test-env
	@rm -rf $(TEST_RUN_DIR)/logs
	@rm -f $(TEST_EXECUTION_REPORT) $(TEST_RUN_DIR)/test-execution-report.md
	@mkdir -p $(TEST_RUN_DIR)
	$(PYTHON) scripts/run_selected_tests.py \
		--repo-dir $(CIRRODATA_REPO) \
		--selected-tests-file $(SELECTED_TESTS_JSON) \
		--tier $(TEST_TIERS) \
		--output-dir $(TEST_RUN_DIR) \
		--timeout-sec $(TEST_TIMEOUT_SEC) \
		--max-tests $(TEST_MAX_TESTS) \
		--env-file $(TEST_ENV_FILE) \
		$(ISSUE_REPRODUCTION_ARGS)


# Analyze failure logs discovered under $(RUN_DIR). Manual log variables are fallback/debug only.
failure-log-analyzer: prepare-run-dir
	$(PYTHON) scripts/failure_log_analyzer.py --run-dir $(RUN_DIR) --logs-dir $(LOG_DIR) --test-runs-dir $(TEST_RUN_DIR) --evidence-dir $(FAILURE_EVIDENCE_DIR) $(if $(COMPILE_LOG),--compile-log "$(COMPILE_LOG)",) $(if $(REGRESSION_LOG),--regression-log "$(REGRESSION_LOG)",) $(if $(EXTRA_LOG),--extra-log "$(EXTRA_LOG)",) --output-md $(FAILURE_ANALYSIS_MD) --output-json $(FAILURE_ANALYSIS_JSON) $(FAILURE_ANALYZER_ARGS)
	@echo "Failure analysis:      $(FAILURE_ANALYSIS_MD)"
	@echo "Failure analysis JSON: $(FAILURE_ANALYSIS_JSON)"

# Strict variant for CI / patch loop use. Returns non-zero when failure/blocker findings are detected.
failure-log-analyzer-strict: prepare-run-dir
	$(PYTHON) scripts/failure_log_analyzer.py --run-dir $(RUN_DIR) --logs-dir $(LOG_DIR) --test-runs-dir $(TEST_RUN_DIR) --evidence-dir $(FAILURE_EVIDENCE_DIR) $(if $(COMPILE_LOG),--compile-log "$(COMPILE_LOG)",) $(if $(REGRESSION_LOG),--regression-log "$(REGRESSION_LOG)",) $(if $(EXTRA_LOG),--extra-log "$(EXTRA_LOG)",) --output-md $(FAILURE_ANALYSIS_MD) --output-json $(FAILURE_ANALYSIS_JSON) --strict $(FAILURE_ANALYZER_ARGS)

agent-patch-loop: prepare-run-dir
	$(PYTHON) scripts/agent_patch_loop.py \
		--patch-plan $(PATCH_PLAN_JSON) \
		--context-pack $(CONTEXT_PACK_JSON) \
		--evidence $(EVIDENCE_FILE) \
		--spec-change $(SPEC_CHANGE_JSON) \
		--spec-proposal $(SPEC_CHANGE_DIR)/proposal.md \
		--patch-edit-manifest $(PATCH_EDIT_MANIFEST) \
		--failure-analysis $(FAILURE_ANALYSIS_JSON) \
		--output-dir $(AGENT_PATCH_LOOP_DIR) \
		--candidate-dir $(CANDIDATE_DIR) \
		--candidate-finalize-command "make candidate-cycle CANDIDATE_CYCLE_ACTION=finalize RUN_ID=$(RUN_ID) CIRRODATA_REPO=$(CIRRODATA_REPO)" \
		--force \
		$(AGENT_PATCH_LOOP_ARGS)

# Create synthetic logs to smoke-test failure_log_analyzer.py without real CI/regression failures.
generate-failure-fixtures: prepare-run-dir
	@mkdir -p $(COMMAND_LOG_DIR) $(TEST_RUN_DIR) $(EVIDENCE_CANDIDATES_DIR)/candidate-001 $(EVIDENCE_CANDIDATES_DIR)/candidate-002 $(EVIDENCE_CANDIDATES_DIR)/candidate-003 $(EVIDENCE_CANDIDATES_DIR)/candidate-004 $(EVIDENCE_CANDIDATES_DIR)/candidate-005
	@printf '%s\n' '[ERROR] COMPILATION ERROR' 'cannot find symbol' 'symbol: method foo()' 'BUILD FAILED' > $(COMMAND_LOG_DIR)/001-compile.stderr.log
	@printf '%s\n' '{"command":"mvn package","cwd":"$(CIRRODATA_REPO)","exit_code":1,"related_target":"compile","duration_sec":12}' > $(COMMAND_LOG_DIR)/001-compile.meta.json
	@printf '%s\n' 'Test 0 suites, failed 0 suites, fatal 0 scripts, skipped 0 scripts' 'runner_selector_matched_zero_suites' > $(EVIDENCE_CANDIDATES_DIR)/candidate-001/regression.log
	@printf '%s\n' 'Test 3 suites, failed 2 suites, fatal 0 scripts, skipped 0 scripts' 'runner_selector_matched_multiple_suites' > $(EVIDENCE_CANDIDATES_DIR)/candidate-002/regression.log
	@printf '%s\n' 'java.net.ConnectException: Connection refused' 'Could not connect to Doris FE' 'environment_or_external_dependency' > $(EVIDENCE_CANDIDATES_DIR)/candidate-003/regression.log
	@printf '%s\n' 'org.apache.doris.nereids.exceptions.AnalysisException: cannot resolve slot' 'Planner exception while applying rewrite rule' > $(EVIDENCE_CANDIDATES_DIR)/candidate-004/regression.log
	@printf '%s\n' 'Backend crashed with signal SIGSEGV' 'core dumped' 'be/src/vec/aggregate_functions/aggregate_function.cpp' > $(EVIDENCE_CANDIDATES_DIR)/candidate-005/regression.log
	@printf '%s\n' 'Running selected tests' 'FAILED regression-test/suites/nereids_rules_p0/eager_aggregate/foo.groovy' 'AssertionError: result mismatch' > $(TEST_RUN_DIR)/selected-tests.log
	@echo "Synthetic failure fixtures written under $(RUN_DIR)."
	@echo "Run: make failure-log-analyzer"


# Freeze the latest workflow artifacts into an auditable release baseline.
# This target does not modify source code. It copies current .skill-runs artifacts,
# records script versions/SHA256 hashes, writes workflow-acceptance.md, and creates a tar.gz archive.
freeze-workflow-release: snapshot-run
	$(PYTHON) scripts/freeze_workflow_release.py \
		--run-dir $(RUN_DIR) \
		--release-id "$(RELEASE_ID)" \
		--releases-dir $(RELEASES_DIR) \
		--scripts-dir scripts \
		--makefile Makefile \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)" \
		--query "$(QUERY)" \
		--title "$(TITLE)" \
		--force \
		$(FREEZE_WORKFLOW_ARGS)
	@echo "Workflow acceptance: $(WORKFLOW_ACCEPTANCE_MD)"
	@echo "Workflow release manifest: $(RELEASE_DIR)/release-manifest.json"
	@echo "Workflow release archive: $(WORKFLOW_RELEASE_TGZ)"

# Smoke-test current workflow artifacts without running Doris build/regression commands.
workflow-smoke-test: prepare-run-dir
	$(PYTHON) scripts/workflow_smoke_test.py \
		--run-dir $(RUN_DIR) \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)" \
		--release-id "$(RELEASE_ID)" \
		--output-md $(WORKFLOW_SMOKE_REPORT_MD) \
		--output-json $(WORKFLOW_SMOKE_REPORT_JSON) \
		$(WORKFLOW_LINEAGE_ARGS) \
		$(WORKFLOW_SMOKE_ARGS)
	@echo "Workflow smoke test: $(WORKFLOW_SMOKE_REPORT_MD)"
	@echo "Workflow smoke test JSON: $(WORKFLOW_SMOKE_REPORT_JSON)"

# Strict variant returns non-zero only when the smoke test finds hard failures.
workflow-smoke-test-strict: prepare-run-dir
	$(PYTHON) scripts/workflow_smoke_test.py \
		--run-dir $(RUN_DIR) \
		--repo-dir "$(CIRRODATA_REPO)" \
		--base-ref "$(BASE_REF)" \
		--release-id "$(RELEASE_ID)" \
		--output-md $(WORKFLOW_SMOKE_REPORT_MD) \
		--output-json $(WORKFLOW_SMOKE_REPORT_JSON) \
		$(WORKFLOW_LINEAGE_ARGS) \
		--strict \
		$(WORKFLOW_SMOKE_ARGS)

verify-tools:
	@echo "Tool versions"
	@$(PYTHON) scripts/validate_knowledge_map.py --print-version || true
	@$(PYTHON) scripts/route_request.py --print-version || true
	@$(PYTHON) scripts/pr_check.py --print-version || true
	@$(PYTHON) scripts/build_repo_index.py --print-version || true
	@$(PYTHON) scripts/build_history_index.py --print-version || true
	@$(PYTHON) scripts/select_tests.py --print-version || true
	@$(PYTHON) scripts/run_selected_tests.py --print-version || true
	@$(PYTHON) scripts/patch_planner.py --print-version || true
	@$(PYTHON) scripts/context_pack.py --print-version || true
	@$(PYTHON) scripts/investigation_note.py --print-version || true
	@$(PYTHON) scripts/collect_regression_evidence.py --print-version || true
	@$(PYTHON) scripts/collect_sql_evidence.py --print-version || true
	@$(PYTHON) scripts/case_card.py --print-version || true
	@$(PYTHON) scripts/import_issue_evidence.py --print-version || true
	@$(PYTHON) scripts/spec_change.py --print-version || true
	@$(PYTHON) scripts/apply_patch_plan.py --print-version || true
	@$(PYTHON) scripts/failure_log_analyzer.py --print-version || true
	@$(PYTHON) scripts/freeze_workflow_release.py --print-version || true
	@$(PYTHON) scripts/workflow_smoke_test.py --print-version || true
	@$(PYTHON) scripts/run_manifest.py --print-version || true
	@$(PYTHON) scripts/validate_artifact_contract.py --print-version || true
	@$(PYTHON) scripts/patch_executor.py --print-version || true
	@$(PYTHON) scripts/patch_verifier.py --print-version || true
	@$(PYTHON) scripts/patch_proposal.py --print-version || true
	@$(PYTHON) scripts/candidate_quality_gate.py --print-version || true
	@$(PYTHON) scripts/candidate_cycle.py --print-version || true
	@$(PYTHON) scripts/test_runtime_preflight.py --print-version || true
	@$(PYTHON) scripts/commit_planner.py --print-version || true

show-reports:
	@echo "Validation report: $(VALIDATION_REPORT)"
	@echo "Route report:      $(ROUTE_REPORT)"
	@echo "PR check report:   $(PR_CHECK_REPORT)"
	@echo "Case card:         $(CASE_CARD_OUTPUT)"
	@echo "Case card MD:      $(CASE_CARD_MD)"
	@echo "Selected tests:    $(SELECTED_TESTS_REPORT)"
	@echo "Selected tests JSON: $(SELECTED_TESTS_JSON)"
	@echo "Test execution:    $(TEST_EXECUTION_REPORT)"
	@echo "Patch plan JSON:   $(PATCH_PLAN_JSON)"
	@echo "Patch plan MD:     $(PATCH_PLAN_MD)"
	@echo "Context pack JSON: $(CONTEXT_PACK_JSON)"
	@echo "Context pack MD:   $(CONTEXT_PACK_MD)"
	@echo "Investigation note: $(INVESTIGATION_NOTE_MD)"
	@echo "Investigation JSON: $(INVESTIGATION_PLAN_JSON)"
	@echo "Evidence todo:     $(EVIDENCE_TODO)"
	@echo "Evidence file:     $(EVIDENCE_FILE)"
	@echo "Post-patch evidence: $(POST_PATCH_EVIDENCE_FILE)"
	@echo "Case card regression JSON: $(CASE_CARD_REGRESSION_JSON)"
	@echo "Imported evidence: $(IMPORTED_EVIDENCE_REPORT)"
	@echo "Spec change dir:   $(SPEC_CHANGE_DIR)"
	@echo "Spec change JSON:  $(SPEC_CHANGE_JSON)"
	@echo "Patch apply plan:  $(PATCH_APPLY_PLAN_MD)"
	@echo "Patch verification: $(PATCH_VERIFICATION_REPORT)"
	@echo "Edit manifest:     $(PATCH_EDIT_MANIFEST)"
	@echo "Patch execution report: $(PATCH_EXECUTION_REPORT)"
	@echo "Failure analysis MD: $(FAILURE_ANALYSIS_MD)"
	@echo "Failure analysis JSON: $(FAILURE_ANALYSIS_JSON)"
	@echo "Workflow acceptance: $(WORKFLOW_ACCEPTANCE_MD)"
	@echo "Workflow release archive: $(WORKFLOW_RELEASE_TGZ)"
	@echo "Workflow smoke test: $(WORKFLOW_SMOKE_REPORT_MD)"
	@echo "Workflow smoke test JSON: $(WORKFLOW_SMOKE_REPORT_JSON)"
	@echo "Run manifest: $(RUN_MANIFEST)"
	@echo "Artifact inventory: $(ARTIFACT_INVENTORY)"
	@echo "Regression candidates file: $(REGRESSION_CANDIDATES_FILE)"
	@echo "Logs dir:          $(LOG_DIR)"
	@echo "Command logs dir:  $(COMMAND_LOG_DIR)"
	@echo "Regression evidence report: $(REGRESSION_EVIDENCE_REPORT)"
	@echo "Regression evidence JSON:   $(REGRESSION_EVIDENCE_JSON)"
	@echo "Post-patch regression evidence report: $(POST_PATCH_REGRESSION_EVIDENCE_REPORT)"
	@echo "Post-patch regression evidence JSON:   $(POST_PATCH_REGRESSION_EVIDENCE_JSON)"
	@echo "Changed files:     $(CHANGED_FILES_OUTPUT)"
	@echo "Repo index dir:    $(INDEX_DIR)"
	@echo "History summary:   $(HISTORY_SUMMARY)"
	@echo "History report:    $(HISTORY_REPORT)"

clean-reports:
	rm -f \
		$(VALIDATION_REPORT) \
		$(ROUTE_REPORT) \
		$(PR_CHECK_REPORT) \
		$(PR_CHECK_JSON) \
		$(CASE_CARD_OUTPUT) \
		$(CASE_CARD_MD) \
		$(CASE_CARD_JSON) \
		$(SELECTED_TESTS_REPORT) \
		$(SELECTED_TESTS_JSON) \
		$(TEST_ENV_FILE) \
		$(CHANGED_FILES_OUTPUT) \
		$(PATCH_PLAN_JSON) \
		$(PATCH_PLAN_MD) \
		$(INVESTIGATION_NOTE_MD) \
		$(INVESTIGATION_PLAN_JSON) \
		$(EVIDENCE_TODO) \
		$(REGRESSION_EVIDENCE_REPORT) \
		$(REGRESSION_EVIDENCE_JSON) \
		$(POST_PATCH_EVIDENCE_FILE) \
		$(POST_PATCH_REGRESSION_EVIDENCE_REPORT) \
		$(POST_PATCH_REGRESSION_EVIDENCE_JSON) \
		$(IMPORTED_EVIDENCE_REPORT) \
		$(FAILURE_ANALYSIS_MD) \
		$(FAILURE_ANALYSIS_JSON) \
		$(WORKFLOW_SMOKE_REPORT_MD) \
		$(WORKFLOW_SMOKE_REPORT_JSON)

clean-evidence:
	rm -f $(EVIDENCE_FILE) $(EVIDENCE_TODO) $(REGRESSION_EVIDENCE_REPORT) $(REGRESSION_EVIDENCE_JSON) $(POST_PATCH_EVIDENCE_FILE) $(POST_PATCH_REGRESSION_EVIDENCE_REPORT) $(POST_PATCH_REGRESSION_EVIDENCE_JSON)
	rm -rf $(EVIDENCE_CANDIDATES_DIR) $(POST_PATCH_EVIDENCE_CANDIDATES_DIR)

clean-context:
	rm -rf $(CONTEXT_PACK_DIR)

clean-spec-change:
	rm -rf $(SPEC_CHANGE_DIR)

clean-patch-apply:
	rm -rf $(PATCH_APPLY_DIR)

clean-patch-execution:
	rm -rf $(PATCH_EXECUTION_DIR)

clean-failure-analysis:
	rm -f $(FAILURE_ANALYSIS_MD) $(FAILURE_ANALYSIS_JSON)

clean-test-runs:
	rm -rf $(TEST_RUN_DIR)

clean-runtime:
	rm -rf $(RUN_DIR)

clean-index:
	rm -rf $(INDEX_DIR)

clean-generated:
	rm -rf ./.generated

clean-all-generated: clean-runtime clean-generated

.PHONY: release-readiness-frozen
release-readiness-frozen:
	@test -n "$(RELEASE_EXPECTED_COMMIT)" && test "$$(git rev-parse HEAD)" = "$(RELEASE_EXPECTED_COMMIT)" || { echo "release candidate commit mismatch"; exit 2; }
	$(PYTHON) scripts/release_readiness.py --root "$(CURDIR)" --wheel "$(RELEASE_WHEEL)" --manifest "$(RELEASE_MANIFEST)" --archive "$(RELEASE_ARCHIVE)" --checksums "$(RELEASE_CHECKSUMS)" --team-trial-plan "$(TEAM_TRIAL_PLAN)" --team-trial-report "$(TEAM_TRIAL_REPORT)" --output "$(RELEASE_READINESS)"
