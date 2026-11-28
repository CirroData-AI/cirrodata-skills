#!/usr/bin/env python3
"""Validate the v0.4 team trial contract and optional release gate."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import yaml


VERSION = "2026-11-28-v4-agent-handoff-trials"
ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SCENARIOS = {
    "fresh_install_and_skill_discovery",
    "candidate_prepare_without_worktree_mutation",
    "environment_blocked_stops_commit",
    "issue_verified_local_delivery",
}
REQUIRED_APPROVALS = {"release_owner", "pilot_operator"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_evidence_archive(
    plan_path: Path,
    archive: object,
    required_evidence: list[str],
    *, strict: bool = False, scenarios=(), binding=None, wheel=None, version="0.18.1",
) -> tuple[list[str], bool]:
    if archive is None:
        return [], False
    if not isinstance(archive, dict):
        return ["evidence_archive must be a mapping"], False
    root_value = archive.get("root")
    checksums_value = archive.get("checksums")
    if not isinstance(root_value, str) or not root_value or not isinstance(checksums_value, str) or not checksums_value:
        return ["evidence_archive requires root and checksums paths"], False
    root = (plan_path.parent / root_value).resolve()
    checksums = (plan_path.parent / checksums_value).resolve()
    try:
        checksums.relative_to(root)
    except ValueError:
        return ["evidence_archive checksums must be inside its root"], False
    if not root.is_dir() or not checksums.is_file():
        return ["evidence_archive root or checksums file is missing"], False
    errors: list[str] = []
    seen: set[str] = set()
    covered: set[Path] = set()
    raw = checksums.read_bytes()
    if (strict or 'checksums_sha256' in archive) and hashlib.sha256(raw).hexdigest() != archive.get('checksums_sha256'):
        return ["trial evidence checksum manifest digest mismatch"], False
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or len(parts[0]) != 64:
            errors.append(f"invalid evidence checksum line {line_number}")
            continue
        expected, relative_value = parts[0].lower(), parts[1].strip()
        relative = Path(relative_value)
        if relative.is_absolute() or ".." in relative.parts or relative_value in seen:
            errors.append(f"unsafe or duplicate evidence checksum path: {relative_value}")
            continue
        seen.add(relative_value)
        target = (root / relative).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            errors.append(f"evidence checksum path escapes archive: {relative_value}")
            continue
        covered.add(target)
        if not target.is_file():
            errors.append(f"evidence checksum target is missing: {relative_value}")
        elif sha256(target) != expected:
            errors.append(f"evidence checksum mismatch: {relative_value}")
    if not seen:
        errors.append("evidence_archive checksum file is empty")
    for evidence_value in required_evidence:
        if evidence_value.startswith("https://"):
            if strict:
                errors.append("patch trial evidence must be an archived file")
            continue
        evidence_path = (plan_path.parent / evidence_value).resolve()
        try:
            evidence_path.relative_to(root)
        except ValueError:
            if strict:
                errors.append("patch trial evidence outside archive")
            continue
        if evidence_path not in covered:
            errors.append(f"archived evidence is not checksum-bound: {evidence_value}")
    if strict:
        for scenario in scenarios:
            if scenario.get("status") != "passed":
                continue
            try:
                evidence, = scenario["evidence"]
                receipt = (plan_path.parent / evidence).resolve()
                if receipt not in covered:
                    raise ValueError("receipt outside checksummed files")
                data = json.loads(receipt.read_bytes())
                expected = {"scenario": scenario["id"], "status": "passed", "product_version": version,
                            "source_commit": binding["candidate_commit"], "wheel_sha256": wheel,
                            "operator": scenario["operator"], "completed_at": scenario["completed_at"]}
                if any(data.get(key) != value for key, value in expected.items()):
                    raise ValueError("scenario, candidate, wheel or operator mismatch")
                if not isinstance(data.get("material"), dict) or not data["material"]:
                    raise ValueError("missing scenario material")
                for relative, digest in data["material"].items():
                    material = (root / relative).resolve()
                    if (Path(relative).is_absolute() or ".." in Path(relative).parts or material == receipt
                            or material not in covered or sha256(material) != digest):
                        raise ValueError("unverified scenario material")
            except (AttributeError, TypeError, KeyError, OSError, ValueError) as exc:
                errors.append(f"invalid patch trial {scenario['id']}: {exc}")
    return errors, not errors


def valid_timestamp(value: object) -> bool:
    if isinstance(value, datetime):
        return value.tzinfo is not None
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def valid_evidence(plan_path: Path, evidence: object) -> bool:
    if not isinstance(evidence, list) or not evidence or not all(isinstance(item, str) and item for item in evidence):
        return False
    return all(
        item.startswith("https://") or (plan_path.parent / item).resolve().is_file()
        for item in evidence
    )


def validate(plan_path: Path, version_file: Path, *, require_passed: bool) -> tuple[list[str], dict]:
    try:
        plan = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return [f"cannot read team trial plan: {exc}"], {}
    if not isinstance(plan, dict):
        return ["team trial plan must be a mapping"], {}
    errors: list[str] = []
    expected_version = version_file.read_text(encoding="utf-8").strip()
    if plan.get("schema_version") != "cirrodata.team-trial/v1":
        errors.append("unsupported team trial schema_version")
    if plan.get("product_version") != expected_version:
        errors.append("team trial product_version does not match VERSION")
    scenarios = plan.get("scenarios")
    if not isinstance(scenarios, list) or any(not isinstance(item, dict) for item in scenarios):
        return ['scenarios must be a list of mappings'], {}
    scenario_ids = [item.get('id') for item in scenarios]
    if any(not isinstance(item, str) or not item for item in scenario_ids):
        errors.append('team trial scenario IDs must be nonempty strings')
    if len(scenario_ids) != len(set(str(item) for item in scenario_ids)):
        errors.append('duplicate team trial scenario IDs are forbidden')
    scenario_map = {
        item.get("id"): item
        for item in scenarios or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    missing = REQUIRED_SCENARIOS - set(scenario_map)
    if set(scenario_map) - REQUIRED_SCENARIOS:
        errors.append('unknown team trial scenario IDs are forbidden')
    if missing:
        errors.append("missing team trial scenarios: " + ", ".join(sorted(missing)))
    required_evidence = [
        evidence
        for scenario in scenario_map.values()
        for evidence in (scenario.get("evidence") if isinstance(scenario.get("evidence"), list) else [])
        if isinstance(evidence, str)
    ]
    archive_errors, archive_verified = validate_evidence_archive(
        plan_path,
        plan.get("evidence_archive"),
        required_evidence, strict=expected_version in {"0.18.1", "0.19.0", "0.19.1", "0.19.2"}, scenarios=scenario_map.values(),
        binding=plan.get("candidate_binding"), wheel=plan.get("trial_wheel_sha256"), version=expected_version,
    )
    if expected_version in {"0.18.1", "0.19.0", "0.19.1", "0.19.2"} and require_passed and not archive_verified:
        errors.append("verified patch trial evidence archive required")
    errors.extend(archive_errors)
    allowed_statuses = {"pending", "passed", "failed"}
    for scenario_id, scenario in scenario_map.items():
        status = scenario.get("status")
        if status not in allowed_statuses:
            errors.append(f"scenario {scenario_id} has invalid status: {status!r}")
        if status == "passed":
            if not scenario.get("operator") or not valid_timestamp(scenario.get("completed_at")):
                errors.append(f"passed scenario {scenario_id} requires operator and timezone-aware completed_at")
            if not valid_evidence(plan_path, scenario.get("evidence")):
                errors.append(f"passed scenario {scenario_id} requires existing local or HTTPS evidence")
        if require_passed and status != "passed":
            errors.append(f"scenario {scenario_id} is not passed")
    approvals = plan.get("approvals")
    if not isinstance(approvals, list) or any(not isinstance(item, dict) for item in approvals):
        return [*errors, 'approvals must be a list of mappings'], {}
    roles = [item.get('role') for item in approvals]
    if any(not isinstance(item, str) or not item for item in roles):
        errors.append('release approval roles must be nonempty strings')
    if len(roles) != len(set(str(item) for item in roles)):
        errors.append('duplicate release approval roles are forbidden')
    approval_map = {
        item.get("role"): item
        for item in approvals or []
        if isinstance(item, dict) and isinstance(item.get("role"), str)
    }
    missing_approvals = REQUIRED_APPROVALS - set(approval_map)
    if set(approval_map) - REQUIRED_APPROVALS:
        errors.append('unknown release approval roles are forbidden')
    if missing_approvals:
        errors.append("missing team trial approvals: " + ", ".join(sorted(missing_approvals)))
    for role, approval in approval_map.items():
        status = approval.get("status")
        if status not in {"pending", "approved", "rejected"}:
            errors.append(f"approval {role} has invalid status: {status!r}")
        if status == "approved" and (
            not approval.get("reviewer") or not valid_timestamp(approval.get("reviewed_at"))
        ):
            errors.append(f"approved role {role} requires reviewer and timezone-aware reviewed_at")
        if require_passed and status != "approved":
            errors.append(f"approval {role} is not approved")
    approved_reviewers = [
        approval.get("reviewer")
        for role, approval in approval_map.items() if role in REQUIRED_APPROVALS
        if approval.get("status") == "approved"
    ]
    if len(approved_reviewers) == len(REQUIRED_APPROVALS) and len(set(approved_reviewers)) != len(approved_reviewers):
        errors.append("release_owner and pilot_operator approvals must use different reviewers")
    details = {
        "product_version": plan.get("product_version"),
        "scenario_count": len(scenario_map),
        "passed_scenarios": sum(item.get("status") == "passed" for item in scenario_map.values()),
        "approval_count": len(approval_map),
        "approved_roles": sum(item.get("status") == "approved" for item in approval_map.values()),
        "evidence_archive_verified": archive_verified,
    }
    return errors, details


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=ROOT / "release" / "team-trial-plan.yaml")
    parser.add_argument("--version-file", type=Path, default=ROOT / "VERSION")
    parser.add_argument("--require-passed", action="store_true")
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    errors, details = validate(args.plan, args.version_file, require_passed=args.require_passed)
    report = {"status": "passed" if not errors else "blocked", "errors": errors, **details}
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    mode = "release gate" if args.require_passed else "contract"
    print(f"Team trial {mode} valid: {details['passed_scenarios']}/{details['scenario_count']} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
