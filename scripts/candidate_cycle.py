#!/usr/bin/env python3
"""Orchestrate one Candidate generation and at most one constrained repair."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from scripts import candidate_quality_gate, patch_proposal
    from scripts.candidate_failure_contract import failure_summary, normalize_details, repair_eligible
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
except ImportError:
    import candidate_quality_gate  # type: ignore
    import patch_proposal  # type: ignore
    from candidate_failure_contract import failure_summary, normalize_details, repair_eligible  # type: ignore
    from artifact_metadata import (  # type: ignore
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )


VERSION = "2026-08-31-v1.1-classified-single-pre-execution-repair"
SCHEMA_VERSION = "cirrodata.loop-state/v3"
ATTEMPT_STATUSES = {
    "prepared",
    "ready",
    "quality_blocked_repairable",
    "quality_blocked_terminal",
    "exhausted",
}


class CandidateCycleError(RuntimeError):
    pass


def read_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CandidateCycleError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise CandidateCycleError(f"JSON root must be an object: {path}")
    return value


def attempt_from(state: Dict[str, Any]) -> Dict[str, Any]:
    generation = state.get("candidate_generation") if isinstance(state.get("candidate_generation"), dict) else {}
    attempt = generation.get("attempt") if isinstance(generation.get("attempt"), dict) else {}
    if not attempt:
        raise CandidateCycleError("loop state does not contain candidate_generation.attempt")
    return attempt


def validate_state(path: Path, *, expected_status: Optional[str] = None) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    if not path.is_file():
        raise CandidateCycleError(f"candidate loop state not found: {path}")
    state = read_object(path)
    if state.get("schema_version") not in {"cirrodata.loop-state/v2", SCHEMA_VERSION}:
        raise CandidateCycleError("candidate cycle requires loop-state/v2 or loop-state/v3")
    metadata = state.get("artifact_metadata") if isinstance(state.get("artifact_metadata"), dict) else {}
    lineage_errors = validate_artifact_lineage(metadata)
    if lineage_errors or metadata.get("lineage_status") != "bound":
        raise CandidateCycleError("candidate loop state lineage is invalid: " + "; ".join(lineage_errors))
    attempt = attempt_from(state)
    status = str(attempt.get("status") or "")
    if status not in ATTEMPT_STATUSES:
        raise CandidateCycleError(f"unsupported candidate attempt status: {status or 'missing'}")
    if expected_status and status != expected_status:
        raise CandidateCycleError(f"candidate attempt status must be {expected_status}, actual={status}")
    return state, attempt


def attempt_paths(loop_state: Path) -> Path:
    return loop_state.parent / "attempts"


def prepared_path(loop_state: Path, number: int) -> Path:
    return loop_state if number == 1 else attempt_paths(loop_state) / f"attempt-{number:02d}-prepared.json"


def decision_path(loop_state: Path, number: int) -> Path:
    return attempt_paths(loop_state) / f"attempt-{number:02d}-decision.json"


def current_state_path(loop_state: Path) -> Path:
    second_decision = decision_path(loop_state, 2)
    second_prepared = prepared_path(loop_state, 2)
    first_decision = decision_path(loop_state, 1)
    for candidate in (second_decision, second_prepared, first_decision, loop_state):
        if candidate.is_file():
            return candidate
    return loop_state


def current_prepared_path(loop_state: Path) -> Path:
    second_prepared = prepared_path(loop_state, 2)
    if second_prepared.is_file() and not decision_path(loop_state, 2).exists():
        return second_prepared
    if decision_path(loop_state, 1).exists():
        raise CandidateCycleError("attempt #1 is already finalized; run repair or follow its terminal/review action")
    return loop_state


def verify_manifest(attempt: Dict[str, Any], manifest_path: Path) -> None:
    if not manifest_path.is_file():
        raise CandidateCycleError(f"patch manifest not found: {manifest_path}")
    actual = sha256_file(manifest_path)
    if attempt.get("manifest_sha256") != actual:
        raise CandidateCycleError(
            "immutable manifest drift detected: "
            f"expected={attempt.get('manifest_sha256') or '(missing)'}, actual={actual}"
        )


def validate_run_layout(
    loop_state: Path,
    manifest: Path,
    patch: Path,
    draft: Path,
    proposal_dir: Path,
    quality_dir: Path,
    candidate_dir: Path,
) -> None:
    run_dir = loop_state.parent.parent.resolve()
    expected = {
        "loop_state": run_dir / "agent-patch-loop/loop-state.json",
        "manifest": run_dir / "patch-apply/patch-edit-manifest.json",
        "candidate_patch": run_dir / "candidate/candidate.patch",
        "proposal_input": run_dir / "candidate/patch-proposal-input.json",
        "proposal_dir": run_dir / "patch-proposal",
        "quality_dir": run_dir / "candidate-quality",
        "candidate_dir": run_dir / "candidate",
    }
    actual = {
        "loop_state": loop_state,
        "manifest": manifest,
        "candidate_patch": patch,
        "proposal_input": draft,
        "proposal_dir": proposal_dir,
        "quality_dir": quality_dir,
        "candidate_dir": candidate_dir,
    }
    mismatches = [name for name, path in actual.items() if path.resolve() != expected[name].resolve()]
    if mismatches:
        raise CandidateCycleError("candidate cycle paths must stay inside the current run layout: " + ", ".join(mismatches))


def output_hash(path: Path) -> str:
    return sha256_file(path) if path.is_file() else ""


def decision_from_reports(proposal: Dict[str, Any], quality: Optional[Dict[str, Any]]) -> Tuple[str, str, List[Dict[str, str]]]:
    if proposal.get("status") != "ready_for_review":
        repairability = str((proposal.get("repairability") or {}).get("status") or "terminal")
        details = proposal.get("blocker_details") if isinstance(proposal.get("blocker_details"), list) else []
    elif quality is not None and quality.get("status") == "passed":
        return "ready", "review_executor", []
    else:
        repairability = str(((quality or {}).get("decision") or {}).get("repairability") or "terminal")
        details = (quality or {}).get("blocker_details") if isinstance((quality or {}).get("blocker_details"), list) else []
    details = normalize_details(details)
    if repairability == "repair_once" and repair_eligible(details):
        return "quality_blocked_repairable", "repair_once", details
    return "quality_blocked_terminal", "terminal_blocked", details


def write_decision_state(
    prepared_state: Dict[str, Any],
    prepared_state_path: Path,
    proposal_path: Path,
    quality_path: Path,
    patch_path: Path,
    draft_path: Path,
    output_path: Path,
) -> Dict[str, Any]:
    proposal = read_object(proposal_path)
    quality = read_object(quality_path) if quality_path.is_file() else None
    attempt_status, next_action, details = decision_from_reports(proposal, quality)
    state = copy.deepcopy(prepared_state)
    attempt = attempt_from(state)
    if (
        attempt_status == "quality_blocked_terminal"
        and int(attempt.get("attempt_number") or 0) == 2
        and details
        and all(isinstance(item, dict) and item.get("classification") == "repairable" for item in details)
    ):
        attempt_status = "exhausted"
    attempt["status"] = attempt_status
    attempt["generated_outputs"] = {
        "candidate_patch_sha256": output_hash(patch_path),
        "proposal_input_sha256": output_hash(draft_path),
        "patch_proposal_sha256": output_hash(proposal_path),
        "candidate_quality_sha256": output_hash(quality_path),
    }
    attempt["quality_blockers"] = details
    attempt["failure_summary"] = failure_summary(details)
    attempt["repairability"] = "none" if attempt_status == "ready" else (
        "repair_once" if attempt_status == "quality_blocked_repairable" else "terminal"
    )
    state["status"] = "candidate_ready" if attempt_status == "ready" else attempt_status
    state["next_action"] = next_action
    state["cycle"] = {
        "orchestrator": {"name": "candidate_cycle.py", "version": VERSION},
        "current_attempt": int(attempt.get("attempt_number") or 0),
        "next_action": next_action,
        "executor_allowed": attempt_status == "ready",
        "repair_allowed": attempt_status == "quality_blocked_repairable",
        "failure_summary": failure_summary(details),
    }
    # Candidate outputs use stable operator-facing paths and may be replaced by
    # the one permitted repair. Keep the immutable prepared state as the direct
    # parent and bind generated outputs by hash in the attempt payload. Repair
    # archives those exact bytes before any replacement.
    parents = [str(prepared_state_path)]
    state = attach_artifact_metadata(
        state,
        schema_version=SCHEMA_VERSION,
        artifact_type="candidate_cycle_state",
        producer_name="candidate_cycle.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=parents,
    )
    atomic_write_json(output_path, state)
    atomic_write_text(output_path.with_suffix(".md"), render_state(state))
    return state


def archive_attempt(
    number: int,
    archive_root: Path,
    artifacts: Dict[str, Path],
) -> Dict[str, Path]:
    destination = archive_root / f"attempt-{number:02d}"
    if destination.exists():
        raise CandidateCycleError(f"repair archive already exists; refusing a second repair: {destination}")
    destination.mkdir(parents=True)
    archived: Dict[str, Path] = {}
    for name, source in artifacts.items():
        if source.is_file():
            target = destination / source.name
            shutil.copy2(source, target)
            archived[name] = target
    return archived


def build_repair_state(
    decision_state: Dict[str, Any],
    decision_state_path: Path,
    manifest_path: Path,
    output_path: Path,
    archived: Dict[str, Path],
) -> Dict[str, Any]:
    previous = attempt_from(decision_state)
    if previous.get("status") != "quality_blocked_repairable":
        raise CandidateCycleError("repair requires quality_blocked_repairable")
    previous_blockers = normalize_details(previous.get("quality_blockers") or [])
    if not repair_eligible(previous_blockers):
        raise CandidateCycleError(
            "repair blockers are not eligible pre-execution Candidate-artifact failures"
        )
    repairs_used = int(previous.get("repairs_used") or 0)
    max_repairs = int(previous.get("max_repairs") or 0)
    if repairs_used >= max_repairs or int(previous.get("attempt_number") or 0) != 1:
        raise CandidateCycleError("single repair budget is exhausted")
    verify_manifest(previous, manifest_path)
    previous_hash_source = archived.get("quality") or archived.get("proposal") or decision_state_path
    previous_sha = sha256_file(previous_hash_source)
    identity = json.dumps({
        "previous_attempt_id": previous.get("attempt_id"),
        "attempt_number": 2,
        "manifest_sha256": previous.get("manifest_sha256"),
        "input_artifact_hashes": previous.get("input_artifact_hashes") or {},
        "previous_attempt_sha256": previous_sha,
    }, sort_keys=True, separators=(",", ":"))
    state = copy.deepcopy(decision_state)
    attempt = attempt_from(state)
    attempt.update({
        "attempt_id": hashlib.sha256(identity.encode("utf-8")).hexdigest(),
        "attempt_number": 2,
        "status": "prepared",
        "previous_attempt_sha256": previous_sha,
        "repairs_used": 1,
        "generated_outputs": {},
        "quality_blockers": previous_blockers,
        "failure_summary": failure_summary(previous_blockers),
        "repairability": "none",
        "allowed_transitions": ["ready", "quality_blocked_terminal", "exhausted"],
    })
    state["status"] = "ready_for_human_or_agent_patch"
    state["next_action"] = "regenerate_candidate_artifacts"
    state["cycle"] = {
        "orchestrator": {"name": "candidate_cycle.py", "version": VERSION},
        "current_attempt": 2,
        "next_action": "regenerate_candidate_artifacts",
        "executor_allowed": False,
        "repair_allowed": False,
        "repair_constraints": {
            "candidate_artifacts_only": True,
            "manifest_immutable": True,
            "scope_expansion_allowed": False,
            "required_tests_change_allowed": False,
            "allowed_failure_categories": sorted({
                item["failure_category"]
                for item in previous_blockers
            }),
            "allowed_blocker_codes": sorted({
                item["code"] for item in previous_blockers
            }),
            "forbidden_after_execution_failures": True,
        },
    }
    parents = [str(decision_state_path), *[str(path) for path in archived.values()]]
    state = attach_artifact_metadata(
        state,
        schema_version=SCHEMA_VERSION,
        artifact_type="candidate_cycle_state",
        producer_name="candidate_cycle.py",
        producer_version=VERSION,
        output_path=output_path,
        parent_paths=parents,
    )
    atomic_write_json(output_path, state)
    atomic_write_text(output_path.with_suffix(".md"), render_state(state))
    return state


def render_state(state: Dict[str, Any]) -> str:
    attempt = attempt_from(state)
    lines = [
        "# Candidate Cycle State",
        "",
        f"- Status: `{state.get('status')}`",
        f"- Attempt: `{attempt.get('attempt_number')}`",
        f"- Attempt ID: `{attempt.get('attempt_id')}`",
        f"- Attempt status: `{attempt.get('status')}`",
        f"- Repair budget: `{attempt.get('repairs_used')}/{attempt.get('max_repairs')}`",
        f"- Next action: `{state.get('next_action')}`",
        "",
    ]
    blockers = attempt.get("quality_blockers") if isinstance(attempt.get("quality_blockers"), list) else []
    if blockers:
        lines += ["## Quality blockers", ""]
        lines.extend(f"- `{item.get('failure_category', '')}` / `{item.get('classification', '')}` {item.get('code', '')}: {item.get('message', '')}" for item in blockers if isinstance(item, dict))
        lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Orchestrate Candidate prepare, finalize, status, and one repair.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--action", choices=["prepare", "finalize", "repair", "status"], default="status")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--loop-state", required=False, default="")
    parser.add_argument("--manifest", required=False, default="")
    parser.add_argument("--candidate-patch", required=False, default="")
    parser.add_argument("--proposal-input", required=False, default="")
    parser.add_argument("--proposal-dir", required=False, default="")
    parser.add_argument("--quality-dir", required=False, default="")
    parser.add_argument("--candidate-dir", required=False, default="")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    try:
        loop_state_path = Path(args.loop_state).expanduser().resolve()
        manifest_path = Path(args.manifest).expanduser().resolve()
        patch_path = Path(args.candidate_patch).expanduser().resolve()
        draft_path = Path(args.proposal_input).expanduser().resolve()
        proposal_dir = Path(args.proposal_dir).expanduser().resolve()
        proposal_path = proposal_dir / "patch-proposal.json"
        quality_dir = Path(args.quality_dir).expanduser().resolve()
        quality_path = quality_dir / "candidate-quality-report.json"
        candidate_dir = Path(args.candidate_dir).expanduser().resolve()
        validate_run_layout(
            loop_state_path, manifest_path, patch_path, draft_path,
            proposal_dir, quality_dir, candidate_dir,
        )

        if args.action == "prepare":
            state, attempt = validate_state(loop_state_path, expected_status="prepared")
            verify_manifest(attempt, manifest_path)
            print(f"Candidate cycle status: {state.get('status')}")
            print(f"Attempt: {attempt.get('attempt_number')} ({attempt.get('attempt_id')})")
            print("Next action: generate_candidate_artifacts")
            return 0

        if args.action == "status":
            path = current_state_path(loop_state_path)
            state, attempt = validate_state(path)
            cycle = state.get("cycle") if isinstance(state.get("cycle"), dict) else {}
            next_action = str(cycle.get("next_action") or "")
            if not next_action:
                next_action = "generate_candidate_artifacts" if attempt.get("status") == "prepared" else str(state.get("next_action") or "")
            print(f"Candidate cycle state: {path}")
            print(f"Attempt: {attempt.get('attempt_number')} status={attempt.get('status')}")
            print(f"Next action: {next_action}")
            return 0

        if args.action == "finalize":
            active_path = current_prepared_path(loop_state_path)
            prepared_state, attempt = validate_state(active_path, expected_status="prepared")
            verify_manifest(attempt, manifest_path)
            number = int(attempt.get("attempt_number") or 0)
            output_path = decision_path(loop_state_path, number)
            if output_path.exists() and not args.force:
                raise CandidateCycleError(f"attempt is already finalized: {output_path}")
            for stale in (
                proposal_path,
                proposal_path.with_suffix(".md"),
                quality_path,
                quality_path.with_suffix(".md"),
            ):
                stale.unlink(missing_ok=True)
            proposal_status = patch_proposal.main([
                "--repo-dir", args.repo_dir,
                "--proposal-input", str(draft_path),
                "--manifest", str(manifest_path),
                "--loop-state", str(active_path),
                "--patch", str(patch_path) if patch_path.is_file() else "",
                "--output-dir", str(proposal_dir),
                "--force",
            ])
            if not proposal_path.is_file():
                raise CandidateCycleError(f"proposal finalizer did not produce {proposal_path}; status={proposal_status}")
            proposal = read_object(proposal_path)
            if proposal.get("status") == "ready_for_review":
                candidate_quality_gate.main([
                    "--repo-dir", args.repo_dir,
                    "--proposal", str(proposal_path),
                    "--manifest", str(manifest_path),
                    "--patch", str(patch_path),
                    "--output-dir", str(quality_dir),
                    "--force",
                ])
            state = write_decision_state(
                prepared_state, active_path, proposal_path, quality_path,
                patch_path, draft_path, output_path,
            )
            print(f"Candidate cycle state: {output_path}")
            print(f"Next action: {state.get('next_action')}")
            return 0

        decision_state_path = current_state_path(loop_state_path)
        decision_state, previous = validate_state(decision_state_path, expected_status="quality_blocked_repairable")
        if int(previous.get("attempt_number") or 0) != 1:
            raise CandidateCycleError("only attempt #1 can open the single repair")
        if int(previous.get("repairs_used") or 0) >= int(previous.get("max_repairs") or 0):
            raise CandidateCycleError("single repair budget is exhausted")
        verify_manifest(previous, manifest_path)
        output_path = prepared_path(loop_state_path, 2)
        if output_path.exists():
            raise CandidateCycleError("repair attempt already exists; a second repair is forbidden")
        archived = archive_attempt(1, candidate_dir / "attempts", {
            "patch": patch_path,
            "draft": draft_path,
            "proposal": proposal_path,
            "quality": quality_path,
        })
        state = build_repair_state(
            decision_state, decision_state_path, manifest_path, output_path, archived,
        )
        print(f"Candidate repair state: {output_path}")
        print(f"Attempt: {attempt_from(state).get('attempt_number')}")
        print("Next action: regenerate_candidate_artifacts")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
