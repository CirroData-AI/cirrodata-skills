"""Exercise the approved 9+3 verifier on generated counter cases and archives only."""

from pathlib import Path
import subprocess
import sys

import pytest

from cirrodata_skills.prospective_journal import ARMS, PROFILE, digest
from evaluation import prospective_quality as quality, prospective_readiness as readiness
from evaluation import prospective_supplement as supplement
from tests.prospective_source_fixture import revised_archives
from tests.test_prospective_intake import batch_for, common as common, make_ref, stamp


def make_supplement(common, *, products=None, old_product=None, fault=None):
    evidence = common[0]

    def ref(name, data):
        return make_ref(evidence, name, data)

    old_ref, results_ref, products, protocol = batch_for(
        common, batch_id=supplement.BATCH_ID, revised=True, products=products,
    )
    batch, results = evidence.read(old_ref), evidence.read(results_ref)
    old_rules = batch["sampling_lock"]
    old_inventory = evidence.read(batch["source_inventory"])
    by_id = {seat["case_id"]: seat for seat in batch["cases"]}
    legacy_rows, new_rows = [], []
    initial_labels = {}
    for row, entry in zip(old_inventory["items"], results["cases"]):
        cid = row["case_id"]
        original = evidence.read(entry["label"])
        supplement_case = row["issue"] in (6, 11, 12)
        if supplement_case:
            initial = ref(f"prior-labels/{cid}.json", dict(original, reviewed_at=stamp(-1)))
        else:
            original.pop("reviewed_at")
            initial = ref(f"prior-labels/{cid}.json", dict(original, reviewed_on_utc="2026-11-22"))
        initial_labels[cid] = initial
        row["fixes"] = [f"synthetic-change-{row['issue']}"]
        if supplement_case:
            new_rows.append(dict(row, issue=row["issue"] + 100))
            by_id[cid]["issue"] += 100
        else:
            legacy_rows.append(dict(row, prior_first_attempts=dict.fromkeys(ARMS, 0), original_label=initial,
                                    original_reviewed_on_utc="2026-11-22"))

    backup = dict(new_rows[0], issue=206, case_id="syn-reserve", fixes=["synthetic-change-206"])
    ref("syn-reserve/input.original", evidence.read(
        evidence.reference(evidence.root / new_rows[0]["case_id"] / "input.original"), raw=True,
    ))
    new_rows.append(backup)
    blocked = dict(backup, issue=105, case_id="syn-gap", fixes=["synthetic-change-105"])
    ref("syn-gap/input.original", evidence.read(evidence.reference(evidence.root / "syn-reserve/input.original"), raw=True))
    new_rows.append(blocked)
    for cid, number, no_route in (("syn-excluded-human", 102, False), ("syn-excluded-mechanical", 101, True)):
        ref(f"{cid}/input.original", evidence.read(evidence.reference(evidence.root / "syn-reserve/input.original"), raw=True))
        new_rows.append(dict(backup, case_id=cid, issue=number, synthetic_no_route=no_route))
    if fault == "ranking":
        blocked["issue"] = 104
    if fault == "duplicate_fix":
        new_rows[0]["fixes"] = legacy_rows[0]["fixes"]
    if fault == "short_quota":
        new_rows.pop(2)
    originals = []
    for row in legacy_rows:
        label = evidence.read(row["original_label"])
        groups = [{key: [{"path": path, "blob": label["source_blobs"][path], "sha256": "3" * 64} for path in group[key]]
                   for key in ("required_files", "required_companions")} for group in label["responsibility_groups"]]
        originals.append({**{key: row[key] for key in ("issue", "domain", "problem_family", "doris_commit", "doris_tree",
                                                        "input_sha256")},
                          "query_sha256": digest(row["query"].encode()), "prior_case_id": row["case_id"], "groups": groups,
                          **{key: label[key] for key in ("cross_layer", "without_dedicated_path_rule")}})
    product = old_product or products["candidate"]
    gate = {"status": "BLOCKED", "required_seats": 12, "locked_seats": 0, "baseline_first_attempts": 0,
            "candidate_first_attempts": 0, "main_batch_score": None, "release_stage": "internal_only"}
    gaps = {"missing_necessary_binding": [6, 11], "defensive_review_only": [11, 12]}
    if fault == "gap_overlaps_retained":
        gaps["defensive_review_only"] = [1, 11]
    original_scope = "Synthetic prior independent retrieval and necessary test judgment"
    preparation = ref("prior-preparation.json", {
        "scope": "synthetic prior", "candidate": product["identity"]["commit"],
        "baseline": products["baseline"]["identity"]["commit"], "cohort_gate": gate, "signed_bindings": originals,
        "known_ineligible_or_missing_for_autonomous_scoring": gaps,
        "overlap_screen": {"distinct_reference_ids": list(range(1, 13)) + [999]},
        "existing_real_sampling_windows": [{"start_inclusive": supplement.END, "end_exclusive": "2026-08-24T00:00:00Z"}],
    })
    signback = ref("prior-signback.json", {
        "confirmed_retrieval_test_bindings": [row["issue"] for row in originals],
        "cohort": supplement.PRIOR_BATCH, "candidate": product["identity"]["commit"],
        "confirmation_scope": original_scope, "source_dispositions_confirmed": 12 if fault == "source_count" else 53,
        "labels_reviewed_with_dispositions": 12,
        "cohort_gate": gate, "outstanding": gaps, "signed_date_utc": "2026-11-22", "signed_time_of_day_utc": None,
        "recorded_at_utc": stamp(.56),
    })
    if fault == "prior_case_swapped":
        first, second = legacy_rows[:2]
        qualification = evidence.read(second["qualification"])
        qualification["case_id"] = first["case_id"]
        first.update(issue=second["issue"], input_sha256=second["input_sha256"],
                     qualification=ref("swapped-qualification.json", qualification))
    if fault == "prior_duty_swapped":
        label = evidence.read(legacy_rows[0]["original_label"])
        label["responsibility_groups"][0]["required_files"] = ["other/math.cpp"]
        legacy_rows[0]["original_label"] = ref("swapped-prior-label.json", label)
    prior = ref("prior.json", {
        "format": "cirrodata.prospective-retained/v1", "prior_batch_id": supplement.PRIOR_BATCH, "original_locked_seats": 0,
        "original_first_attempts": dict.fromkeys(ARMS, 0), "baseline": products["baseline"]["identity"],
        "candidate": product["identity"], "wheel": product["wheel"], "manifest": product["manifest"],
        "preparation": preparation, "signback": signback,
        "retained": legacy_rows, "sampling_lock": old_rules, "source_inventory": batch["source_inventory"],
        "sampling_revision": batch["sampling_revision"],
    })
    supplement_path = Path(__file__).resolve().parents[1] / "evaluation/protocols/doris-supplement-b78974d3.md"
    revision = ref("supplement-protocol.md", supplement_path.read_bytes())
    seen = ref("supplement-seen.json", {"locked_at": stamp(.6),
               "issue_ids": list(range(1, 13)) + [999], "fixes": [key for row in legacy_rows for key in row["fixes"]]})
    reviews = ref("prior-ci-and-reviews.txt", b"synthetic exact-candidate review evidence")
    opening = ref("supplement-opening.json", {
        "batch_id": supplement.BATCH_ID, "protocol": revision, "arms": batch["arms"], "seen_lock": seen, "prior": prior,
        "window_unopened": True, "selector_independent": True, "seen_history_verified": True, "candidate_ci_passed": True,
        "historical_regressions_passed": True, "independent_candidate_review_passed": True,
        "synthetic_verification_passed": True, "reviewer": "synthetic-opening-reviewer", "reviewed_at": stamp(.65),
        **dict.fromkeys(("candidate_ci", "historical_regressions", "independent_candidate_review", "synthetic_verification"), reviews),
    })
    lock = ref("supplement-lock.json", {
        "format": "cirrodata.prospective-supplement-prelock/v1", "batch_id": supplement.BATCH_ID,
        "scope": batch["scope"], "protocol": revision, "arms": batch["arms"], "query": supplement.QUERY,
        "closed_from": supplement.START, "closed_until": "2026-05-27T00:00:00Z" if fault == "window" else supplement.END,
        "quota": supplement.QUOTAS, "source_opened": False, "seats_locked": 0, "arms_started": 0,
        "domains": list(quality.DOMAINS), "locked_at": stamp(.7), "opening_review": opening, "prior": prior,
        "seen_lock": seen,
    })
    inventory = {}
    archive_times = {-10: .7, -9: .71, -8: .72, -7: .73, -6: .74, .5: .85}
    revised_archives(evidence, make_ref, new_rows, {"bug_label": "fixture", "domains": list(quality.DOMAINS)}, inventory,
                     lambda seconds: stamp(archive_times.get(seconds, seconds)), directory="supplement-raw",
                     query=supplement.QUERY, start_date=supplement.START, end_date=supplement.END,
                     close="2026-03-12T12:00:00Z", created="2026-02-26T12:00:00Z", rename="2026-03-13T12:00:00Z",
                     fault="hash_drift" if fault == "source_hash" else None)
    for row in new_rows:
        cid = row["case_id"]
        if cid in ("syn-excluded-human", "syn-excluded-mechanical"):
            reason = "no_bound_affected_tree" if cid == "syn-excluded-human" else "no_qualifying_label_or_recoverable_form"
            basis = "Original counter report identifies no exact affected tree" if cid == "syn-excluded-human" else "No bug route"
            row.update(source_eligibility="excluded", measurement_eligibility="not_applicable",
                       exclusion_reason=reason, basis=basis)
            disputed = fault == "semantic_exclusion_disputed" and cid == "syn-excluded-human"
            if disputed or (fault == "mechanical_row_disputed" and cid == "syn-excluded-mechanical"):
                row["unresolved_disagreement"] = True
            if cid == "syn-excluded-human" and fault != "launder_earlier_exclusion":
                original = evidence.read(row["qualification"])
                review = {
                    **{key: original[key] for key in ("issue", "route", "initial_title_sha256", "initial_body_sha256")},
                    "batch_id": supplement.BATCH_ID, "reason": reason, "basis": basis,
                    "independent": True, "saw_predictions": False, "reviewer": "synthetic-source-reviewer",
                    "reviewed_at": stamp(.9), "evidence": [reviews],
                    "disagreement_resolved": not disputed,
                    "unresolved_disagreement": disputed or fault == "exclusion_receipt_contradicts",
                }
                if fault == "exclusion_resolution_missing":
                    review.pop("disagreement_resolved")
                row["source_exclusion_review"] = ref("source-exclusion/earlier-synthetic.json", review)
            if cid == "syn-excluded-human" and fault == "fake_mechanical_exclusion":
                row["exclusion_reason"] = "no_qualifying_label_or_recoverable_form"
            continue
        measurement = "missing_same_tree_test" if cid == "syn-gap" and fault != "ranking" else "eligible"
        if cid == "syn-gap" and fault == "qualification_receipt_contradicts":
            original_review = evidence.read(row["qualification"])
            original_review["unresolved_disagreement"] = True
            row["qualification"] = ref("qualification/disputed-synthetic.json", original_review)
        original = initial_labels.get(cid, initial_labels["syn-005"])
        if fault == "no_same_tree_test" and cid == "syn-005":
            preseat = evidence.read(original)
            preseat["responsibility_groups"][0]["required_companions"] = []
            original = ref("prior-labels/no-test.json", preseat)
        row.update(source_eligibility="eligible", measurement_eligibility=measurement, basis="synthetic adjudication",
                   measurement_review=ref(f"measurement/{cid}.json", {
            "batch_id": supplement.BATCH_ID, "qualification": row["qualification"],
            "decision": measurement, "independent": True, "saw_predictions": False,
            "disagreement_resolved": True, "reviewed_at": stamp(.9), "reviewer": "synthetic-measurement-reviewer",
            "unresolved_disagreement": cid == "syn-gap" and fault == "measurement_receipt_contradicts",
            "preseat_label": original,
        }))
    exported = ref("supplement-inventory.json", dict(inventory, format="cirrodata.prospective-source-inventory/v1",
                   sampling_lock=lock, items=new_rows, reported_total=len(new_rows), pagination_complete=True,
                   exported_at=stamp(.8)))
    if fault == "duplicate_case":
        by_id["syn-001"]["case_id"] = "syn-000"
    if fault == "input_drift":
        by_id["syn-001"]["input_sha256"] = "5" * 64
    batch.update(sampling_revision=revision, sampling_lock=lock, source_inventory=exported)
    claim = ref("supplement-batch.json", batch)
    results["batch"] = claim
    final_labels = {}
    for entry in results["cases"]:
        cid = entry["case_id"]
        label = evidence.read(entry["label"])
        label.update(batch=claim, arms=batch["arms"])
        if cid in {row["case_id"] for row in legacy_rows}:
            label["original_label"] = initial_labels[cid]
        if fault == "unsigned" and cid == "syn-005":
            label["reviewer"] = ""
        if fault == "duty_drift" and cid == "syn-000":
            group = label["responsibility_groups"][0]
            group["required_files"].append("other/math.cpp")
        entry["label"] = ref(f"labels/{cid}.json", label)
        final_labels[cid] = {key: entry[key] for key in ("label", "tree", "indexes")}
    confirmed = ref("retained-confirmation.json", {
        "batch": old_ref if fault == "reuse_confirmation" else claim, "arms": batch["arms"], "protocol": revision,
        "prior": prior, "retained": {row["case_id"]: row["original_label"] for row in legacy_rows},
        "original_confirmation_scope": original_scope, "verified_unchanged": True, "reviewer": "synthetic-retention-reviewer", "participated_in_development": False,
        "saw_rankings": False, "saw_arm_identities": False, "reviewed_at": stamp(5),
    })
    labels = ref("supplement-labels.json", {
        "format": "cirrodata.prospective-supplement-labels/v1", "batch": claim, "arms": batch["arms"],
        "labels": final_labels, "retained_confirmation": confirmed, "sealed_at": stamp(6.5 if fault == "early_release" else 5.5),
    })
    results["label_lock"] = labels
    return claim, labels, ref("supplement-results.json", results), products, protocol


