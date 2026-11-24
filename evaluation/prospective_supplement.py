"""Admission and label seal for the approved two-window 9+3 Doris cohort."""

from collections import Counter
from datetime import date, timedelta

from cirrodata_skills.prospective_journal import (
    ARMS, BASELINE, digest, is_hash, require, timestamp, wheel_payload_digest,
)
from evaluation.prospective_source import (
    fetch_archived_sources, qualify, structural_source, verify_archived_responses,
)

REVISION_SHA = "b78974d3384b5ad50a9704464dc3a7f999a28c528f04b3f5a72205abfbc6e7c8"
BATCH_ID = "main-batch-b78974d3"
PRIOR_BATCH = "main-batch-8453b9f1"
QUERY = "repo:apache/doris is:issue is:closed closed:2026-02-25..2026-05-25"
START = "2026-02-25T00:00:00Z"
END = "2026-05-26T00:00:00Z"
QUOTAS = {"LOAD/protocol": 1, "auth/transaction": 2}
OLD_CANDIDATE = {
    "commit": "4f4cf6fca37960ac16917d34d6cb6f61d368b4d7",
    "tree": "f94059ca3324ebfccb1be474f8912537560b4ba5",
    "wheel_sha256": "4cbe078dd0cc208d5cdc67d2c916c59d799f9b61f605a7271f45229be3f3d67c",
    "manifest_sha256": "d769ba44beb324f93743c1bfcc950b57930467fb3cbdeab6ad7506097b040b52",
    "version": "0.18.0rc1",
}
PRIOR_PREPARATION = "338b36cbf5dcc8ec6b58341028bb77635108febee2658a254694ac3a5cb25ee5"
PRIOR_SIGNBACK = "3f00b08ad2d3b496540272ebd1837f46bd74123888ec0d19e8d7752467ea9b88"
AUTHORIZED_AT = "2026-11-24T01:06:58Z"
SEAT_FIELDS = ("issue", "case_id", "domain", "problem_family", "doris_commit", "doris_tree", "input_sha256", "query")
LABEL_FIELDS = (
    "case_id", "domain", "problem_family", "doris_tree", "input_sha256", "applicability", "assistance",
    "unresolved_disagreement", "cross_layer", "without_dedicated_path_rule", "responsibility_groups", "source_blobs",
)


def verify_revision(evidence, ref):
    require(ref["sha256"] == REVISION_SHA, "unapproved 9+3 sampling revision")
    evidence.read(ref, raw=True)


def fixes(row):
    keys = row["fixes"]
    require(isinstance(keys, list) and all(isinstance(key, str) and key.strip() for key in keys)
            and len(keys) == len(set(keys)), "missing or ambiguous common-fix review keys")
    return set(keys)


def identity_match(seat, source):
    require(all(seat[key] == source[key] for key in SEAT_FIELDS), "seat differs from signed source binding")


def responsibility_signature(groups, blobs):
    """Compare unordered alternatives without combining paths across groups."""
    require(isinstance(groups, list) and 1 <= len(groups) <= 32, "missing original responsibility alternatives")
    alternatives = []
    for group in groups:
        sides = []
        for key in ("required_files", "required_companions"):
            entries = group[key]
            require(isinstance(entries, list) and entries, "missing signed responsibility paths")
            paths = []
            for entry in entries:
                path, blob = (entry, blobs[entry]) if isinstance(entry, str) else (entry["path"], entry["blob"])
                require(isinstance(path, str) and is_hash(blob, 40), "invalid original path/blob")
                paths.append((path, blob))
            sides.append(tuple(sorted(paths)))
        alternatives.append(tuple(sides))
    require(len(set(alternatives)) == len(alternatives), "duplicate signed responsibility alternative")
    return tuple(sorted(alternatives))


