# Skill: Doris Context Pack

## Purpose

Generate a compact, evidence-aware code and test context pack for a Doris/CirroData task. This lets an Agent read the right files instead of the whole repository.

This skill does not modify source code.

## Tool

```bash
python3 scripts/context_pack.py
```

Current stable version:

```text
2026-07-02-v1.3.2-be-evidence-gated-reading-order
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

- `.skill-runs/patch-plan.json`
- `.generated/repo-index/files.jsonl`
- `.generated/repo-index/symbols.jsonl`
- `.generated/repo-index/tests.jsonl`

Optional:

- changed files
- history index
- evidence file

## Command

```bash
python3 scripts/context_pack.py \
  --repo-dir /path/to/doris \
  --patch-plan .skill-runs/patch-plan.json \
  --index-dir .generated/repo-index \
  --output-dir .skill-runs/context-pack \
  --max-files 24 \
  --snippet-lines 36 \
  --max-production-files 12
```

Equivalent Makefile target:

```bash
make doris-context-pack \
  DORIS_REPO=/path/to/doris
```

## Outputs

```text
.skill-runs/context-pack/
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
