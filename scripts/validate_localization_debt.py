#!/usr/bin/env python3
"""Prevent declarative localization logic from drifting back into Python."""
from __future__ import annotations

import argparse
import ast
from pathlib import Path


VERSION = "2026-09-10-v1-localization-debt-budget"
PATH_PREFIXES = ("fe/", "be/", "regression-test/")
PATH_LITERAL_BUDGETS = {
    "scripts/context_pack.py": 29,
    "scripts/patch_planner.py": 26,
    "scripts/apply_patch_plan.py": 29,
}
FORBIDDEN_NAMES = {"PRODUCTION_EXPANSION_PATHS", "REMOVED_INLINE_PRODUCTION_PATHS"}


def source_debt(path: Path) -> tuple[int, int, set[str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    path_literals = sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith(PATH_PREFIXES)
    )
    constructors = sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "RootCauseHypothesis"
    )
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return path_literals, constructors, names & FORBIDDEN_NAMES


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for relative, budget in PATH_LITERAL_BUDGETS.items():
        count, constructors, forbidden = source_debt(root / relative)
        if count > budget:
            errors.append(f"{relative}: localization path literal debt increased: {count} > {budget}")
        if relative.endswith("patch_planner.py") and constructors:
            errors.append(f"{relative}: RootCauseHypothesis constructor branches must remain zero, found {constructors}")
        for name in sorted(forbidden):
            errors.append(f"{relative}: forbidden inline localization table remains: {name}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0
    errors = validate(Path(args.root).resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Localization debt gate valid: Python path literals did not increase; hypothesis branches=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
