#!/usr/bin/env python3
"""Replay Patch Plan, Context Pack, and Manifest for a frozen localization cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

try:
    from cirrodata_skills.repair_cycle_bootstrap import create_contract
    from scripts.generate_localization_predictions import query_text
except ModuleNotFoundError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from cirrodata_skills.repair_cycle_bootstrap import create_contract
    from scripts.generate_localization_predictions import query_text


VERSION = "2026-09-20-v1.3-stable-control-plane"
DATASET_SCHEMA = "cirrodata.localization-dataset/v1"
PREDICTION_SCHEMA = "cirrodata.localization-prediction/v1"
REPORT_SCHEMA = "cirrodata.localization-repository-replay/v1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_mapping(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"structured file must contain an object: {path}")
    return value


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON file must contain an object: {path}")
    return value


def run(command: list[str], *, root: Path, env: dict[str, str] | None = None) -> None:
    result = subprocess.run(command, cwd=root, env=env, text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command)}")


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args], text=True, capture_output=True, check=False
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout.strip()


def repository_state(repo: Path) -> dict[str, str]:
    return {
        "head": git(repo, "rev-parse", "HEAD"),
        "status": git(repo, "status", "--porcelain=v1", "--untracked-files=normal"),
    }


def control_plane_state(root: Path) -> dict[str, Any]:
    status = git(root, "status", "--porcelain=v1", "--untracked-files=normal")
    diff = git(root, "diff", "--binary", "HEAD")
    untracked = git(root, "ls-files", "--others", "--exclude-standard").splitlines()
    untracked_hashes = {
        path: sha256(root / path)
        for path in untracked
        if (root / path).is_file() and not (root / path).is_symlink()
    }
    binding = {
        "head": git(root, "rev-parse", "HEAD"),
        "status": status.splitlines(),
        "tracked_diff_sha256": hashlib.sha256(diff.encode()).hexdigest(),
        "untracked_files": untracked_hashes,
    }
    binding["state_sha256"] = hashlib.sha256(
        json.dumps(binding, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    binding["worktree_clean"] = not status
    return binding


def relative_artifact(workspace: Path, path: Path) -> dict[str, Any]:
    return {
        "path": path.resolve().relative_to(workspace.resolve()).as_posix(),
        "sha256": sha256(path),
    }


def command_env(run_id: str, run_dir: Path) -> dict[str, str]:
    env = dict(os.environ)
    env.update({
        "RUN_ID": run_id,
        "RUN_DIR": str(run_dir),
        "RUN_MANIFEST": str(run_dir / "run-manifest.json"),
        "WORKFLOW_NAME": "localization_repository_replay",
    })
    return env


def replay_case(
    *,
    root: Path,
    repo: Path,
    workspace: Path,
    index_dir: Path,
    base_ref: str,
    target_branch: str,
    case: dict[str, Any],
    input_path: Path,
    repository: dict[str, Any],
    control_plane: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    case_id = str(case.get("case_id") or "")
    if not case_id:
        raise ValueError("dataset case is missing case_id")
    run_dir = workspace / "runs" / case_id
    input_root = workspace / "inputs" / case_id
    if run_dir.exists() and any(run_dir.iterdir()):
        raise ValueError(f"replay run already exists; use a new workspace: {run_dir}")
    input_root.mkdir(parents=True, exist_ok=True)
    copied_input = input_root / "input.yaml"
    shutil.copy2(input_path, copied_input)
    input_value = read_mapping(copied_input)
    query = query_text(input_value)
    task_type = str(input_value.get("task_type") or "")
    if not query:
        raise ValueError(f"{case_id}: localization input has no query text")

    create_contract(
        workspace_value=str(workspace),
        run_id=case_id,
        repo_value=str(repo),
        base_ref=base_ref,
        query=query,
        evidence_values=[str(copied_input)],
        control_root_value=str(root),
    )
    env = command_env(case_id, run_dir)
    py = sys.executable
    run([
        py, "scripts/run_manifest.py", "init", "--run-dir", str(run_dir),
        "--manifest", str(run_dir / "run-manifest.json"), "--run-id", case_id,
        "--workflow", "localization_repository_replay", "--query", query,
        "--repo-dir", str(repo), "--base-ref", base_ref,
    ], root=root, env=env)
    run([
        py, "scripts/import_issue_evidence.py", "--issue-file", str(copied_input),
        "--source", "issue", "--confidence", "medium",
        "--output-evidence", str(run_dir / "evidence.yaml"),
        "--report", str(run_dir / "imported-issue-evidence.md"), "--force",
    ], root=root, env=env)
    run([
        py, "scripts/patch_planner.py", "--query", query, "--task-type", task_type,
        "--repo-dir", str(repo),
        "--base-ref", base_ref, "--target-branch", target_branch,
        "--patch-phase", "pre_patch", "--index-dir", str(index_dir),
        "--selected-tests-file", str(run_dir / "selected-tests.json"),
        "--test-execution-report", str(run_dir / "test-runs/test-execution-report.json"),
        "--evidence-file", str(run_dir / "evidence.yaml"),
        "--output-json", str(run_dir / "patch-plan.json"),
        "--output-md", str(run_dir / "patch-plan.md"),
    ], root=root, env=env)
    context_dir = run_dir / "context-pack"
    run([
        py, "scripts/context_pack.py", "--patch-plan", str(run_dir / "patch-plan.json"),
        "--repo-dir", str(repo), "--index-dir", str(index_dir), "--base-ref", base_ref,
        "--output-dir", str(context_dir), "--max-files", "11",
        "--max-total-context-bytes", "262144", "--snippet-lines", "36",
        "--max-production-expansion-files", "12",
    ], root=root, env=env)
    spec_dir = run_dir / "spec-change"
    run([
        py, "scripts/spec_change.py", "--query", query,
        "--patch-plan", str(run_dir / "patch-plan.json"),
        "--context-pack", str(context_dir / "context-pack.json"),
        "--evidence", str(run_dir / "evidence.yaml"),
        "--regression-report-json", str(run_dir / "evidence-candidates/regression-batch-execution-report.json"),
        "--output-dir", str(spec_dir), "--force",
    ], root=root, env=env)
    manifest_dir = run_dir / "patch-apply"
    run([
        py, "scripts/apply_patch_plan.py", "--patch-plan", str(run_dir / "patch-plan.json"),
        "--context-pack", str(context_dir / "context-pack.json"),
        "--spec-change", str(spec_dir / "spec-change.json"),
        "--evidence", str(run_dir / "evidence.yaml"), "--output-dir", str(manifest_dir),
        "--regression-test-action", "auto", "--force",
    ], root=root, env=env)
    run([
        py, "scripts/validate_artifact_contract.py", "--schema-dir", "schemas",
        "--run-dir", str(run_dir), "--strict", "--profile", "patch-ready",
    ], root=root, env=env)
    run([
        py, "scripts/run_manifest.py", "snapshot", "--run-dir", str(run_dir),
        "--manifest", str(run_dir / "run-manifest.json"),
        "--inventory", str(run_dir / "artifact-inventory.json"),
    ], root=root, env=env)

    plan_path = run_dir / "patch-plan.json"
    context_path = context_dir / "context-pack.json"
    manifest_path = manifest_dir / "patch-edit-manifest.json"
    plan = read_json(plan_path)
    context = read_json(context_path)
    manifest = read_json(manifest_path)
    causes = plan.get("candidate_root_causes") or []
    rule_ids = [str(item.get("id")) for item in causes if isinstance(item, dict) and item.get("id")]
    prediction = {
        "schema_version": PREDICTION_SCHEMA,
        "case_id": case_id,
        "control_plane_version": (root / "VERSION").read_text(encoding="utf-8").strip(),
        "prediction_kind": "repository_bound_full_artifact_replay",
        "generation": {
            "generator_version": VERSION,
            "control_plane_commit": git(root, "rev-parse", "HEAD"),
            "control_plane_state_sha256": control_plane["state_sha256"],
            "control_plane_worktree_clean": control_plane["worktree_clean"],
            "localization_rules_sha256": sha256(root / "knowledge-map/localization-rules.yaml"),
            "selected_rule_ids": rule_ids,
            "repository": repository,
        },
        "source_policy": {"labels_read_before_prediction": False, "historical_patch_used": False},
        "source_artifacts": [
            relative_artifact(workspace, plan_path),
            relative_artifact(workspace, context_path),
            relative_artifact(workspace, manifest_path),
        ],
        "manifest": {
            "decision": str((manifest.get("localization") or {}).get("decision") or "insufficient"),
            "allowed_files": manifest.get("allowed_files") or [],
            "required_tests": manifest.get("required_tests") or [],
            "worktree_unchanged_before_executor": True,
        },
        "context": {
            "production_files": manifest.get("allowed_files") or [],
            "total_bytes": context_path.stat().st_size,
        },
        "outcome": {
            "blocker_category": "none",
            "final_verification_status": "not_executed",
            "compile_status": "not_executed",
            "targeted_regression_status": "not_executed",
        },
    }
    result = {
        "case_id": case_id,
        "rule_ids": rule_ids,
        "context_files": len(context.get("context_files") or []),
        "context_bytes": context_path.stat().st_size,
        "manifest_mode": str(manifest.get("mode") or ""),
        "manifest_decision": prediction["manifest"]["decision"],
        "blocked_reasons": manifest.get("blocked_reasons") or [],
        "allowed_files": prediction["manifest"]["allowed_files"],
        "required_tests": prediction["manifest"]["required_tests"],
        "lineage_status": str((manifest.get("artifact_metadata") or {}).get("lineage_status") or ""),
        "contract_status": "passed",
    }
    return prediction, result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--repo-dir", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--target-branch", default="branch-3.1")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        root = args.root.expanduser().resolve()
        repo = args.repo_dir.expanduser().resolve()
        workspace = args.workspace.expanduser().resolve()
        dataset_path = args.dataset.expanduser().resolve()
        dataset = read_mapping(dataset_path)
        if dataset.get("schema_version") != DATASET_SCHEMA:
            raise ValueError("unsupported dataset schema_version")
        repository = dataset.get("repository") if isinstance(dataset.get("repository"), dict) else {}
        control_plane = control_plane_state(root)
        base_ref = str(repository.get("base_ref") or "")
        before = repository_state(repo)
        if before["head"] != base_ref or before["status"]:
            raise ValueError("repository replay requires a clean checkout at dataset repository.base_ref")
        workspace.mkdir(parents=True, exist_ok=True)
        index_dir = workspace / "repo-index"
        run([
            sys.executable, "scripts/build_repo_index.py", "--repo-dir", str(repo),
            "--output-dir", str(index_dir),
        ], root=root)
        predictions = workspace / "predictions"
        predictions.mkdir(parents=True, exist_ok=True)
        inputs_root = dataset_path.parent / str(dataset.get("inputs_root") or "inputs")
        results = []
        for item in dataset.get("cases") or []:
            case_id = str(item.get("case_id") or "")
            input_path = (inputs_root / str(item.get("input") or f"{case_id}.yaml")).resolve()
            prediction, result = replay_case(
                root=root, repo=repo, workspace=workspace, index_dir=index_dir,
                base_ref=base_ref, target_branch=args.target_branch, case=item,
                input_path=input_path, repository=repository, control_plane=control_plane,
            )
            (predictions / str(item.get("prediction") or f"{case_id}.json")).write_text(
                json.dumps(prediction, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            results.append(result)
        after = repository_state(repo)
        if after != before:
            raise RuntimeError("Doris worktree changed during repository replay")
        control_plane_after = control_plane_state(root)
        if control_plane_after["state_sha256"] != control_plane["state_sha256"]:
            raise RuntimeError(
                "control plane changed during repository replay; discard this workspace and rerun"
            )
        report = {
            "schema_version": REPORT_SCHEMA,
            "runner_version": VERSION,
            "status": "passed" if control_plane["worktree_clean"] else "development_passed_uncommitted",
            "dataset_id": dataset.get("dataset_id"),
            "repository": {**repository, "head": before["head"], "worktree_clean": True},
            "target_branch": args.target_branch,
            "control_plane": control_plane,
            "predictions_dir": str(predictions),
            "cases": results,
            "worktree_unchanged": True,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Repository localization replay {report['status']}: {len(results)} cases")
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
