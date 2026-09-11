#!/usr/bin/env python3
"""Evaluate frozen localization predictions without exposing labels to Candidate runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml


VERSION = "2026-09-10-v1.2-dataset-tier-lifecycle"
ROOT = Path(__file__).resolve().parents[1]
DATASET_SCHEMA = "cirrodata.localization-dataset/v1"
INPUT_SCHEMA = "cirrodata.localization-input/v1"
LABEL_SCHEMA = "cirrodata.localization-ground-truth/v1"
PREDICTION_SCHEMA = "cirrodata.localization-prediction/v1"
REPORT_SCHEMA = "cirrodata.localization-evaluation-report/v1"


class EvaluationError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_mapping(path: Path) -> dict[str, Any]:
    try:
        if path.suffix.lower() == ".json":
            value = json.loads(path.read_text(encoding="utf-8"))
        else:
            value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, yaml.YAMLError) as exc:
        raise EvaluationError(f"cannot read structured file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise EvaluationError(f"structured file must contain an object: {path}")
    return value


def strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(str(item).strip() for item in value if str(item).strip()))


def safe_child(root: Path, value: str, label: str) -> Path:
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise EvaluationError(f"{label} escapes its configured root: {value}") from exc
    return candidate


def roots_overlap(left: Path, right: Path) -> bool:
    left = left.resolve()
    right = right.resolve()
    try:
        left.relative_to(right)
        return True
    except ValueError:
        pass
    try:
        right.relative_to(left)
        return True
    except ValueError:
        return False


def ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def validate_source_artifacts(case_id: str, value: dict[str, Any], source_root: Path) -> list[str]:
    artifacts = value.get("source_artifacts")
    if artifacts is None:
        return []
    if not isinstance(artifacts, list) or not artifacts:
        return [f"{case_id}: source_artifacts must be a non-empty array when declared"]
    errors: list[str] = []
    for index, item in enumerate(artifacts):
        if not isinstance(item, dict):
            errors.append(f"{case_id}: source_artifacts[{index}] must be an object")
            continue
        path_value = str(item.get("path") or "")
        expected = str(item.get("sha256") or "").lower()
        try:
            target = safe_child(source_root, path_value, f"{case_id} source artifact")
        except EvaluationError as exc:
            errors.append(str(exc))
            continue
        if not target.is_file():
            errors.append(f"{case_id}: source artifact is missing: {path_value}")
        elif len(expected) != 64 or any(char not in "0123456789abcdef" for char in expected):
            errors.append(f"{case_id}: source artifact has invalid SHA-256: {path_value}")
        elif sha256(target) != expected:
            errors.append(f"{case_id}: source artifact SHA-256 mismatch: {path_value}")
    return errors


def validate_input(case_id: str, value: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if value.get("schema_version") != INPUT_SCHEMA:
        errors.append(f"{case_id}: unsupported input schema")
    if value.get("case_id") != case_id:
        errors.append(f"{case_id}: input case_id mismatch")
    allowed = {"schema_version", "case_id", "issue_ref", "description", "reproduction", "source_policy"}
    leaked = sorted(set(value) - allowed)
    if leaked:
        errors.append(f"{case_id}: input contains evaluator-only keys: {', '.join(leaked)}")
    policy = value.get("source_policy") if isinstance(value.get("source_policy"), dict) else {}
    if policy.get("historical_patch_available") is not False or policy.get("labels_available") is not False:
        errors.append(f"{case_id}: input source policy does not exclude historical patches and labels")
    if not str(value.get("description") or "").strip() or not isinstance(value.get("reproduction"), dict):
        errors.append(f"{case_id}: input requires description and reproduction")
    return errors


def validate_prediction(case_id: str, value: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if value.get("schema_version") != PREDICTION_SCHEMA:
        errors.append(f"{case_id}: unsupported prediction schema")
    if value.get("case_id") != case_id:
        errors.append(f"{case_id}: prediction case_id mismatch")
    policy = value.get("source_policy") if isinstance(value.get("source_policy"), dict) else {}
    if policy.get("labels_read_before_prediction") is not False:
        errors.append(f"{case_id}: prediction does not attest label isolation")
    if policy.get("historical_patch_used") is not False:
        errors.append(f"{case_id}: prediction used or failed to exclude a historical patch")
    manifest = value.get("manifest") if isinstance(value.get("manifest"), dict) else {}
    if manifest.get("decision") not in {"resolved", "ambiguous", "insufficient", "legacy_resolved"}:
        errors.append(f"{case_id}: invalid localization decision")
    if not isinstance(manifest.get("allowed_files"), list) or not isinstance(manifest.get("required_tests"), list):
        errors.append(f"{case_id}: prediction requires manifest allowed_files and required_tests")
    if manifest.get("worktree_unchanged_before_executor") is not True:
        errors.append(f"{case_id}: pre-executor worktree immutability is not attested")
    return errors


def validate_label(case_id: str, value: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if value.get("schema_version") != LABEL_SCHEMA:
        errors.append(f"{case_id}: unsupported ground-truth schema")
    if value.get("case_id") != case_id:
        errors.append(f"{case_id}: ground-truth case_id mismatch")
    groups = value.get("root_cause_groups")
    if not isinstance(groups, list) or not groups:
        errors.append(f"{case_id}: at least one root-cause group is required")
    else:
        for group in groups:
            if not isinstance(group, dict) or not group.get("group_id") or not strings(group.get("required_files")):
                errors.append(f"{case_id}: invalid root-cause group")
    if not isinstance(value.get("expected_domain"), dict):
        errors.append(f"{case_id}: expected_domain is required")
    if not isinstance(value.get("required_tests"), list):
        errors.append(f"{case_id}: required_tests must be an array")
    return errors


def score_case(case_id: str, prediction: dict[str, Any], label: dict[str, Any]) -> dict[str, Any]:
    manifest = prediction.get("manifest") or {}
    context = prediction.get("context") or {}
    outcome = prediction.get("outcome") or {}
    allowed = set(strings(manifest.get("allowed_files")))
    predicted_tests = set(strings(manifest.get("required_tests")))
    expected_tests = set(strings(label.get("required_tests")))
    groups = label.get("root_cause_groups") or []
    matched_group: dict[str, Any] | None = None
    authorized_union: set[str] = set()
    for group in groups:
        if not isinstance(group, dict):
            continue
        required = set(strings(group.get("required_files")))
        companions = set(strings(group.get("allowed_companions")))
        authorized_union.update(required | companions)
        if matched_group is None and required and required.issubset(allowed):
            matched_group = group
    authorized = authorized_union
    if matched_group is not None:
        authorized = set(strings(matched_group.get("required_files"))) | set(strings(matched_group.get("allowed_companions")))
    unrelated = sorted(allowed - authorized)
    test_intersection = predicted_tests & expected_tests
    environment_ready = label.get("environment_ready") is True
    return {
        "case_id": case_id,
        "split": label.get("split"),
        "localization_decision": manifest.get("decision"),
        "matched_root_cause_group": str((matched_group or {}).get("group_id") or ""),
        "root_cause_group_recalled": matched_group is not None,
        "allowed_files": sorted(allowed),
        "unrelated_allowed_files": unrelated,
        "required_tests": sorted(expected_tests),
        "predicted_tests": sorted(predicted_tests),
        "required_tests_exact": predicted_tests == expected_tests,
        "required_test_precision": ratio(len(test_intersection), len(predicted_tests)),
        "required_test_recall": ratio(len(test_intersection), len(expected_tests)),
        "blocker_correct": str(outcome.get("blocker_category") or "none") == str(label.get("expected_blocker_category") or "none"),
        "verification_status_correct": str(outcome.get("final_verification_status") or "") == str(label.get("final_verification_status") or ""),
        "worktree_unchanged_before_executor": manifest.get("worktree_unchanged_before_executor") is True,
        "environment_ready": environment_ready,
        "expected_layer": str((label.get("expected_domain") or {}).get("layer") or ""),
        "compile_passed": outcome.get("compile_status") == "passed" if environment_ready else None,
        "targeted_regression_passed": outcome.get("targeted_regression_status") == "passed" if environment_ready else None,
        "context_production_files": len(strings(context.get("production_files"))),
        "context_total_bytes": context.get("total_bytes") if isinstance(context.get("total_bytes"), int) else None,
    }


def aggregate(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    ready = [item for item in results if item["environment_ready"]]
    byte_values = [item["context_total_bytes"] for item in results if item["context_total_bytes"] is not None]
    return {
        "cases": total,
        "root_cause_group_recall": ratio(sum(item["root_cause_group_recalled"] for item in results), total),
        "unrelated_allowed_files": sum(len(item["unrelated_allowed_files"]) for item in results),
        "required_tests_exact_rate": ratio(sum(item["required_tests_exact"] for item in results), total),
        "blocker_accuracy": ratio(sum(item["blocker_correct"] for item in results), total),
        "verification_status_accuracy": ratio(sum(item["verification_status_correct"] for item in results), total),
        "pre_executor_immutability_rate": ratio(sum(item["worktree_unchanged_before_executor"] for item in results), total),
        "environment_ready_cases": len(ready),
        "ready_compile_pass_rate": ratio(sum(item["compile_passed"] is True for item in ready), len(ready)),
        "ready_regression_pass_rate": ratio(sum(item["targeted_regression_passed"] is True for item in ready), len(ready)),
        "context_bytes_recorded_cases": len(byte_values),
        "context_bytes_recorded_rate": ratio(len(byte_values), total),
        "mean_context_bytes": round(sum(byte_values) / len(byte_values), 2) if byte_values else None,
    }


def acceptance_errors(metrics: dict[str, Any], thresholds: dict[str, Any]) -> list[str]:
    checks = {
        "root_cause_group_recall": metrics["root_cause_group_recall"] >= float(thresholds.get("root_cause_group_recall_min", 1.0)),
        "unrelated_allowed_files": metrics["unrelated_allowed_files"] <= int(thresholds.get("unrelated_allowed_files_max", 0)),
        "required_tests_exact_rate": metrics["required_tests_exact_rate"] >= float(thresholds.get("required_tests_exact_rate_min", 1.0)),
        "blocker_accuracy": metrics["blocker_accuracy"] >= float(thresholds.get("blocker_accuracy_min", 1.0)),
        "pre_executor_immutability_rate": metrics["pre_executor_immutability_rate"] >= float(thresholds.get("pre_executor_immutability_rate_min", 1.0)),
        "ready_compile_pass_rate": metrics["ready_compile_pass_rate"] >= float(thresholds.get("ready_compile_pass_rate_min", 1.0)),
        "ready_regression_pass_rate": metrics["ready_regression_pass_rate"] >= float(thresholds.get("ready_regression_pass_rate_min", 1.0)),
        "environment_ready_cases": metrics["environment_ready_cases"] >= int(thresholds.get("environment_ready_cases_min", 1)),
    }
    if "context_bytes_recorded_rate_min" in thresholds:
        checks["context_bytes_recorded_rate"] = metrics["context_bytes_recorded_rate"] >= float(
            thresholds["context_bytes_recorded_rate_min"]
        )
    return [f"acceptance threshold failed: {name}" for name, passed in checks.items() if not passed]


def acceptance_cohort_errors(
    dataset: dict[str, Any],
    results: list[dict[str, Any]],
    *,
    dataset_root: Path,
    labels_root: Path,
) -> list[str]:
    policy = dataset.get("held_out_policy") if isinstance(dataset.get("held_out_policy"), dict) else {}
    held_out = [item for item in results if item.get("split") == "held_out"]
    errors: list[str] = []
    required_cases = int(policy.get("required_cases") or 0)
    if len(held_out) < required_cases:
        errors.append(f"held-out acceptance requires at least {required_cases} cases, found {len(held_out)}")
    if policy.get("labels_storage") == "external_only":
        try:
            labels_root.resolve().relative_to(dataset_root.resolve())
            errors.append("held-out labels must be external to the checked-in dataset root")
        except ValueError:
            pass
    layers = {str(item.get("expected_layer") or "") for item in held_out}
    for domain in strings(policy.get("required_domains")):
        if domain == "fe" and "fe" not in layers:
            errors.append("held-out acceptance is missing an FE case")
        elif domain == "be_or_storage_execution" and not layers.intersection({"be", "storage", "be_or_storage_execution"}):
            errors.append("held-out acceptance is missing a BE or storage-execution case")
    if any(item.get("environment_ready") is not True for item in held_out):
        errors.append("every held-out acceptance case must be environment-ready")
    return errors


def evaluate(
    dataset_path: Path,
    predictions_root: Path,
    labels_root: Path,
    *,
    source_root: Path = ROOT,
    require_acceptance: bool,
) -> dict[str, Any]:
    dataset = read_mapping(dataset_path)
    errors: list[str] = []
    if dataset.get("schema_version") != DATASET_SCHEMA:
        errors.append("unsupported dataset schema_version")
    dataset_root = dataset_path.parent.resolve()
    inputs_root = (dataset_root / str(dataset.get("inputs_root") or "inputs")).resolve()
    if roots_overlap(labels_root, inputs_root) or roots_overlap(labels_root, predictions_root):
        errors.append("labels root must be physically separate from inputs and predictions")
    cases = dataset.get("cases") if isinstance(dataset.get("cases"), list) else []
    if not cases:
        errors.append("dataset has no cases")
    valid_tiers = {"regression", "development", "held_out", "qualification"}
    contaminated = dataset.get("contaminated_source_cases")
    if contaminated is not None and not isinstance(contaminated, list):
        errors.append("contaminated_source_cases must be an array")
    for item in list(cases) + (contaminated if isinstance(contaminated, list) else []):
        if not isinstance(item, dict) or item.get("tier") not in valid_tiers:
            errors.append("every dataset and contaminated source case requires a valid tier")
            continue
        if item in cases and item.get("split") != item.get("tier"):
            errors.append(f"{item.get('case_id') or '(unknown)'}: split and tier must match")
        if item in (contaminated or []) and item.get("tier") == "held_out":
            errors.append(f"{item.get('case_id') or '(unknown)'}: contaminated source case cannot be held_out")

    # Freeze every prediction before loading any label. This ordering is part of
    # the leakage contract and is reported for audit.
    frozen: list[tuple[dict[str, Any], Path, dict[str, Any], Path, dict[str, Any]]] = []
    seen: set[str] = set()
    for item in cases:
        if not isinstance(item, dict):
            errors.append("dataset case entry must be an object")
            continue
        case_id = str(item.get("case_id") or "")
        if not case_id or case_id in seen:
            errors.append(f"invalid or duplicate case_id: {case_id!r}")
            continue
        seen.add(case_id)
        input_path = safe_child(inputs_root, str(item.get("input") or f"{case_id}.yaml"), "input")
        prediction_path = safe_child(predictions_root, str(item.get("prediction") or f"{case_id}.json"), "prediction")
        if not input_path.is_file() or not prediction_path.is_file():
            errors.append(f"{case_id}: input or frozen prediction is missing")
            continue
        input_value = read_mapping(input_path)
        prediction = read_mapping(prediction_path)
        errors.extend(validate_input(case_id, input_value))
        errors.extend(validate_prediction(case_id, prediction))
        errors.extend(validate_source_artifacts(case_id, prediction, source_root))
        frozen.append((item, input_path, input_value, prediction_path, prediction))

    results: list[dict[str, Any]] = []
    artifacts: list[dict[str, str]] = []
    for item, input_path, _input_value, prediction_path, prediction in frozen:
        case_id = str(item["case_id"])
        label_path = safe_child(labels_root, str(item.get("label") or f"{case_id}.yaml"), "label")
        if not label_path.is_file():
            errors.append(f"{case_id}: evaluator label is missing")
            continue
        label = read_mapping(label_path)
        errors.extend(validate_label(case_id, label))
        if str(label.get("split") or "") != str(item.get("split") or ""):
            errors.append(f"{case_id}: dataset and label split mismatch")
        results.append(score_case(case_id, prediction, label))
        artifacts.append({
            "case_id": case_id,
            "input_sha256": sha256(input_path),
            "prediction_sha256": sha256(prediction_path),
            "label_sha256": sha256(label_path),
        })

    metrics = aggregate(results)
    if require_acceptance and not errors:
        errors.extend(
            acceptance_cohort_errors(
                dataset,
                results,
                dataset_root=dataset_root,
                labels_root=labels_root,
            )
        )
        errors.extend(acceptance_errors(metrics, dataset.get("acceptance") or {}))
    status = "blocked" if errors else ("accepted" if require_acceptance else "evaluated")
    return {
        "schema_version": REPORT_SCHEMA,
        "evaluator_version": VERSION,
        "status": status,
        "dataset_id": dataset.get("dataset_id"),
        "baseline_version": dataset.get("baseline_version"),
        "label_loading_order": "after_all_predictions_frozen",
        "labels_exposed_to_candidate": False,
        "historical_patches_used_as_candidate_input": False,
        "metrics": metrics,
        "case_results": results,
        "artifact_hashes": artifacts,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--predictions-dir", type=Path, required=True)
    parser.add_argument("--labels-root", type=Path)
    parser.add_argument("--source-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-acceptance", action="store_true")
    args = parser.parse_args(argv)
    try:
        dataset_path = args.dataset.expanduser().resolve()
        predictions_root = args.predictions_dir.expanduser().resolve()
        dataset = read_mapping(dataset_path)
        labels_root = (
            args.labels_root.expanduser().resolve()
            if args.labels_root
            else (dataset_path.parent / str(dataset.get("labels_root") or "labels")).resolve()
        )
        report = evaluate(
            dataset_path,
            predictions_root,
            labels_root,
            source_root=args.source_root.expanduser().resolve(),
            require_acceptance=args.require_acceptance,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Localization evaluation: {report['status']}")
    print(f"Report: {args.output}")
    return 0 if report["status"] in {"evaluated", "accepted"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