def prior_signatures(evidence, old):
    preparation = evidence.read(old["preparation"])
    signback = evidence.read(old["signback"])
    entries = preparation["signed_bindings"]
    require(isinstance(entries, list) and len(entries) == 9, "sealed prior preparation must contain nine signed bindings")
    indexed = {entry["prior_case_id"]: entry for entry in entries}
    issues = {entry["issue"] for entry in entries}
    confirmed = signback["confirmed_retrieval_test_bindings"]
    require(len(indexed) == len(issues) == 9 and isinstance(confirmed, list) and len(confirmed) == 9
            and all(type(issue) is int and issue > 0 for issue in confirmed) and set(confirmed) == issues,
            "original sign-back does not confirm the same nine preparation bindings")
    for record, product, identity in (
        (preparation, "baseline", old["baseline"]),
        (preparation, "candidate", old["candidate"]),
        (signback, "candidate", old["candidate"]),
    ):
        short = record[product]
        require(isinstance(short, str) and 7 <= len(short) <= 40 and identity["commit"].startswith(short),
                "original signed product identity differs")
    require(signback["cohort"] in (PRIOR_BATCH, PRIOR_BATCH.removeprefix("main-batch-"))
            and isinstance(signback["confirmation_scope"], str) and signback["confirmation_scope"].strip()
            and signback["source_dispositions_confirmed"] == 53
            and signback["labels_reviewed_with_dispositions"] == 12,
            "original sign-back scope or disposition denominator differs")
    for gate in (preparation["cohort_gate"], signback["cohort_gate"]):
        require(gate["status"].casefold() == "blocked" and gate["required_seats"] == 12 and gate["main_batch_score"] is None
                and gate["locked_seats"] == gate["baseline_first_attempts"] == gate["candidate_first_attempts"] == 0,
                "original blocked cohort denominator or run status differs")
    gaps = preparation["known_ineligible_or_missing_for_autonomous_scoring"]
    outstanding = signback["outstanding"]
    require(gaps.keys() == outstanding.keys() == {"missing_necessary_binding", "defensive_review_only"},
            "original unresolved dispositions differ from sign-back")
    for reason, values in gaps.items():
        confirmed_values = outstanding[reason]
        require(isinstance(values, list) and isinstance(confirmed_values, list)
                and all(type(issue) is int and issue > 0 for issue in values + confirmed_values)
                and len(set(values)) == len(values) and len(set(confirmed_values)) == len(confirmed_values)
                and set(values) == set(confirmed_values), "original unresolved dispositions differ from sign-back")
    gap_ids = set(gaps["missing_necessary_binding"]) | set(gaps["defensive_review_only"])
    require(len(gap_ids) == 3 and not issues.intersection(gap_ids),
            "original unresolved cases overlap retained seats or change the denominator")
    exposure = preparation["overlap_screen"]["distinct_reference_ids"]
    require(isinstance(exposure, list) and len(exposure) == len(set(exposure))
            and all(type(number) is int and number > 0 for number in exposure),
            "original exposure screen has ambiguous issue identities")
    for window in preparation["existing_real_sampling_windows"]:
        bounds = (window["start_inclusive"], window["end_exclusive"])
        start, end = (timestamp(value + "T00:00:00Z" if len(value) == 10 else value) for value in bounds)
        require(start < end and (end <= timestamp(START) or timestamp(END) <= start),
                "approved supplement overlaps an already opened source window")
    original_date = date.fromisoformat(signback["signed_date_utc"])
    received = timestamp(signback["recorded_at_utc"])
    require(signback["signed_time_of_day_utc"] is None and original_date <= received.date(),
            "original sign-back date or separately recorded receipt differs")
    return indexed, original_date, received, set(exposure), gap_ids, signback["confirmation_scope"]


