# Doris Skill Makefile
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
#   make validate DORIS_REPO=/path/to/apache/doris
#   make doris-route QUERY="修复 Nereids 下 count distinct 查询结果错误"
#   make doris-pr-check DORIS_REPO=/path/to/apache/doris QUERY="修复 Nereids 下 count distinct 查询结果错误"
#   make repo-index DORIS_REPO=/path/to/apache/doris
#   make select-tests-from-diff DORIS_REPO=/path/to/apache/doris QUERY="修复 Nereids 下 count distinct 查询结果错误"
#
# Output policy:
#   Runtime reports are written to .skill-runs/ by default.
#   Do not write generated reports into scripts/.

PYTHON ?= python3
DORIS_REPO ?= $(shell pwd)/../doris
BASE_REF ?= origin/branch-3.1
KNOWLEDGE_MAP_DIR ?= ./knowledge-map
RUN_DIR ?= ./.skill-runs
INDEX_DIR ?= ./.generated/repo-index
FORMAT ?= markdown
QUERY ?=
STRICT ?= 0
TEST_REPORT ?=
PR_DESCRIPTION ?=
REVIEW_COMMENTS ?=
CHANGED_FILES ?=
DIFF_FILE ?=
TITLE ?= Doris development case
SOURCE_TYPE ?= unknown
CASE_ID ?= doris-case-card
MAX_COMMITS ?= 2000
MIN_SUPPORT ?= 2
HISTORY_SINCE ?=

VALIDATION_REPORT ?= $(RUN_DIR)/validation-report.md
ROUTE_REPORT ?= $(RUN_DIR)/route-report.md
PR_CHECK_REPORT ?= $(RUN_DIR)/pr-check-report.md
CASE_CARD_OUTPUT ?= $(RUN_DIR)/case-card.yaml
SELECTED_TESTS_REPORT ?= $(RUN_DIR)/selected-tests.md
SELECTED_TESTS_JSON ?= $(RUN_DIR)/selected-tests.json
TEST_RUN_DIR ?= $(RUN_DIR)/test-runs
TEST_TIERS ?= fast
TEST_TIMEOUT_SEC ?= 1200
TEST_MAX_TESTS ?= 3
TEST_ENV_FILE ?= $(RUN_DIR)/test-env.sh
TEST_EXECUTION_REPORT ?= $(TEST_RUN_DIR)/test-execution-report.json
CHANGED_FILES_OUTPUT ?= $(RUN_DIR)/changed-files.txt
HISTORY_SUMMARY ?= $(INDEX_DIR)/history-summary.json
HISTORY_REPORT ?= $(INDEX_DIR)/history-test-map-report.md

.PHONY: help prepare-run-dir prepare-index-dir validate validate-strict validate-no-repo \
	doris-route doris-pr-check doris-pr-check-files doris-pr-check-diff \
	doris-case-card repo-index repo-index-ast history-index select-tests select-tests-from-diff \
	select-tests-json test-env run-selected-tests run-selected-tests-dry-run clean-reports clean-index show-reports

