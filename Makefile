# Doris Skill Makefile
#
# Place this file at the project root:
#   cirrodata-skills/Makefile
#
# Directory layout expected:
#   cirrodata-skills/
#   ├── knowledge-map/
#   ├── scripts/
#   │   ├── validate_knowledge_map.py
#   │   ├── route_request.py
#   │   ├── pr_check.py
#   │   └── doris_agent_cli.py
#   └── examples/
#
# Team usage:
#   make validate DORIS_REPO=/path/to/apache/doris
#   make doris-route QUERY="修复 Nereids 下 count distinct 查询结果错误"
#   make doris-pr-check DORIS_REPO=/path/to/apache/doris QUERY="修复 Nereids 下 count distinct 查询结果错误"

PYTHON ?= python3
DORIS_REPO ?= $(shell pwd)/../doris
BASE_REF ?= origin/branch-3.1
KNOWLEDGE_MAP_DIR ?= ./knowledge-map
REPORT_DIR ?= ./scripts
FORMAT ?= markdown
QUERY ?=
STRICT ?= 0
TEST_REPORT ?=
PR_DESCRIPTION ?=
CHANGED_FILES ?=
DIFF_FILE ?=

.PHONY: help validate validate-strict validate-no-repo doris-route doris-pr-check doris-pr-check-files doris-pr-check-diff clean-reports

help:
	@echo "Doris Skill commands"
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
	@echo "  make doris-pr-check-files CHANGED_FILES=/tmp/changed-files.txt QUERY=\"...\""
	@echo "  make doris-pr-check-diff DIFF_FILE=/tmp/patch.diff QUERY=\"...\""
	@echo ""
	@echo "Agent CLI equivalent:"
	@echo "  $(PYTHON) scripts/doris_agent_cli.py /doris-pr-check --repo-dir /path/to/apache/doris --query \"...\""

validate:
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--report $(REPORT_DIR)/validation-report.md

validate-strict:
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--report $(REPORT_DIR)/validation-report.md \
		--strict

validate-no-repo:
	$(PYTHON) scripts/validate_knowledge_map.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--report $(REPORT_DIR)/validation-report.md

doris-route:
	$(PYTHON) scripts/route_request.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--query "$(QUERY)" \
		--format $(FORMAT) \
		--output $(REPORT_DIR)/route-report.md

doris-pr-check: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--repo-dir $(DORIS_REPO) \
		--base-ref $(BASE_REF) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		--format $(FORMAT) \
		--output $(REPORT_DIR)/pr-check-report.md

doris-pr-check-files: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--changed-files-file $(CHANGED_FILES) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		--format $(FORMAT) \
		--output $(REPORT_DIR)/pr-check-report.md

doris-pr-check-diff: validate
	$(PYTHON) scripts/pr_check.py \
		--knowledge-map-dir $(KNOWLEDGE_MAP_DIR) \
		--diff-file $(DIFF_FILE) \
		--query "$(QUERY)" \
		$(if $(TEST_REPORT),--test-report-file $(TEST_REPORT),) \
		$(if $(PR_DESCRIPTION),--pr-description-file $(PR_DESCRIPTION),) \
		--format $(FORMAT) \
		--output $(REPORT_DIR)/pr-check-report.md

clean-reports:
	rm -f $(REPORT_DIR)/validation-report.md \
		$(REPORT_DIR)/route-report.md \
		$(REPORT_DIR)/pr-check-report.md
