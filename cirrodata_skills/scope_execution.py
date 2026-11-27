"""Recover the proposal's producer state from a verified Executor transition."""

import json
from pathlib import Path

from .localization_review import inside
from .qualification import document
from .repair_cycle_bootstrap import sha256_file
from .scope_proposal import require


def pre_apply_state(run, contract, manifest, execution_path):
    from scripts import patch_executor as executor
    from scripts.run_manifest import collect_repo_state, sha256_text

    manifest_path = inside(run, run / "patch-apply/patch-edit-manifest.json")
    native_path = inside(run, run / "run-manifest.json")
    execution_path = inside(run, Path(execution_path))
    require(
        execution_path == run / "patch-execution/patch-execution-report.json"
        and document(manifest_path) == manifest,
        "post-apply scope must use the run's exact Manifest and Executor receipt",
    )
    execution = document(execution_path)
    metadata = execution["artifact_metadata"]
    require(
        execution.get("schema_version") == "cirrodata.patch-execution/v1"
        and execution["status"] == "applied"
        and execution["execute_requested"] is True
        and not execution["errors"]
        and metadata["artifact_type"] == "patch_execution"
        and metadata["producer"]["name"] == "patch_executor.py"
        and metadata["run_id"] == execution["manifest"]["run_id"] == run.name
        and metadata["run_manifest"] == str(native_path)
        and metadata["lineage_status"] == "bound",
        "same-run applied native Executor receipt required",
    )
    keys = ("manifest", "proposal", "quality_gate", "patch")
    paths = [inside(run, Path(execution[key]["path"])) for key in keys]
    require(
        paths[0] == manifest_path and len(set(paths)) == 4,
        "Executor input paths differ from the reviewed Manifest and its candidate",
    )
    hashes = [sha256_file(path) for path in paths]
    parents = metadata["parent_artifacts"]
    require(
        len(parents) == 4
        and {
            (row["path"], row["sha256"], row["size"])
            for row in parents
            if row["exists"] is True and row.get("run_id", run.name) == run.name
        }
        == {
            (str(path), value, path.stat().st_size)
            for path, value in zip(paths, hashes)
        }
        and hashes
        == [
            execution[key]["sha256" if key == "patch" else "approved_sha256"]
            for key in keys
        ]
        and execution["approval"]
        == {
            "provided": True,
            "matched": True,
            "expected_token": executor.approval_token(*hashes),
        }
        and execution["manifest"]["current_sha256"] == sha256_file(native_path),
        "Executor input digests, approval token or run manifest drift",
    )
    _, proposal_path, quality_path, patch_path = paths
    scope = executor.manifest_scope(manifest)
    proposal = executor.validate_proposal(
        document(proposal_path), proposal_path, manifest_path, patch_path, scope
    )
    executor.validate_quality_report(
        document(quality_path),
        quality_path,
        proposal_path,
        manifest_path,
        patch_path,
        scope,
        proposal,
    )
    require(scope == execution["scope"], "Executor scope differs from the Manifest")

    native = document(native_path)
    bound = execution["repository"]
    repo = contract["repository"]
    checkpoints = native["repo_checkpoints"]
    require(len(checkpoints) == 1, "one pre-apply repository checkpoint required")
    checkpoint = checkpoints[0]
    prior = checkpoint["repo"]
    state_fields = {
        k: v
        for k, v in prior.items()
        if k not in {"path", "captured_at", "state_sha256"}
    }
    require(
        native["run_id"] == bound["run_id"] == run.name
        and bound["run_manifest"] == str(native_path)
        and bound["workflow"] == native["workflow"]
        and bound["query"] == native["query"] == contract["query"]
        and all(prior.get(k) == v for k, v in repo.items())
        and all(bound[k] == repo[k] for k in ("path", "base_ref", "head_sha"))
        and repo["head_sha"] == repo["base_sha"]
        and prior["state_sha256"]
        == sha256_text(json.dumps(state_fields, ensure_ascii=False, sort_keys=True))
        == checkpoint["previous_state_sha256"]
        == bound["state_sha256"]
        == scope["repo_state_sha256"]
        and not prior["changed_files"]["all"]
        and not prior["status_porcelain"],
        "pre-apply checkpoint differs from reviewed run, baseline or Executor receipt",
    )
    current = collect_repo_state(repo["path"], repo["base_ref"])
    patch_paths = executor.parse_patch_paths(patch_path.read_text())
    executor.validate_filesystem_paths(Path(repo["path"]), patch_paths)
    snapshots = [
        executor.file_snapshot(Path(repo["path"]), path) for path in patch_paths
    ]
    require(
        all(current.get(k) == v for k, v in repo.items())
        and current["state_sha256"]
        == native["repo"]["state_sha256"]
        == bound["post_state_sha256"]
        == metadata["repo_state_sha256"]
        and current["state_sha256"] != prior["state_sha256"]
        and current["staged_diff_sha256"] == prior["staged_diff_sha256"]
        and set(current["changed_files"]["all"]) == set(patch_paths)
        and patch_paths == execution["patch"]["paths"]
        and set(patch_paths) <= set(scope["allowed_files"])
        and snapshots == execution["after"]
        and sorted(snapshots, key=lambda item: item["path"]) == bound["post_worktree"],
        "current worktree differs from the authorized post-apply state",
    )
    return prior
