#!/usr/bin/env python3
"""Validate core workflow JSON artifacts against versioned contracts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import validate_artifact_lineage
except ImportError:
    from artifact_metadata import validate_artifact_lineage  # type: ignore


VERSION = "2026-07-15-v1-artifact-contract-validator"
SCHEMA_FILES = {
    "cirrodata.patch-plan/v1": "patch-plan.schema.json",
    "cirrodata.context-pack/v1": "context-pack.schema.json",
    "cirrodata.patch-edit-manifest/v1": "patch-edit-manifest.schema.json",
    "cirrodata.test-execution/v1": "test-execution.schema.json",
    "cirrodata.loop-state/v1": "loop-state.schema.json",
}
FALLBACK_REQUIRED = {
    "cirrodata.patch-plan/v1": ["version", "task", "evidence", "patch_permission", "inputs"],
    "cirrodata.context-pack/v1": ["version", "task", "summary", "context_files", "selected_tests"],
    "cirrodata.patch-edit-manifest/v1": ["script_version", "mode", "allowed_files", "required_tests", "inputs"],
    "cirrodata.test-execution/v1": ["version", "repo_dir", "selected_tests_file", "summary", "results"],
    "cirrodata.loop-state/v1": ["artifact_type", "generator", "status", "scope", "validation", "source_artifacts"],
}
RUN_ARTIFACTS = [
    "patch-plan.json",
    "context-pack/context-pack.json",
    "patch-apply/patch-edit-manifest.json",
    "test-runs/test-execution-report.json",
    "agent-patch-loop/loop-state.json",
]


def read_object(path: Path) -> Dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object")
    return data


def fallback_validate(payload: Dict[str, Any]) -> List[str]:
    version = str(payload.get("schema_version") or "")
    if version not in FALLBACK_REQUIRED:
        return [f"unsupported schema_version: {version or '(missing)'}"]
    errors = [f"missing required field: {key}" for key in FALLBACK_REQUIRED[version] if key not in payload]
    errors.extend(validate_artifact_lineage(payload.get("artifact_metadata")))
    return errors


def validate_path(path: Path, schema_dir: Path) -> Dict[str, Any]:
    try:
        payload = read_object(path)
    except Exception as exc:
        return {"path": str(path), "status": "failure", "engine": "none", "errors": [str(exc)]}
    version = str(payload.get("schema_version") or "")
    schema_name = SCHEMA_FILES.get(version)
    if not schema_name:
        return {"path": str(path), "status": "failure", "engine": "none", "errors": [f"unsupported schema_version: {version or '(missing)'}"]}
    try:
        import jsonschema  # type: ignore

        schema_path = (schema_dir / schema_name).resolve()
        schema = read_object(schema_path)
        resolver = jsonschema.RefResolver(base_uri=schema_path.as_uri(), referrer=schema)
        validator = jsonschema.Draft202012Validator(schema, resolver=resolver, format_checker=jsonschema.FormatChecker())
        errors = [error.message for error in sorted(validator.iter_errors(payload), key=lambda item: list(item.path))]
        errors.extend(validate_artifact_lineage(payload.get("artifact_metadata")))
        engine = "jsonschema"
    except ImportError:
        errors = fallback_validate(payload)
        engine = "builtin-fallback"
    return {"path": str(path), "schema_version": version, "status": "failure" if errors else "pass", "engine": engine, "errors": errors}


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate CirroData workflow artifact JSON contracts.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--schema-dir", default="schemas")
    parser.add_argument("--run-dir", default="")
    parser.add_argument("artifacts", nargs="*")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    artifacts = list(args.artifacts)
    if args.run_dir:
        run_dir = Path(args.run_dir).expanduser().resolve()
        artifacts.extend(str(run_dir / rel) for rel in RUN_ARTIFACTS if (run_dir / rel).is_file())
    artifacts = list(dict.fromkeys(artifacts))
    if not artifacts:
        print(json.dumps({"version": VERSION, "results": [], "status": "no_artifacts"}, ensure_ascii=False, indent=2))
        return 0
    schema_dir = Path(args.schema_dir).expanduser().resolve()
    results = [validate_path(Path(raw).expanduser().resolve(), schema_dir) for raw in artifacts]
    print(json.dumps({"version": VERSION, "results": results}, ensure_ascii=False, indent=2))
    return 1 if any(item["status"] == "failure" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