def verify_retained_original(evidence, row, original, original_date):
    mapping = {"issue": "issue", "case_id": "prior_case_id", "domain": "domain", "problem_family": "problem_family",
               "doris_commit": "doris_commit", "doris_tree": "doris_tree", "input_sha256": "input_sha256"}
    require(all(row[key] == original[previous] for key, previous in mapping.items())
            and digest(row["query"].encode()) == original["query_sha256"],
            "retained seat differs from the sealed preparation binding")
    normalized = evidence.read(row["original_label"])
    require(all(isinstance(entry, dict) and is_hash(entry["sha256"])
                for group in original["groups"] for key in ("required_files", "required_companions") for entry in group[key]),
            "original signed paths lack their archived byte hashes")
    require(all(normalized[key] == original[key] for key in ("cross_layer", "without_dedicated_path_rule"))
            and responsibility_signature(normalized["responsibility_groups"], normalized["source_blobs"])
            == responsibility_signature(original["groups"], original.get("source_blobs", {})),
            "retained duties differ from the signed preparation path/blob alternatives")
    require(row["original_reviewed_on_utc"] == original_date.isoformat()
            and normalized["reviewed_on_utc"] == original_date.isoformat(),
            "retained original review date drift")


def verify_opening(evidence, claim, prelock_ref, lock_at):
    prelock = evidence.read(prelock_ref)
    opened = timestamp(prelock["locked_at"])
    require(prelock["format"] == "cirrodata.prospective-supplement-prelock/v1"
            and prelock["batch_id"] == claim["batch_id"] == BATCH_ID and prelock["scope"] == claim["scope"]
            and prelock["protocol"] == claim["sampling_revision"] and prelock["arms"] == claim["arms"]
            and prelock["query"] == QUERY and timestamp(prelock["closed_from"]) == timestamp(START)
            and timestamp(prelock["closed_until"]) == timestamp(END) and prelock["quota"] == QUOTAS
            and timestamp(END) - timestamp(START) == timedelta(days=90) and timestamp(END) <= opened <= lock_at
            and prelock["source_opened"] is False and prelock["seats_locked"] == prelock["arms_started"] == 0,
            "supplement opening differs from the approved batch, window, quotas or arms")
    real = claim["scope"] == "prospective"
    if real:
        require(timestamp(AUTHORIZED_AT) <= opened, "supplement prelock predates approval")
    opening = evidence.read(prelock["opening_review"])
    require(opening["batch_id"] == claim["batch_id"] and opening["protocol"] == claim["sampling_revision"]
            and opening["arms"] == claim["arms"] and opening["seen_lock"] == prelock["seen_lock"]
            and opening["prior"] == prelock["prior"]
            and all(opening[key] is True for key in (
                "window_unopened", "selector_independent", "seen_history_verified", "candidate_ci_passed",
                "historical_regressions_passed", "independent_candidate_review_passed",
                "synthetic_verification_passed",
            ))
            and isinstance(opening["reviewer"], str) and opening["reviewer"].strip()
            and timestamp(opening["reviewed_at"]) <= opened,
            "independent pre-open verification is incomplete or bound to another batch")
    if real:
        from evaluation.prospective_readiness import identity, verify_ci

        require(set(prelock["arm_manifests"]) == set(ARMS), "both exact arm manifests required before opening")
        for arm, expected in claim["arms"].items():
            identity(evidence, {"identity": expected, "wheel": claim["arm_artifacts"][arm],
                                "manifest": prelock["arm_manifests"][arm]})
        verify_ci(evidence, evidence.read(opening["candidate_ci"]), claim["arms"]["candidate"], claim["scope"])
    else:
        evidence.read(opening["candidate_ci"], raw=True)
    for key in ("historical_regressions", "independent_candidate_review", "synthetic_verification"):
        evidence.read(opening[key], raw=True)
    return prelock, opened, verify_retained_product(evidence, claim, prelock["prior"])


