"""Recognize exact versioned issue inputs and their public draft rendering."""

from pathlib import Path
import re

from .qualification import QualificationError, document, safe_file
from .repair_cycle_bootstrap import sha256_file


def frozen_input_matches(workspace, contract, expected_hash, *, historical=True):
    """Accept the original attachment alone or the exact public issue draft rendering it."""
    from .issue_intake import DRAFT_SCHEMA, draft_root, read_draft, render_issue

    rows = contract["evidence"]
    if [row["sha256"] for row in rows] == [expected_hash]:
        return True
    if len(rows) != 2 or rows[1]["sha256"] != expected_hash:
        return False
    directory = Path(contract["input_root"])
    raw = safe_file(directory, Path(rows[1]["path"]).relative_to(directory).as_posix())
    rendered = safe_file(directory, "issue.md")
    if (
        directory != draft_root(workspace, contract["run_id"]).resolve()
        or raw.parent != directory
        or Path(rows[0]["path"]) != rendered
        or rows[0].get("size") != rendered.stat().st_size
        or rows[1].get("size") != raw.stat().st_size
        or sha256_file(raw) != expected_hash
    ):
        return False
    draft = read_draft(str(workspace), contract["run_id"])
    source = document(raw)
    reproduction = source["reproduction"]
    fields = {
        "description": source["description"],
        "reproduction": reproduction["sql"],
        "actual": reproduction["actual"],
        "expected": reproduction["expected"],
        "version": contract["repository"]["base_sha"],
    }
    return (
        draft["schema_version"] == DRAFT_SCHEMA
        and draft["run_id"] == contract["run_id"]
        and contract["query"] == fields["description"].strip()
        and draft["fields"] == {key: value.strip() for key, value in fields.items()}
        and draft["issue_ref"] == source["issue_ref"]
        and (
            not historical
            or (
                draft["validation_purpose"] == "historical_replay"
                and draft["evidence_kinds"] == ["baseline_commit"]
            )
        )
        and draft["attachments"]
        == [{"name": raw.name, "sha256": expected_hash, "size": raw.stat().st_size}]
        and raw.name.startswith("attachment-01-")
        and rendered.read_bytes() == render_issue(draft).encode("utf-8")
        and rows[0]["sha256"] == sha256_file(rendered)
    )


def declared_task_type(workspace, contract):
    """Use only the typed original attached to this exact run and query."""
    from .localization_investigation import bound_problem

    rows = contract["evidence"]
    if len(rows) not in (1, 2):
        return None
    entry = rows[-1]
    directory = Path(contract["input_root"])
    path = safe_file(directory, Path(entry["path"]).relative_to(directory).as_posix())
    if path.suffix.lower() not in {".yaml", ".yml", ".json"}:
        return None
    if path.stat().st_size > 262144:
        # Larger unstructured attachments are outside the investigation input format.
        return None
    if b"cirrodata.localization-input/v1" not in path.read_bytes():
        return None
    _, _, projection = bound_problem(contract, behavior=True)
    if projection["kind"] == "frozen_query":
        return None
    source = document(path)
    task = source.get("task_type")
    if not (
        isinstance(task, str)
        and re.fullmatch("[a-z][a-z0-9_]*", task)
        and source.get("description", "").strip() == contract["query"]
        and path.stat().st_size == entry["size"]
        and projection["sha256"] == entry["sha256"]
        and frozen_input_matches(workspace, contract, entry["sha256"], historical=False)
    ):
        raise QualificationError(
            "task classification requires the exact bound issue and original attachment"
        )
    return task