def cli_args(evidence, claim, mode, target, output):
    hash_option = "--results-sha256" if mode == "--results" else "--label-lock-sha256"
    return [sys.executable, "-m", "evaluation.prospective_quality", "--evidence", str(evidence.root),
            "--batch", claim["path"], "--batch-sha256", claim["sha256"], mode, target["path"],
            hash_option, target["sha256"], "--output", str(evidence.root / output)]


def test_nine_plus_three_runs_lock_and_score_commands(common):
    evidence = common[0]
    claim, labels, results, products, protocol = make_supplement(common)
    for mode, ref, name in (("--verify-label-lock", labels, "preflight.json"), ("--results", results, "score.json")):
        subprocess.run(cli_args(evidence, claim, mode, ref, name), check=True)
    lock, score = [evidence.read(evidence.reference(evidence.root / name)) for name in ("preflight.json", "score.json")]
    assert lock["status"] == "verified" and score["status"] == "passed"
    assert score["registered_seats"] == score["scored"] == score["attempt_denominator"] == 12
    assert score["metrics"]["candidate"]["complete_hits"] == 10
    assert score["metrics"]["baseline"]["complete_hits"] == 0
    assert score["strata"]["retained"]["pair_denominator"] == 9
    assert score["strata"]["supplement"]["pair_denominator"] == 3
    assert score["strata"]["supplement"]["eligibility_counts"] == {"eligible": 4, "eligible_not_selected": 1,
                                                                "missing_same_tree_test": 1, "source_excluded": 2}
    batch = evidence.read(claim)
    assert sum(score["domain_counts"].values()) == 12
    source = Path(__file__).resolve().parents[1]
    impl = readiness.implementation(source, supplement=True)
    record = make_ref(evidence, "supplement-product.json", {
        "format": "cirrodata.prospective-product/v1", "profile": PROFILE, "arms": products, "protocol": protocol,
        "scope": "synthetic", "sampling_revision": batch["sampling_revision"], "implementation": impl,
    })
    readiness.verify_product(evidence, record, source, products["candidate"]["identity"])
    altered = dict(impl)
    altered.pop("evaluation/prospective_supplement.py")
    invalid = make_ref(evidence, "supplement-product-no-supplement.json", dict(evidence.read(record), implementation=altered))
    with pytest.raises(ValueError, match="implementation"):
        readiness.verify_product(evidence, invalid, source, products["candidate"]["identity"])