def verify_retained_product(evidence, claim, prior_ref):
    real = claim["scope"] == "prospective"
    old = evidence.read(prior_ref)
    require(old["prior_batch_id"] == PRIOR_BATCH and old["format"] == "cirrodata.prospective-retained/v1"
            and old["original_locked_seats"] == 0 and old["original_first_attempts"] == dict.fromkeys(ARMS, 0)
            and old["baseline"] == claim["arms"]["baseline"], "retained batch or baseline drift")
    if real:
        require(old["preparation"]["sha256"] == PRIOR_PREPARATION and old["signback"]["sha256"] == PRIOR_SIGNBACK
                and old["candidate"] == OLD_CANDIDATE
                and all(old["baseline"][key] == value for key, value in BASELINE.items()),
                "retained original sign-back, preparation, or product binding drift")
    require(old["wheel"]["sha256"] == old["candidate"]["wheel_sha256"]
            and old["manifest"]["sha256"] == old["candidate"]["manifest_sha256"], "old product archive drift")
    manifest = evidence.read(old["manifest"])
    require(manifest["source_commit"] == old["candidate"]["commit"] and manifest["source_dirty"] is False
            and manifest["product_version"] == old["candidate"]["version"]
            and any(entry["sha256"] == old["wheel"]["sha256"] for entry in manifest["artifacts"]),
            "old release manifest does not bind the sign-back product")
    previous = wheel_payload_digest(evidence.read(old["wheel"], raw=True))
    current = wheel_payload_digest(evidence.read(claim["arm_artifacts"]["candidate"], raw=True))
    require(previous == current, "repackaged retrieval/index wheel payload differs")
    return old


def undisputed(record):
    """Reject explicit unresolved or contradictory dispute markers."""
    return (record.get("unresolved_disagreement", False) is False
            and record.get("disagreement_resolved", True) is True
            and record.get("decisions_resolved", True) is True)


def verify_exclusion(evidence, item, source, claim, exported_at, lock_at):
    require(item["measurement_eligibility"] == "not_applicable", "excluded source cannot enter measurement")
    reason = item["exclusion_reason"]
    if source["route"] is None:
        require(reason == "no_qualifying_label_or_recoverable_form", "mechanical source exclusion differs from original report")
        return
    if source["direct_locator"]:
        require(reason == "direct_locator", "mechanical source exclusion differs from original locator")
        return
    require(reason in {"not_real_defect", "support_or_enhancement", "no_bound_affected_tree", "prior_exposure",
                       "duplicate_or_same_fix", "insufficient_source_evidence"},
            "qualified original report has an invalid source exclusion reason")
    require("source_exclusion_review" in item, "qualified original report requires independent source exclusion review")
    review = evidence.read(item["source_exclusion_review"])
    require(review.get("disagreement_resolved") is True and undisputed(review),
            "source exclusion disagreement is unresolved")
    require(review["batch_id"] == claim["batch_id"] and review["issue"] == item["issue"]
            and review["route"] == source["route"] and review["reason"] == reason
            and review["basis"] == item["basis"]
            and review["initial_title_sha256"] == digest(source["title"].encode())
            and review["initial_body_sha256"] == digest(source["body"].encode())
            and review["independent"] is True and review["saw_predictions"] is False
            and isinstance(review["reviewer"], str) and review["reviewer"].strip()
            and exported_at <= timestamp(review["reviewed_at"]) <= lock_at,
            "independent source exclusion review differs from the original report, reason or batch")
    require(isinstance(review["evidence"], list) and review["evidence"], "source exclusion review evidence missing")
    for ref in review["evidence"]:
        evidence.read(ref, raw=True)


