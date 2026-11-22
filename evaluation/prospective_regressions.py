"""Recheck the two historical nine-case contracts without running affected workloads."""
from __future__ import annotations

import argparse
from pathlib import Path

from cirrodata_skills.prospective_journal import Evidence, require, seal
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from scripts.compare_localization_reports import by_case, compare

ENGINEERING_BASELINE_SHA = "ed068a51d361a32547e8fcd86c2e50d39a6b1428480b8c81ca3429efa265bcdb"
QUALITY_BASELINE_SHA = "ba1013fe0f0c9026e691efcc73272efa616beccb95d119c99a7b2d6c8b859031"
QUALITY_LOCK_SHA = "c6309d6c7d642a0f3791f8789334cfb1bc60e08824dde3ffe96714018f8b9713"
OLD_CANDIDATE = "94ebad8a7ae0c17d20629c7dfa40e39417ff42aa"


def engineering(evidence, baseline_ref, current_ref, commit):
    require(baseline_ref["sha256"] == ENGINEERING_BASELINE_SHA, "wrong engineering nine-case baseline")
    baseline, current = evidence.read(baseline_ref), evidence.read(current_ref)
    require(current["provenance"]["control_plane_commits"] == [commit], "engineering nine-case result belongs to another candidate")
    require(len(baseline["case_results"]) == len(current["case_results"]) == 9, "engineering cohort requires nine cases")
    problems = compare(baseline, current)
    old, new = by_case(baseline), by_case(current)
    rows = []
    for cid in sorted(old):
        before, after = old[cid], new.get(cid, {})
        rows.append({"case_id": cid, "baseline_source": before.get("root_cause_group_recalled"),
                     "candidate_source": after.get("root_cause_group_recalled"),
                     "baseline_unrelated": before.get("unrelated_allowed_files", []),
                     "candidate_unrelated": after.get("unrelated_allowed_files"),
                     "candidate_tests_exact": after.get("required_tests_exact"),
                     "candidate_untouched": after.get("worktree_unchanged_before_executor")})
    return {"status": "passed" if not problems else "failed", "candidate_commit": commit,
            "baseline": baseline_ref, "current": current_ref, "cases": rows, "errors": problems}


def quality(evidence, baseline_ref, lock_ref, current_ref, manifest_ref, commit):
    require(baseline_ref["sha256"] == QUALITY_BASELINE_SHA and lock_ref["sha256"] == QUALITY_LOCK_SHA,
            "wrong original quality regression references")
    baseline, lock, current, arms = (evidence.read(ref) for ref in (baseline_ref, lock_ref, current_ref, manifest_ref))
    require(current["format"] == baseline["format"] == "investigation-paired-quality/v2"
            and current["candidate_manifest_sha256"] == manifest_ref["sha256"]
            and current["baseline_manifest_sha256"] == baseline["baseline_manifest_sha256"]
            and current["thresholds_sha256"] == baseline["thresholds_sha256"]
            and current["scoring_protocol_sha256"] == baseline["scoring_protocol_sha256"]
            and current["summary_sha256"] == baseline["summary_sha256"]
            and current["attempt_denominator"] == 20, "quality replay is not from the original protocol")
    frozen_ids = {item["case_id"] for item in lock["cases"]}
    old = {row["case_id"]: row for row in baseline["cases"]}
    new = {row["case_id"]: row for row in current["cases"]}
    require(len(frozen_ids) == 15 and len(new) == len(current["cases"]) == 20
            and set(old) == set(new) == set(arms["cases"])
            and all(row["control_commit"] == commit for row in arms["cases"].values()),
            "frozen 20-row history or candidate identity differs")
    # The special missing original remains explicit; it cannot appear as a proven historical attempt.
    missing = "community-66024-v1"
    require(new[missing]["candidate"] is None and new[missing]["baseline"] is None
            and arms["cases"][missing]["outcome"] == "unavailable", "historical missing attempt was replaced")
    rows = []
    problems = []
    for cid in sorted(frozen_ids):
        before, after = old[cid], new[cid]
        if before["assistance"] != "autonomous" or before["candidate"] is None:
            continue
        hit = before["candidate"]["complete_responsibility_hit"]
        observed = after["candidate"]
        if observed is None or after["assistance"] != "autonomous":
            problems.append(cid + ": original scored case is missing")
        elif hit and observed["complete_responsibility_hit"] is not True:
            problems.append(cid + ": frozen complete hit regressed")
        rows.append({"case_id": cid, "baseline_complete": hit,
                     "candidate_complete": None if observed is None else observed["complete_responsibility_hit"],
                     "baseline_unrelated": before["candidate"]["unrelated_files"],
                     "candidate_unrelated": None if observed is None else observed["unrelated_files"],
                     "candidate_context": None if observed is None else observed["context_files"]})
    require(len(rows) == 9 and sum(row["baseline_complete"] for row in rows) == 8, "wrong quality nine-case cohort")
    observed = [row for row in rows if row["candidate_context"] is not None]
    counts = {"complete": sum(row["candidate_complete"] for row in observed),
              "unrelated": sum(row["candidate_unrelated"] for row in observed),
              "context": sum(row["candidate_context"] for row in observed)}
    if counts["context"] == 0 or counts["unrelated"] * 84 > 33 * counts["context"]:
        problems.append("quality nine-case noise exceeded 33/84 or has no denominator")
    return {"status": "passed" if not problems else "failed", "candidate_commit": commit, "cases": rows,
            "counts": counts, "errors": problems, "input_lock": lock_ref, "baseline": baseline_ref,
            "current": current_ref, "candidate_manifest": manifest_ref,
            "retained_gap": missing, "attempt_denominator": 20}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--index", required=True, help="Relative regression inputs JSON")
    parser.add_argument("--index-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", default=OLD_CANDIDATE)
    args = parser.parse_args()
    evidence = Evidence(args.evidence)
    inputs = evidence.read({"path": args.index, "sha256": args.index_sha256})
    results = {"engineering_nine": engineering(evidence, **inputs["engineering"], commit=args.commit),
               "quality_nine": quality(evidence, **inputs["quality"], commit=args.commit)}
    evidence.verify()
    seal(args.output, results)
    return 0 if all(row["status"] == "passed" for row in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
