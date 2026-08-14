---
name: doris-context-pack
description: Generate or inspect the bounded evidence-aware source and test context pack for one CirroData Doris run without modifying source. This is an explicit compatibility/internal-stage entry point; use it when an operator asks to run, debug, or review context selection by itself, and use doris-repair-cycle for the normal end-to-end repair workflow.
---

# Doris Context Pack

This compatibility name remains available for explicit stage operation. Use `$doris-repair-cycle` as the default public workflow entry.

## Locate the control plane

Resolve `CIRRODATA_SKILLS_ROOT` in this strict order: (1) accept the existing environment variable only if it contains `Makefile` and `scripts/context_pack.py`; (2) otherwise run `cirrodata-skills root` and verify those markers; (3) otherwise walk upward from this resolved `SKILL.md` and verify them. The CLI fallback is required for detached Hermes Skill copies. If all methods fail, stop as `environment_blocked`, require an installed CirroData wheel with `cirrodata-skills` on `PATH`, and do not search unrelated directories. Run Make targets with `make -C "$CIRRODATA_SKILLS_ROOT"`; invoke the script by absolute path under that root. Do not depend on the caller's current directory.

For a direct compatibility-stage invocation, set `RUN_DIR="$CIRRODATA_SKILLS_ROOT/.skill-runs/runs/<run-id>"` and `INDEX_DIR="$CIRRODATA_SKILLS_ROOT/.generated/repo-index"`. Use only those absolute paths below.

## Purpose

Generate a compact, evidence-aware code and test context pack for a Doris/CirroData task. This lets an Agent read the right files instead of the whole repository.

This skill does not modify source code.

## Tool

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/context_pack.py"
```

Current stable version:

```text
2026-08-05-v1.11-short-callable-routing
```

## When to use

Use this skill after `patch_planner.py` has generated a patch plan.

Use it when:

- the Agent needs code context
- regression candidates are needed
- evidence gaps must be translated into reading order
- patch planning needs production/test context

## Inputs

Required:

- `$RUN_DIR/patch-plan.json`
- `$INDEX_DIR/files.jsonl`
- `$INDEX_DIR/symbols.jsonl`
- `$INDEX_DIR/tests.jsonl`

Optional:

- changed files
- history index
- evidence file

## Command

```bash
python3 "$CIRRODATA_SKILLS_ROOT/scripts/context_pack.py" \
  --repo-dir /path/to/doris \
  --patch-plan "$RUN_DIR/patch-plan.json" \
  --index-dir "$INDEX_DIR" \
  --output-dir "$RUN_DIR/context-pack" \
  --max-files 24 \
  --snippet-lines 36 \
  --max-production-files 12
```

Equivalent Makefile target:

```bash
make -C "$CIRRODATA_SKILLS_ROOT" cirrodata-context-pack \
  CIRRODATA_REPO=/path/to/doris
```

## Outputs

```text
$RUN_DIR/context-pack/
├── context-pack.json
├── context-pack.md
└── snippets/
```

## Context selection principles

The context pack should prefer:

1. direct regression tests
2. direct SQL hint / rule matches
3. high-confidence FE production candidates
4. supporting implementation files
5. BE runtime files only when BE evidence exists

For wrong-result Nereids issues, the pack should keep BE runtime candidates deferred unless evidence indicates BE involvement.

## Agent reading order

The Agent must follow the recommended reading order in `context-pack.md`.

For example:

```text
1. direct regression test
2. suspected rule class
3. related rewrite rule
4. planner strategy or implementation bridge
5. runtime support only if evidence-backed
```

## Agent rules

The Agent must:

- Use `context-pack.md` as the main reading guide.
- Use snippets to decide whether full-file reading is needed.
- Treat selected production candidates as patch boundary inputs, not automatic edit permission.
- Prefer direct hint matches over broad semantic matches.

The Agent must not:

- Read or patch the whole repository.
- Treat low-confidence BE candidates as primary patch targets.
- Ignore evidence gaps listed in the context pack.
- Use approx-count-distinct tests as primary evidence for exact count-distinct issues unless justified.

## Relationship to patch planner

`context_pack.py` consumes `patch-plan.json`. It should not override patch permission.

If `patch_permission.status = investigation_only`, the context pack should support investigation and evidence collection, not patching.

## Relationship to regression evidence

Regression candidate paths from the context pack are consumed by `collect_regression_evidence.py`.

For Groovy tests, the primary evidence path is direct regression runner execution, not SQL extraction.