def verify_retained(evidence, claim, prelock, opened, old, domains):
    prior_rules = evidence.read(old["sampling_lock"])
    prior_inventory = evidence.read(old["source_inventory"])
    require(timestamp(prior_rules["closed_from"]) == timestamp(END)
            and prior_inventory["sampling_lock"] == old["sampling_lock"]
            and prior_inventory["query"] == prior_rules["query"]
            and prior_inventory["pagination_complete"] is True and prior_inventory["reported_total"] >= 12
            and prior_rules["scope"] == claim["scope"],
            "retained source inventory is unbound or not from the original window")
    prior_exported = timestamp(prior_inventory["exported_at"])
    require(timestamp(prior_rules["locked_at"]) <= prior_exported <= opened,
            "retained archive must be frozen before the new opening")
    original, histories, prior_exposure = fetch_archived_sources(
        evidence, prior_rules, old["sampling_revision"], claim["scope"], prior_inventory, prior_exported,
    )

    already = evidence.read(prelock["seen_lock"])
    ids, fix_keys = already["issue_ids"], already["fixes"]
    require(isinstance(ids, list) and all(type(number) is int and number > 0 for number in ids)
            and len(ids) == len(set(ids)) and (claim["scope"] != "prospective" or len(ids) >= 414)
            and (set(original) | prior_exposure) <= set(ids)
            and timestamp(already["locked_at"]) <= opened, "pre-open exposure inventory omits previous issues")
    occupied, occupied_fixes = set(ids), fixes({"fixes": fix_keys})

    original_bindings, original_date, received, old_exposure, old_gaps, original_scope = prior_signatures(evidence, old)
    require(received <= opened and old_exposure <= occupied and old_gaps <= original.keys(),
            "original sign-back receipt, exposure or excluded nominations are missing")
    retained = {}
    require(len(old["retained"]) == 9, "nine prior signed bindings required")
    for row in old["retained"]:
        issue, case_id = row["issue"], row["case_id"]
        require(issue in original and issue not in prior_exposure and case_id not in retained
                and row["domain"] in domains and row["prior_first_attempts"] == dict.fromkeys(ARMS, 0)
                and issue not in {entry["issue"] for entry in retained.values()},
                "duplicate, exposed or unbound retained source")
        qualify(evidence, row, structural_source(original[issue], histories[issue]), issue, prior_exposure,
                prior_exported, opened)
        require(case_id in original_bindings, "retained seat is absent from the sealed preparation")
        verify_retained_original(evidence, row, original_bindings[case_id], original_date)
        retained[case_id] = row
        require(fixes(row) <= occupied_fixes, "retained fix keys missing from exposure lock")

    return retained, occupied, occupied_fixes, original_scope, len(original)


