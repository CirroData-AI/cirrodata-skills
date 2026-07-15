#!/usr/bin/env python3
"""Shared metadata and parent-hash helpers for workflow JSON artifacts."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


VERSION = "2026-07-15-v1.1-yaml-lineage"
METADATA_SCHEMA_VERSION = "cirrodata.artifact-metadata/v1"


class ArtifactMetadataError(RuntimeError):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def read_structured_object(path: Path) -> Dict[str, Any]:
    if path.suffix.lower() not in {".yaml", ".yml"}:
        return read_json_object(path)
    try:
        import yaml  # type: ignore

        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return value if isinstance(value, dict) else {}


def resolve_run_manifest(output_path: Optional[Path] = None) -> Optional[Path]:
    configured = os.environ.get("RUN_MANIFEST", "").strip()
    if configured:
        path = Path(configured).expanduser().resolve()
        return path if path.is_file() else None
    if output_path is None:
        return None
    current = output_path.expanduser().resolve().parent
    for directory in (current, *current.parents):
        candidate = directory / "run-manifest.json"
        if candidate.is_file():
            return candidate
    return None


def parent_artifacts(paths: Iterable[Optional[str]]) -> List[Dict[str, Any]]:
    parents: List[Dict[str, Any]] = []
    seen = set()
    for raw in paths:
        if not raw:
            continue
        path = Path(raw).expanduser().resolve()
        key = str(path)
        if key in seen:
            continue
        seen.add(key)
        item: Dict[str, Any] = {"path": key, "exists": path.is_file()}
        if path.is_file():
            stat = path.stat()
            item.update({"sha256": sha256_file(path), "size": stat.st_size})
            parent_payload = read_structured_object(path)
            metadata = parent_payload.get("artifact_metadata") if isinstance(parent_payload.get("artifact_metadata"), dict) else {}
            if metadata.get("run_id"):
                item["run_id"] = metadata["run_id"]
            if parent_payload.get("schema_version"):
                item["schema_version"] = parent_payload["schema_version"]
        parents.append(item)
    return parents


def build_artifact_metadata(
    *,
    artifact_type: str,
    producer_name: str,
    producer_version: str,
    output_path: Optional[Path],
    parent_paths: Iterable[Optional[str]] = (),
) -> Dict[str, Any]:
    manifest_path = resolve_run_manifest(output_path)
    manifest = read_json_object(manifest_path) if manifest_path else {}
    manifest_run_id = str(manifest.get("run_id") or "")
    environment_run_id = os.environ.get("RUN_ID", "").strip()
    if manifest_run_id and environment_run_id and manifest_run_id != environment_run_id:
        raise ArtifactMetadataError(
            f"RUN_ID conflicts with run manifest: environment={environment_run_id}, manifest={manifest_run_id}"
        )
    run_id = manifest_run_id or environment_run_id or "legacy-unscoped"
    repo = manifest.get("repo") if isinstance(manifest.get("repo"), dict) else {}
    parents = parent_artifacts(parent_paths)
    conflicting_parents = sorted({str(item.get("run_id")) for item in parents if item.get("run_id") and item.get("run_id") != run_id})
    if conflicting_parents:
        raise ArtifactMetadataError(
            f"Parent artifact run_id conflicts with current run {run_id}: {', '.join(conflicting_parents)}"
        )
    return {
        "schema_version": METADATA_SCHEMA_VERSION,
        "run_id": run_id,
        "artifact_type": artifact_type,
        "generated_at": now_iso(),
        "producer": {"name": producer_name, "version": producer_version},
        "run_manifest": str(manifest_path) if manifest_path else "",
        "repo_state_sha256": str(repo.get("state_sha256") or ""),
        "parent_artifacts": parents,
        "lineage_status": "bound" if manifest_run_id else "unbound",
    }


def attach_artifact_metadata(
    payload: Dict[str, Any],
    *,
    schema_version: str,
    artifact_type: str,
    producer_name: str,
    producer_version: str,
    output_path: Optional[Path],
    parent_paths: Iterable[Optional[str]] = (),
) -> Dict[str, Any]:
    result = dict(payload)
    result["schema_version"] = schema_version
    result["artifact_metadata"] = build_artifact_metadata(
        artifact_type=artifact_type,
        producer_name=producer_name,
        producer_version=producer_version,
        output_path=output_path,
        parent_paths=parent_paths,
    )
    return result


def validate_artifact_metadata(metadata: Any) -> List[str]:
    if not isinstance(metadata, dict):
        return ["artifact_metadata must be an object"]
    errors: List[str] = []
    if metadata.get("schema_version") != METADATA_SCHEMA_VERSION:
        errors.append(f"artifact_metadata.schema_version must be {METADATA_SCHEMA_VERSION}")
    for key in ("run_id", "artifact_type", "generated_at", "producer", "parent_artifacts", "lineage_status"):
        if key not in metadata:
            errors.append(f"artifact_metadata missing required field: {key}")
    if not isinstance(metadata.get("producer"), dict):
        errors.append("artifact_metadata.producer must be an object")
    if not isinstance(metadata.get("parent_artifacts"), list):
        errors.append("artifact_metadata.parent_artifacts must be an array")
    if metadata.get("lineage_status") not in {"bound", "unbound"}:
        errors.append("artifact_metadata.lineage_status must be bound or unbound")
    return errors


def validate_artifact_lineage(metadata: Any) -> List[str]:
    """Re-check dynamic lineage facts that JSON Schema cannot express."""
    errors = validate_artifact_metadata(metadata)
    if not isinstance(metadata, dict):
        return errors

    run_id = str(metadata.get("run_id") or "")
    if metadata.get("lineage_status") == "bound":
        manifest_raw = str(metadata.get("run_manifest") or "")
        if not manifest_raw:
            errors.append("bound artifact_metadata.run_manifest must not be empty")
        else:
            manifest_path = Path(manifest_raw).expanduser().resolve()
            if not manifest_path.is_file():
                errors.append(f"run manifest no longer exists: {manifest_path}")
            else:
                manifest_run_id = str(read_json_object(manifest_path).get("run_id") or "")
                if manifest_run_id != run_id:
                    errors.append(
                        f"run manifest run_id mismatch: artifact={run_id}, manifest={manifest_run_id or '(missing)'}"
                    )

    parents = metadata.get("parent_artifacts")
    if not isinstance(parents, list):
        return errors
    for index, parent in enumerate(parents):
        label = f"parent_artifacts[{index}]"
        if not isinstance(parent, dict):
            errors.append(f"{label} must be an object")
            continue
        raw_path = str(parent.get("path") or "")
        if not raw_path:
            errors.append(f"{label}.path must not be empty")
            continue
        path = Path(raw_path).expanduser().resolve()
        recorded_exists = parent.get("exists")
        current_exists = path.is_file()
        if recorded_exists is False:
            # A later workflow stage may create an input that was explicitly absent
            # when this artifact was produced. The recorded absence remains valid.
            continue
        if recorded_exists is not True:
            errors.append(f"{label}.exists must be a boolean")
            continue
        if not current_exists:
            errors.append(f"{label} no longer exists: path={path}")
            continue
        expected_sha256 = str(parent.get("sha256") or "")
        actual_sha256 = sha256_file(path)
        if expected_sha256 != actual_sha256:
            errors.append(f"{label} sha256 mismatch: path={path}")
        expected_size = parent.get("size")
        if expected_size != path.stat().st_size:
            errors.append(f"{label} size mismatch: path={path}")
        parent_run_id = str(parent.get("run_id") or "")
        if parent_run_id and parent_run_id != run_id:
            errors.append(
                f"{label} run_id mismatch: artifact={run_id}, parent={parent_run_id}, path={path}"
            )
    return errors


def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temp_path.replace(path)
    finally:
        if temp_path.exists():
            temp_path.unlink()