help:
	@echo "Doris Skill commands"
	@echo ""
	@echo "Runtime output directory: $(RUN_DIR)"
	@echo ""
	@echo "Validation:"
	@echo "  make validate DORIS_REPO=/path/to/apache/doris"
	@echo "  make validate-strict DORIS_REPO=/path/to/apache/doris"
	@echo "  make validate-no-repo"
	@echo ""
	@echo "Routing:"
	@echo "  make doris-route QUERY=\"修复 Nereids 下 count distinct 查询结果错误\""
	@echo ""
	@echo "PR check:"
	@echo "  make doris-pr-check DORIS_REPO=/path/to/apache/doris BASE_REF=origin/branch-3.1 QUERY=\"...\""
	@echo "    Includes $(TEST_EXECUTION_REPORT) when present."
	@echo "  make doris-pr-check-files CHANGED_FILES=/tmp/changed-files.txt QUERY=\"...\""
	@echo "  make doris-pr-check-diff DIFF_FILE=/tmp/patch.diff QUERY=\"...\""
	@echo ""
	@echo "Case card:"
	@echo "  make doris-case-card QUERY=\"...\" TITLE=\"Fix xxx\" SOURCE_TYPE=bugfix CASE_ID=fix-xxx"
	@echo ""
	@echo "Repo index and test selection:"
	@echo "  make repo-index DORIS_REPO=/path/to/apache/doris"
	@echo "  make repo-index-ast DORIS_REPO=/path/to/apache/doris"
	@echo "  make history-index DORIS_REPO=/path/to/apache/doris MAX_COMMITS=2000 MIN_SUPPORT=2"
	@echo "  make select-tests QUERY=\"修复 Nereids 下 count distinct 查询结果错误\""
	@echo "  make select-tests-from-diff DORIS_REPO=/path/to/apache/doris BASE_REF=origin/branch-3.1 QUERY=\"...\""
	@echo "  make select-tests-json QUERY=\"...\""
	@echo ""
	@echo "Test execution:"
	@echo "  export JAVA_HOME=/path/to/jdk17"
	@echo "  make test-env"
	@echo "  make run-selected-tests-dry-run DORIS_REPO=/path/to/apache/doris TEST_TIERS=fast"
	@echo "  make run-selected-tests DORIS_REPO=/path/to/apache/doris TEST_TIERS=fast TEST_MAX_TESTS=1"
	@echo ""
	@echo "Reports:"
	@echo "  validation: $(VALIDATION_REPORT)"
	@echo "  route:      $(ROUTE_REPORT)"
	@echo "  pr-check:   $(PR_CHECK_REPORT)"
	@echo "  case-card:  $(CASE_CARD_OUTPUT)"
	@echo "  tests:      $(SELECTED_TESTS_REPORT)"
	@echo "  tests-json: $(SELECTED_TESTS_JSON)"
	@echo "  test-run:   $(TEST_EXECUTION_REPORT)"
	@echo "  repo-index: $(INDEX_DIR)"
	@echo "  history:    $(HISTORY_REPORT)"
	@echo ""
	@echo "Agent CLI equivalent:"
	@echo "  $(PYTHON) scripts/doris_agent_cli.py /doris-pr-check --repo-dir /path/to/apache/doris --query \"...\""

prepare-run-dir:
	@mkdir -p $(RUN_DIR)

prepare-index-dir:
	@mkdir -p $(INDEX_DIR)

validate: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--report $(VALIDATION_REPORT)

validate-strict: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--report $(VALIDATION_REPORT) \
		--strict

validate-no-repo: prepare-run-dir
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--report $(VALIDATION_REPORT)

doris-route: prepare-run-dir
	$(PYTHON) scripts/route_request.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--query "$(QUERY)" \
		--format $(FORMAT) \
		--output $(ROUTE_REPORT)

doris-pr-check: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--base-ref $(BASE_REF) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT)

doris-pr-check-files: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--changed-files-file $(CHANGED_FILES) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT)

doris-pr-check-diff: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--diff-file $(DIFF_FILE) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(wildcard $(TEST_EXECUTION_REPORT)),--test-execution-report $(TEST_EXECUTION_REPORT),) \
		--format $(FORMAT) \
		--output $(PR_CHECK_REPORT)

# Generate a local case card from the latest route/pr-check outputs.
# By default the result is a runtime artifact under .skill-runs/.
# After human review, copy accepted cards to examples/case-cards/.
doris-case-card: prepare-run-dir
	$(PYTHON) scripts/case_card.py \
		--route-report $(ROUTE_REPORT) \
		--pr-check-report $(PR_CHECK_REPORT) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(REVIEW_COMMENTS),--review-comments-file $(REVIEW_COMMENTS),) \
		$(if $(CHANGED_FILES),--changed-files-file $(CHANGED_FILES),) \
		--query "$(QUERY)" \
		--title "$(TITLE)" \
		--source-type "$(SOURCE_TYPE)" \
		--output $(CASE_CARD_OUTPUT)


# Build a lightweight repository index used by dynamic context/test selection.
# Output is written to .generated/repo-index by default and should not be committed.
repo-index: prepare-index-dir
	$(PYTHON) scripts/build_repo_index.py \
		--repo-dir $(DORIS_REPO) \
		--output-dir $(INDEX_DIR)

# Build repository index with optional tree-sitter AST enhancement.
# Requires optional dependencies, for example:
#   python3 -m pip install tree-sitter tree-sitter-language-pack
repo-index-ast: prepare-index-dir
	$(PYTHON) scripts/build_repo_index.py \
		--repo-dir $(DORIS_REPO) \
		--output-dir $(INDEX_DIR) \
		--enable-tree-sitter

# Build git-history co-change index for dynamic test selection.
# Output is written under $(INDEX_DIR):
#   history-test-map.jsonl, history-file-test-map.jsonl, history-summary.json, history-test-map-report.md
history-index: prepare-index-dir
	$(PYTHON) scripts/build_history_index.py \
		--repo-dir $(DORIS_REPO) \
		--output-dir $(INDEX_DIR) \
		--max-commits $(MAX_COMMITS) \
		--min-support $(MIN_SUPPORT) \
		$(if $(HISTORY_SINCE),--since "$(HISTORY_SINCE)",)

