---
name: doris-regression-evidence
description: Run or inspect targeted Apache Doris Groovy regression evidence collection for one CirroData run and convert results into structured evidence without editing source. This is an explicit compatibility/internal-stage entry point; use it when an operator asks to collect or debug regression evidence alone, and use doris-repair-cycle for the normal end-to-end repair workflow.
---

# Doris Regression Evidence

This compatibility name remains available for explicit stage operation. Use `$doris-repair-cycle` as the default public workflow entry.

## Locate the control plane

Resolve `CIRRODATA_SKILLS_ROOT` in this strict order: (1) accept the existing environment variable only if it contains `Makefile` and `scripts/collect_regression_evidence.py`; (2) otherwise run `cirrodata-skills root` and verify those markers; (3) otherwise walk upward from this resolved `SKILL.md` and verify them. The CLI fallback is required for detached Hermes Skill copies. If all methods fail, stop as `environment_blocked`, require an installed CirroData wheel with `cirrodata-skills` on `PATH`, and do not search unrelated directories. Run Make targets with `make -C "$CIRRODATA_SKILLS_ROOT"`; invoke the script by absolute path under that root. Do not depend on the caller's current directory.

For a direct compatibility-stage invocation, set `RUN_DIR="$CIRRODATA_SKILLS_ROOT/.skill-runs/runs/<run-id>"`. Use only absolute paths derived from it below.

## Purpose

Run Doris Groovy regression tests directly through the Doris regression framework and convert the result into structured evidence for patch planning.

This is the primary evidence collection path for Doris regression cases.

## Tool

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/collect_regression_evidence.py"
```

Current stable version:

```text
2026-07-15-v1.1-artifact-lineage
```

## When to use

Use this skill when:

- A context pack contains candidate `regression-test/suites/**/*.groovy` files.
- The task is a wrong-result, planner, SQL semantics, crash, or regression issue.
- The Agent needs to know whether local candidate regression tests reproduce the issue.
- The task is in `investigation_only` and needs stronger local evidence.

## When not to use

Do not use this skill when:

- The user provides standalone SQL and no Groovy test is involved. Use `collect_sql_evidence.py` instead.
- The Doris regression environment is unavailable.
- The task is documentation-only.
- The task requires only static review and no execution.

## Required inputs

- `--repo-dir`: local Doris repository
- `--context-pack`: `$RUN_DIR/context-pack/context-pack.json`
- `--output-dir`: `$RUN_DIR/evidence-candidates`
- `--output-evidence`: `$RUN_DIR/evidence.yaml`

## Recommended command

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/collect_regression_evidence.py" \
  --repo-dir /path/to/doris \
  --context-pack "$RUN_DIR/context-pack/context-pack.json" \
  --output-dir "$RUN_DIR/evidence-candidates" \
  --output-evidence "$RUN_DIR/evidence.yaml" \
  --max-candidates 5 \
  --runner-cmd 'bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}' \
  --timeout-sec 1800 \
  --force
```

Equivalent Makefile target:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" collect-regression-evidence \
  CIRRODATA_REPO=/path/to/doris \
  REGRESSION_MAX_CANDIDATES=5
```

## Runner placeholder contract

Supported placeholders:

```text
{candidate}      full candidate path, for example regression-test/suites/.../x.groovy
{file_abs}       absolute path to the Groovy file
{suite_name}     suite name without .groovy
{suite_path}     suites/... path without .groovy
{suite_rel}      path under regression-test/suites without .groovy
{suite_dir}      directory under regression-test/suites, with regression-test/suites prefix
{suite_dir_rel}  directory under suites, without regression-test/suites prefix
{repo_dir}       Doris repository path
{output_dir}     evidence output directory
```

For the currently verified Doris runner, prefer:

```bash
bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

## Outputs

```text
$RUN_DIR/evidence-candidates/
├── regression-batch-execution-report.md
├── regression-batch-execution-report.json
└── regression-candidates/
    └── <candidate>/logs/combined.log

$RUN_DIR/evidence.yaml
```

## Status classification

| Runner result | Evidence status | Meaning |
|---|---|---|
| `Test 1 suites, failed 0 suites` | `not_reproduced` | Candidate passed locally. |
| result mismatch / expected-actual mismatch | `reproduced` | Candidate reproduced a wrong-result-like failure. |
| planner/runtime exception | `reproduced_candidate_failure` | Candidate failed, but human review is needed to decide if it is the issue. |
| connection / DB / external dependency / timeout | `environment_missing` | Environment did not support this candidate. |
| `Test 0 suites` | `environment_missing` | Runner selector matched no suite. |
| `Test >1 suites` | `environment_missing` | Runner selector is ambiguous and cannot represent one candidate. |
| dry run | `skipped` | Command was generated but not executed. |

## Safety rules

- `not_reproduced` does not allow patching wrong-result issues.
- `environment_missing` does not allow patching.
- `reproduced_candidate_failure` requires human review.
- Only `reproduced` or `imported_from_issue` may move a wrong-result patch toward `patch_allowed`.
- Never treat return code `0` alone as proof of pass; inspect suite count.

## Failure handling

If all candidates are `not_reproduced`:

- Keep patching blocked.
- Import real issue/CI evidence or add a targeted regression.

If candidates are `environment_missing`:

- Inspect `combined.log`.
- Verify runner command and Doris environment.
- Do not convert environment failures into issue evidence.

If `Test 0 suites` appears:

- Use `-d {suite_dir} -s {suite_name}`.
- Avoid using `{suite_path}` if the local runner does not support it.

## Agent instructions

The Agent must read the Markdown report and evidence YAML before deciding next action.

The Agent must not:

- extract SQL from Groovy as the primary path
- manually simulate the regression DSL
- claim a patch is safe when local candidates are not reproduced
- ignore ambiguous suite selectors