def verify_sampling(evidence, claim, seats, lock_at, domains):
    verify_revision(evidence, claim["sampling_revision"])
    ref = claim["sampling_lock"]
    prelock, opened, old = verify_opening(evidence, claim, ref, lock_at)
    require(prelock["domains"] == list(domains), "supplement changed the domain vocabulary")
    retained, occupied, occupied_fixes, original_scope, original_count = verify_retained(
        evidence, claim, prelock, opened, old, domains,
    )

    inventory = evidence.read(claim["source_inventory"])
    exported_at = timestamp(inventory["exported_at"])
    require(inventory["format"] == "cirrodata.prospective-source-inventory/v1"
            and inventory["sampling_lock"] == ref and inventory["query"] == QUERY
            and inventory["pagination_complete"] is True and opened <= exported_at <= lock_at,
            "supplement source inventory does not bind the approved opening")
    archives, histories, _ = verify_archived_responses(
        evidence, inventory, query=QUERY, start_date=START, end_date=END, opened_at=opened, exported_at=exported_at,
    )
    require([item["issue"] for item in inventory["items"]] == list(archives),
            "supplement inventory dropped, replaced or reordered archived issues")

    eligible = {domain: [] for domain in QUOTAS}
    source_fixes = set()
    counts, by_domain = Counter(), {domain: Counter() for domain in domains}
    for item in inventory["items"]:
        issue = item["issue"]
        domain = item.get("domain")
        stats = by_domain.get(domain, Counter())
        raw = archives[issue]
        require(timestamp(item["closed_at"]) == timestamp(raw["closed_at"])
                and item["labels"] == [label["name"] for label in raw["labels"]]
                and isinstance(item["basis"], str) and item["basis"].strip(), "supplement source or rationale drift")
        require(undisputed(item), "unresolved disagreement in supplement inventory")
        source = structural_source(raw, histories[issue])
        source_state, measurement = item["source_eligibility"], item["measurement_eligibility"]
        if source_state == "excluded":
            verify_exclusion(evidence, item, source, claim, exported_at, lock_at)
            counts["source_excluded"] += 1
            stats["source_excluded"] += 1
            continue
        item_fixes = fixes(item)
        require(source_state == "eligible" and domain in domains and not item_fixes & (occupied_fixes | source_fixes)
                and all(item[key] is False for key in ("previously_seen", "assisted", "duplicate_or_same_fix")),
                "supplement source has an unresolved exclusion or common fix")
        source_fixes.update(item_fixes)
        qualify(evidence, item, source, issue, occupied, exported_at, lock_at)
        qualification = evidence.read(item["qualification"])
        require(undisputed(qualification), "unresolved disagreement in source qualification")
        receipt = evidence.read(item["measurement_review"])
        require(undisputed(receipt), "unresolved disagreement in supplement measurement")
        require(receipt["batch_id"] == claim["batch_id"] and receipt["qualification"] == item["qualification"]
                and receipt["decision"] == measurement and receipt["independent"] is True
                and receipt["saw_predictions"] is False and receipt["disagreement_resolved"] is True
                and isinstance(receipt["reviewer"], str) and receipt["reviewer"].strip()
                and timestamp(qualification["reviewed_at"])
                <= timestamp(receipt["reviewed_at"]) <= lock_at,
                "supplement measurement judgment missing, disputed or bound to another source")
        if domain not in QUOTAS:
            require(measurement == "out_of_quota", "supplement may choose only LOAD and auth/transaction seats")
        elif measurement == "eligible":
            eligible[domain].append(item)
        else:
            require(measurement in ("missing_same_tree_test", "defensive_only", "insufficient"),
                    "invalid measurement determination")
        counts[measurement] += 1
        stats[measurement] += 1

    selected = {}
    for domain, quota in QUOTAS.items():
        items = sorted(eligible[domain], key=lambda row: (timestamp(row["closed_at"]), row["issue"]))
        require(len(items) >= quota, f"supplement quota not met: {domain}")
        for item in items[:quota]:
            case_id = item["case_id"]
            require(case_id not in retained and case_id not in selected, "duplicate retained or supplement case")
            selected[case_id] = item
    counts["eligible_not_selected"] = counts["eligible"] - len(selected)
    for domain, quota in QUOTAS.items():
        by_domain[domain]["eligible_not_selected"] = by_domain[domain]["eligible"] - quota
    all_rows = {**retained, **selected}
    require(seats.keys() == all_rows.keys(), "locked seats differ from signed nine and ordered supplement three")
    combined = Counter(seat["domain"] for seat in seats.values())
    require(combined == Counter(dict.fromkeys(domains, 2)), "supplement must lock two seats in each of six domains")
    locked_fixes = set()
    for case_id, row in all_rows.items():
        identity_match(seats[case_id], row)
        require(isinstance(row["problem_family"], str) and row["problem_family"].strip(), "missing problem family")
        require(not fixes(row) & locked_fixes, "duplicate common fix across locked seats")
        locked_fixes.update(fixes(row))
    return {
        "retained": retained, "selected": selected, "prelock": prelock, "original_confirmation_scope": original_scope,
        "strata": {
            "retained": {"archived": original_count, "locked_seats": 9,
                         "unretained_source": original_count - 9, "original_nominations": 12,
                         "original_unnominated": original_count - 12, "original_measurement_gaps": 3},
            "supplement": {"archived": len(archives), "locked_seats": 3, "eligibility_counts": dict(counts),
                           "domain_eligibility_counts": {domain: dict(stats) for domain, stats in by_domain.items()}},
        },
    }