# Select tests using the existing repository index and optional query text.
# Run `make repo-index` first when the index is missing or stale.
select-tests: prepare-run-dir
	$(PYTHON) scripts/select_tests.py \
		--index-dir $(INDEX_DIR) \
		--query "$(QUERY)" \
		--format markdown \
		--output $(SELECTED_TESTS_REPORT)

# Capture changed files from the current branch, then select tests from the index.
select-tests-from-diff: prepare-run-dir
	git -C $(DORIS_REPO) diff --name-only $(BASE_REF)...HEAD > $(CHANGED_FILES_OUTPUT)
	$(PYTHON) scripts/select_tests.py \
		--index-dir $(INDEX_DIR) \
		--changed-files-file $(CHANGED_FILES_OUTPUT) \
		--query "$(QUERY)" \
		--format markdown \
		--output $(SELECTED_TESTS_REPORT)

# Generate JSON selected-test plan for run_selected_tests.py.
# This uses $(CHANGED_FILES_OUTPUT) when it exists; run select-tests-from-diff first for diff-based selection.
select-tests-json: prepare-run-dir
	$(PYTHON) scripts/select_tests.py 		--index-dir $(INDEX_DIR) 		$(if $(wildcard $(CHANGED_FILES_OUTPUT)),--changed-files-file $(CHANGED_FILES_OUTPUT),) 		--query "$(QUERY)" 		--format json 		--output $(SELECTED_TESTS_JSON)

# Write a reusable test execution environment file.
# Export JAVA_HOME before running this target, for example:
#   export JAVA_HOME=/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home
#   make test-env
test-env: prepare-run-dir
	@if [ -z "$(JAVA_HOME)" ]; then 		echo "ERROR: JAVA_HOME is empty. Please export JAVA_HOME before running make test-env."; 		exit 2; 	fi
	@echo "export JAVA_HOME=$(JAVA_HOME)" > $(TEST_ENV_FILE)
	@echo 'export PATH=$$JAVA_HOME/bin:$$PATH' >> $(TEST_ENV_FILE)
	@echo "Test env written to $(TEST_ENV_FILE)"

# Dry-run selected tests without executing commands.
run-selected-tests-dry-run: prepare-run-dir
	$(PYTHON) scripts/run_selected_tests.py 		--repo-dir $(DORIS_REPO) 		--selected-tests-file $(SELECTED_TESTS_JSON) 		--tier $(TEST_TIERS) 		--output-dir $(TEST_RUN_DIR) 		--timeout-sec $(TEST_TIMEOUT_SEC) 		--max-tests $(TEST_MAX_TESTS) 		--env-file $(TEST_ENV_FILE) 		--dry-run

# Execute selected tests from $(SELECTED_TESTS_JSON).
# Defaults are conservative: fast tier, max 3 tests, 1200 seconds per command.
run-selected-tests: prepare-run-dir
	$(PYTHON) scripts/run_selected_tests.py 		--repo-dir $(DORIS_REPO) 		--selected-tests-file $(SELECTED_TESTS_JSON) 		--tier $(TEST_TIERS) 		--output-dir $(TEST_RUN_DIR) 		--timeout-sec $(TEST_TIMEOUT_SEC) 		--max-tests $(TEST_MAX_TESTS) 		--env-file $(TEST_ENV_FILE)

show-reports:
	@echo "Validation report: $(VALIDATION_REPORT)"
	@echo "Route report:      $(ROUTE_REPORT)"
	@echo "PR check report:   $(PR_CHECK_REPORT)"
	@echo "Case card:         $(CASE_CARD_OUTPUT)"
	@echo "Selected tests:    $(SELECTED_TESTS_REPORT)"
	@echo "Selected tests JSON: $(SELECTED_TESTS_JSON)"
	@echo "Test execution:    $(TEST_EXECUTION_REPORT)"
	@echo "Changed files:     $(CHANGED_FILES_OUTPUT)"
	@echo "Repo index dir:    $(INDEX_DIR)"
	@echo "History summary:   $(HISTORY_SUMMARY)"
	@echo "History report:    $(HISTORY_REPORT)"

clean-reports:
	rm -f $(VALIDATION_REPORT) 		$(ROUTE_REPORT) 		$(PR_CHECK_REPORT) 		$(CASE_CARD_OUTPUT) 		$(SELECTED_TESTS_REPORT) 		$(SELECTED_TESTS_JSON) 		$(TEST_ENV_FILE) 		$(CHANGED_FILES_OUTPUT)
	rm -rf $(TEST_RUN_DIR)

clean-index:
	rm -rf $(INDEX_DIR)
