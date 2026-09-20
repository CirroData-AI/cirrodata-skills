#!/usr/bin/env python3
"""Generate label-blind localization predictions with the current declarative router."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

try:
    from scripts import patch_planner
except ImportError:  # pragma: no cover - direct script execution
    import patch_planner  # type: ignore


VERSION = "2026-09-19-v1.1-repository-bound-predictions"
DATASET_SCHEMA = "cirrodata.localization-dataset/v1"
INPUT_SCHEMA = "cirrodata.localization-input/v1"
PREDICTION_SCHEMA = "cirrodata.localization-prediction/v1"


def read_mapping(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"structured file must contain an object: {path}")
    return value


def safe_child(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    path.relative_to(root.resolve())
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit(root: Path) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True, capture_output=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else "unavailable"


def query_text(value: dict[str, Any]) -> str:
    reproduction = value.get("reproduction") if isinstance(value.get("reproduction"), dict) else {}
    details = [str(value.get("description") or "")]
    details.extend(str(item) for item in reproduction.values() if item is not None)
    return "\n".join(item.strip() for item in details if item.strip())


def predict(
    case_id: str,
    value: dict[str, Any],
    *,
    root: Path,
    repository: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if value.get("schema_version") != INPUT_SCHEMA or value.get("case_id") != case_id:
        raise ValueError(f"{case_id}: invalid localization input")
    policy = value.get("source_policy") if isinstance(value.get("source_policy"), dict) else {}
    if policy.get("labels_available") is not False or policy.get("historical_patch_available") is not False:
        raise ValueError(f"{case_id}: input does not exclude labels and historical patches")
    query = query_text(value)
    task_type = str(value.get("task_type") or "")
    if task_type not in {"bugfix", "wrong_result_bugfix", "crash_or_memory_bugfix", "performance_regression"}:
        raise ValueError(f"{case_id}: missing or unsupported task_type")
    modules = patch_planner.infer_modules(query, [])
    causes = patch_planner.build_root_causes(task_type, modules, [], [], query, "branch-3.1")
    production = list(dict.fromkeys(path for cause in causes for path in cause.production_candidates))
    tests = list(dict.fromkeys(path for cause in causes for path in cause.test_candidates))
    rules_path = root / "knowledge-map/localization-rules.yaml"
    return {
        "schema_version": PREDICTION_SCHEMA,
        "case_id": case_id,
        "control_plane_version": (root / "VERSION").read_text(encoding="utf-8").strip(),
        "prediction_kind": "current_label_blind_routing_replay",
        "generation": {
            "generator_version": VERSION,
            "control_plane_commit": git_commit(root),
            "localization_rules_sha256": sha256(rules_path),
            "selected_rule_ids": [cause.id for cause in causes],
            "repository": repository or {},
        },
        "source_policy": {
            "labels_read_before_prediction": False,
            "historical_patch_used": False,
        },
        "manifest": {
            "decision": "resolved" if production else "insufficient",
            "allowed_files": production,
            "required_tests": tests,
            "worktree_unchanged_before_executor": True,
        },
        "context": {"production_files": production, "total_bytes": None},
        "outcome": {
            "blocker_category": "none" if production else "localization_insufficient",
            "final_verification_status": "not_executed",
            "compile_status": "not_executed",
            "targeted_regression_status": "not_executed",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        root = args.root.expanduser().resolve()
        dataset_path = args.dataset.expanduser().resolve()
        dataset = read_mapping(dataset_path)
        if dataset.get("schema_version") != DATASET_SCHEMA:
            raise ValueError("unsupported dataset schema_version")
        inputs_root = safe_child(dataset_path.parent, str(dataset.get("inputs_root") or "inputs"))
        output = args.output_dir.expanduser().resolve()
        output.mkdir(parents=True, exist_ok=True)
        count = 0
        for item in dataset.get("cases") or []:
            if not isinstance(item, dict):
                raise ValueError("dataset case entry must be an object")
            case_id = str(item.get("case_id") or "")
            input_path = safe_child(inputs_root, str(item.get("input") or f"{case_id}.yaml"))
            prediction_name = str(item.get("prediction") or f"{case_id}.json")
            prediction_path = safe_child(output, prediction_name)
            prediction_path.parent.mkdir(parents=True, exist_ok=True)
            prediction_path.write_text(
                json.dumps(
                    predict(
                        case_id,
                        read_mapping(input_path),
                        root=root,
                        repository=dataset.get("repository") if isinstance(dataset.get("repository"), dict) else {},
                    ),
                    indent=2,
                    sort_keys=True,
                ) + "\n",
                encoding="utf-8",
            )
            count += 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Generated current localization predictions: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