@pytest.mark.parametrize(("fault", "reason"), [
    ("window", "window"), ("ranking", "ordered supplement three"), ("duplicate_case", "ambiguous seat identity"),
    ("duplicate_fix", "common fix"), ("unsigned", "independent blind label"),
    ("source_hash", "hash"), ("reuse_confirmation", "independent confirmation"),
    ("no_same_tree_test", "needs production and test"), ("duty_drift", "signed label duties drifted"),
    ("prior_case_swapped", "sealed preparation binding"), ("prior_duty_swapped", "signed preparation path/blob"),
    ("short_quota", "quota not met"), ("input_drift", "signed source binding"),
    ("source_count", "scope or disposition denominator"), ("gap_overlaps_retained", "overlap retained seats"),
    ("launder_earlier_exclusion", "requires independent source exclusion review"),
    ("fake_mechanical_exclusion", "invalid source exclusion reason"),
    ("semantic_exclusion_disputed", "unresolved disagreement in supplement inventory"),
    ("mechanical_row_disputed", "unresolved disagreement in supplement inventory"),
    ("exclusion_receipt_contradicts", "source exclusion disagreement is unresolved"),
    ("exclusion_resolution_missing", "source exclusion disagreement is unresolved"),
    ("qualification_receipt_contradicts", "unresolved disagreement in source qualification"),
    ("measurement_receipt_contradicts", "unresolved disagreement in supplement measurement"),
])
def test_supplement_preflight_rejects_incomplete_or_rebound_material(common, fault, reason):
    evidence = common[0]
    claim, labels, *_ = make_supplement(common, fault=fault)
    completed = subprocess.run(cli_args(evidence, claim, "--verify-label-lock", labels, "blocked.json"), check=False)
    assert completed.returncode == 2
    result = evidence.read(evidence.reference(evidence.root / "blocked.json"))
    assert result["status"] == "blocked" and reason in result["gaps"][0]


def test_first_arm_release_before_joint_seal_cannot_score(common):
    evidence = common[0]
    claim, labels, results, *_ = make_supplement(common, fault="early_release")
    assert quality.verify_lock(evidence, claim, labels)["status"] == "verified"
    result = quality.evaluate(evidence, claim, results)
    assert result["status"] == "blocked" and result["scored"] == 0
    assert all("predates the joint" in gap for gap in result["gaps"][:12])
