#!/usr/bin/env python3
"""Reject localization routing regressions against a frozen evaluation report."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


VERSION = "2026-10-21-v1.4-tests-and-immutability-gate"
REPORT_SCHEMA = "cirrodata.localization-evaluation-report/v1"
COMPARISON_SCHEMA = "cirrodata.localization-non-regression/v1"
REQUIREMENTS = Path(__file__).resolve().parents[1] / 'evaluation/baselines/0.16.1/non-regression-requirements.json'


def read_report(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("schema_version") != REPORT_SCHEMA:
        raise ValueError(f"unsupported evaluation report: {path}")
    return value


def by_case(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("case_id")): item
        for item in report.get("case_results") or []
        if isinstance(item, dict) and item.get("case_id")
    }


def compare(baseline: dict[str, Any], current: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if current.get("status") not in {"evaluated", "accepted"} or current.get("errors"):
        errors.append("current evaluation report is not successful")
    if baseline.get("dataset_id") != current.get("dataset_id"):
        errors.append("baseline and current reports use different dataset_id values")
    provenance = current.get("provenance") if isinstance(current.get("provenance"), dict) else {}
    repository = provenance.get("repository") if isinstance(provenance.get("repository"), dict) else {}
    if len(provenance.get("control_plane_commits") or []) != 1:
        errors.append("current report must bind exactly one control-plane commit")
    if len(provenance.get("localization_rules_sha256") or []) != 1:
        errors.append("current report must bind exactly one localization-rules hash")
    if not provenance.get("dataset_sha256"):
        errors.append("current report is missing the dataset hash")
    if not repository.get("project") or not repository.get("base_ref"):
        errors.append("current report is missing the repository project or base ref")
    baseline_cases = by_case(baseline)
    current_cases = by_case(current)
    if len(current_cases) != len(current.get('case_results') or []):
        errors.append('current report contains duplicate or invalid case identities')
    missing = sorted(set(baseline_cases) - set(current_cases))
    if missing:
        errors.append(f"current report is missing baseline cases: {', '.join(missing)}")
    added = sorted(set(current_cases) - set(baseline_cases))
    if added:
        errors.append(f"current report contains cases outside the frozen baseline: {', '.join(added)}")
    for case_id in sorted(set(baseline_cases) & set(current_cases)):
        before = baseline_cases[case_id]
        after = current_cases[case_id]
        for field in ('required_tests_exact', 'worktree_unchanged_before_executor'):
            if before.get(field) is True and after.get(field) is not True:
                errors.append(f'{case_id}: {field} regressed or is unobserved')
        if before.get("root_cause_group_recalled") is True and after.get("root_cause_group_recalled") is not True:
            errors.append(f"{case_id}: root-cause group recall regressed")
        before_unrelated = len(before.get("unrelated_allowed_files") or [])
        after_unrelated = len(after.get("unrelated_allowed_files") or [])
        if after_unrelated > before_unrelated:
            errors.append(
                f"{case_id}: unrelated allowed files increased from {before_unrelated} to {after_unrelated}"
            )
    before_metrics = baseline.get("metrics") or {}
    after_metrics = current.get("metrics") or {}
    for metric in ('required_tests_exact_rate', 'pre_executor_immutability_rate'):
        if metric in before_metrics and (
                not isinstance(after_metrics.get(metric), (int, float))
                or after_metrics[metric] < before_metrics[metric]):
            errors.append(f'cohort {metric} regressed or is unobserved')
    # Older frozen baselines did not contain these metrics. The current
    # development contract requires them explicitly without rewriting history.
    requirements = json.loads(REQUIREMENTS.read_text())
    if requirements.get('schema_version') != 'cirrodata.non-regression-requirements/v1':
        raise ValueError('unsupported supplemental non-regression requirements')
    if current.get('dataset_id') == requirements['dataset_id']:
        for metric, minimum in requirements['minimum_metrics'].items():
            observed = after_metrics.get(metric)
            if type(observed) not in (int, float) or observed < minimum:
                errors.append(f'development cohort requires {metric}>={minimum}')
        for case in current_cases.values():
            for field in requirements['required_case_flags']:
                if case.get(field) is not True:
                    errors.append(f'{case.get("case_id")}: development cohort requires {field}=true')
    if float(after_metrics.get("root_cause_group_recall") or 0) < float(
        before_metrics.get("root_cause_group_recall") or 0
    ):
        errors.append("cohort root_cause_group_recall regressed")
    if int(after_metrics.get("unrelated_allowed_files") or 0) > int(
        before_metrics.get("unrelated_allowed_files") or 0
    ):
        errors.append("cohort unrelated_allowed_files increased")
    return errors


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def comparison_report(
    baseline_path: Path,
    current_path: Path,
    baseline: dict[str, Any],
    current: dict[str, Any],
    errors: list[str],
) -> dict[str, Any]:
    baseline_cases = by_case(baseline)
    current_cases = by_case(current)
    cases = []
    for case_id in sorted(set(baseline_cases) | set(current_cases)):
        before = baseline_cases.get(case_id) or {}
        after = current_cases.get(case_id) or {}
        cases.append({
            "case_id": case_id,
            "baseline_root_cause_group_recalled": before.get("root_cause_group_recalled"),
            "current_root_cause_group_recalled": after.get("root_cause_group_recalled"),
            "baseline_unrelated_allowed_files": before.get("unrelated_allowed_files") or [],
            "current_unrelated_allowed_files": after.get("unrelated_allowed_files") or [],
        })
    return {
        "schema_version": COMPARISON_SCHEMA,
        "comparator_version": VERSION,
        "status": "passed" if not errors else "blocked",
        "baseline_report_sha256": file_sha256(baseline_path),
        "current_report_sha256": file_sha256(current_path),
        "current_provenance": current.get("provenance") or {},
        "supplemental_requirements_sha256": file_sha256(REQUIREMENTS),
        "cases": cases,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        baseline = read_report(args.baseline)
        current = read_report(args.current)
        errors = compare(baseline, current)
        report = comparison_report(args.baseline, args.current, baseline, current, errors)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Localization non-regression gate passed")
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
