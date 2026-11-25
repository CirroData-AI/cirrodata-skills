"""Explain field errors at the CLI without changing the bound request validator."""

import hashlib
import json
from pathlib import Path

from .fragment_requests import LINE_VERSION, MATCH_VERSION


def _read_input(path: Path, input_root: Path, limit: int):
    if path.is_symlink() or not path.resolve().is_relative_to(input_root) or not path.is_file():
        raise ValueError("diagnostic input must be a regular file inside the run input root")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("diagnostic input exceeds its byte limit")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def field_error_hint(workspace: Path, run_id: str, request_path: Path, *, action: bool) -> str:
    """Inspect caller input only after the existing validator rejects its fields."""
    try:
        workspace = workspace.resolve()
        input_root = (workspace / "inputs" / run_id).resolve()
        if not input_root.is_relative_to(workspace):
            return ""
        request, _ = _read_input(request_path, input_root, 4194304 if action else 32768)
        if action:
            reference = request["fragment_request"]
            request, digest = _read_input(Path(reference["path"]), input_root, 4194304)
            if digest != reference["sha256"]:
                return ""
        fragments = request["fragments"]
        version = request.get("schema_version")
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        return ""

    required = {"path", "length", "terms"}
    optional = set()
    if version == LINE_VERSION:
        mode = "v2 line anchor"
        required |= {"line_start", "anchor_symbol", "blob_id"}
    elif version == MATCH_VERSION:
        mode = "v3 text occurrence"
        required |= {"match_term", "occurrence", "blob_id"}
        optional = {"match_kind", "parameter_hints"}
    elif "schema_version" not in request:
        mode = "byte offset (no schema_version)"
        required.add("offset")
    else:
        return ""

    if not isinstance(fragments, list):
        return ""
    for number, item in enumerate(fragments, 1):
        prefix = f"fragment {number} uses {mode}"
        if not isinstance(item, dict):
            return f"{prefix} and must be an object with fields: {', '.join(sorted(required))}"
        missing = required - item.keys()
        extra = item.keys() - required - optional
        if missing or extra:
            details = [prefix]
            if missing:
                details.append(f"missing fields: {', '.join(sorted(missing))}")
            if extra:
                names = [ascii(name)[:80] for name in sorted(extra)[:8]]
                if len(extra) > 8:
                    names.append("...")
                details.append(f"unexpected fields: {', '.join(names)}")
            if version in (LINE_VERSION, MATCH_VERSION) and "offset" in extra:
                details.append("for a known byte offset, use a request without schema_version and give each "
                               "fragment only path, offset, length, and terms")
            return "; ".join(details)
    return ""