def verify_label_seal(evidence, claim, claim_ref, seats, sampling, labels_ref, lock_at,
                      *, format_name="cirrodata.prospective-supplement-labels/v1"):
    """Validate the joint label/index seal before individual releases can count."""
    from evaluation.prospective_quality import (
        FrozenIndexes, approved_label, independent_review, tree_blobs, verify_label_duties,
    )

    labels = evidence.read(labels_ref)
    sealed = timestamp(labels["sealed_at"])
    require(labels["format"] == format_name
            and labels["batch"] == claim_ref and labels["arms"] == claim["arms"]
            and lock_at <= sealed and labels["labels"].keys() == seats.keys(), "joint labels missing or from another batch")
    confirmation = evidence.read(labels["retained_confirmation"])
    require(confirmation["batch"] == claim_ref and confirmation["arms"] == claim["arms"]
            and confirmation["protocol"] == claim["sampling_revision"]
            and confirmation["prior"] == sampling["prelock"]["prior"]
            and confirmation["retained"] == {cid: row["original_label"] for cid, row in sampling["retained"].items()}
            and confirmation["original_confirmation_scope"] == sampling["original_confirmation_scope"]
            and confirmation["verified_unchanged"] is True
            and lock_at <= independent_review(confirmation, role="retained sign-back") <= sealed,
            "retained nine lack an independent confirmation for this protocol, batch and arms")
    indexes = FrozenIndexes(evidence)
    for cid, binding in labels["labels"].items():
        seat = seats[cid]
        require(seat["applicability"] == "applicable" and seat["assistance"] == "autonomous"
                and seat["unresolved_disagreement"] is False, "nonautonomous or disputed seat in joint seal")
        indexes.verify(binding["indexes"], seat)
        tree = tree_blobs(evidence.read(binding["tree"], raw=True), seat["doris_tree"])
        label = evidence.read(binding["label"])
        require(label["batch"] == claim_ref and label["arms"] == claim["arms"]
                and lock_at <= approved_label(label, seat, tree, claim) <= sealed,
                "label is unsigned, outside joint seal, or bound to other arms or batch")
        if cid in sampling["retained"]:
            row = sampling["retained"][cid]
            original = row["original_label"]
            require(label["original_label"] == original, "original label reference changed")
            prior = evidence.read(original)
            verify_label_duties(prior, seat, tree, claim)
        else:
            receipt = evidence.read(sampling["selected"][cid]["measurement_review"])
            prior = evidence.read(receipt["preseat_label"])
            require(approved_label(prior, seat, tree, claim) <= lock_at, "measurement duties must precede seat lock")
        require(all(label[key] == prior[key] for key in LABEL_FIELDS),
                "signed label duties drifted from original admission binding")
    indexes.reverify()
    return labels, sealed


def summarize(rows, sampling):
    groups = {}
    for name, first in sampling["strata"].items():
        cases = [row for row in rows if row["stratum"] == name]
        domains = {}
        for domain in sorted({row["domain"] for row in cases}):
            selected = [row for row in cases if row["domain"] == domain]
            domain_scored = [row for row in selected if row.get("status") != "blocked"]
            domains[domain] = {
                "denominator": len(selected), "scored_pairs": len(domain_scored),
                "complete_hits": {arm: sum(row[arm]["complete_responsibility_hit"] for row in domain_scored)
                                  for arm in ARMS},
            }
        scored = [row for row in cases if row.get("status") != "blocked"]
        attempts = {}
        for arm in ARMS:
            states = [row.get("arm_states", {}).get(arm, {}) for row in cases if row.get("status") == "blocked"]
            observed = sum(state.get("cost_status") in ("measured", "unknown") and not
                           state.get("status") == "invalid_evidence" for state in states)
            unstarted = sum(state.get("cost_status") == "known_not_started" for state in states)
            attempts[arm] = {"denominator": len(cases), "recorded_first_attempts": len(scored) + observed,
                             "verified_not_started": unstarted, "unverified": len(states) - observed - unstarted}
        groups[name] = {**first, "pair_denominator": len(cases), "scored_pairs": len(scored), "attempts": attempts,
                        "blocked_pairs": len(cases) - len(scored), "domains": domains,
                        "complete_hits": {arm: sum(row[arm]["complete_responsibility_hit"] for row in scored)
                                          for arm in ARMS}}
    return groups
