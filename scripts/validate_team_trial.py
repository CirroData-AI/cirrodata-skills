#!/usr/bin/env python3
"""Validate the v0.4 team trial contract and optional release gate."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import yaml


VERSION = "2026-08-14-v1-team-trial-gate"
ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SCENARIOS = {
    "fresh_install_and_skill_discovery",
    "candidate_prepare_without_worktree_mutation",
    "environment_blocked_stops_commit",
    "issue_verified_local_delivery",
}
REQUIRED_APPROVALS = {"release_owner", "pilot_operator"}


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
    scenario_map = {
        item.get("id"): item
        for item in scenarios or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    missing = REQUIRED_SCENARIOS - set(scenario_map)
    if missing:
        errors.append("missing team trial scenarios: " + ", ".join(sorted(missing)))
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
    approval_map = {
        item.get("role"): item
        for item in approvals or []
        if isinstance(item, dict) and isinstance(item.get("role"), str)
    }
    missing_approvals = REQUIRED_APPROVALS - set(approval_map)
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
        for approval in approval_map.values()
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
