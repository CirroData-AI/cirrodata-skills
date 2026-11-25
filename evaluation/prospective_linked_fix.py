"""Admission and sealed handoffs for the approved historical linked-fix cohort."""

from collections import Counter
from datetime import datetime, timezone

from cirrodata_skills.prospective_journal import ARMS, LIMITS, digest, is_hash, require, timestamp, wheel_payload_digest
from evaluation import linked_fix_source as source
from evaluation import prospective_supplement as retained_rules
from evaluation.prospective_source import qualify

REVISION_SHA = "00aacfcd196c697bb52fd918979943306888eab35e4095954f786479ac39c861"
REVIEW_SHA = "db75f6d5756570cf548763ac1d9ca50adc63820bc7e18d218aa8ecdc0497f4c8"
BATCH_ID = "main-batch-00aacfcd"
QUOTAS = retained_rules.QUOTAS
ORIGIN = {
    "commit": "4ee3cf0a66d9c3e130dba3b0d661f12b4a889e84", "tree": "0e67d04415242b860064117ffcaae24b61d5e0af",
    "wheel_sha256": "7b2e5d9a63b881a16c0c78184c5f35ed223adae736e9732047f49f22804f1bc5",
    "manifest_sha256": "ee389573611b6ab7c447fa341cf8d0d67fb48d66acbd845a746c37797a212765",
    "version": "0.18.0rc1",
}
HISTORY_SHA = {
    "previous_exposure": "a15dbfc939259c9f579e07cc1397129d3451c15419901f81e7a1cf4b48c194eb",
    "prior_window": "19508e8649d965582fef024055022327d863b2e4f6e35e35aad1330fdba4771e",
    "prior_decision": "0f53632cb05e202b954ceb439bbb94af687c9169aa1b368addd1c8d6e292242a",
    "prior_seen": "cfe9539b4d3f3b7d9727f87f9f5d8e72f10850160669c2360f6d344a508be1f0",
}
# Exact master repair OIDs already resolved in the prior batch's public evidence.
# A backport's explicit origin is joined to this identity even for a different issue.
PRIOR_MERGES = {61050: "d4cc96a5cf5be0f3a106fd1dc524e34243b58c8c",
                60854: "06bd06c9629eeb7f5471aabad9c813afc16c8a72",
                61788: "61ab06990ec08c99a6cc60af77858d8e892246d8"}
MEASUREMENT_EXCLUSIONS = {"missing_same_tree_test", "defensive_only", "insufficient", "assisted", "outside_domains"}
SOURCE_EXCLUSIONS = {"not_defect", "unsupported_affected_version", "original_direct_locator", "ambiguous_same_fix",
                     "prior_exposure", "unsupported_source_or_symptom"}


def verify_revision(evidence, ref):
    require(ref["sha256"] == REVISION_SHA, "unapproved linked-fix sampling revision")
    evidence.read(ref, raw=True)


def actor(record):
    reviewer = record["reviewer"]
    require(isinstance(reviewer, str) and reviewer.strip(), "missing independent actor identity")
    return reviewer.strip().casefold()


def review_time(record, earliest, latest):
    when = timestamp(record["reviewed_at"])
    require(record["independent"] is True and record["saw_predictions"] is False
            and earliest <= when <= latest, "independent review or timing missing")
    actor(record)
    return when


def approval(evidence, ref, claim, earliest, latest, *, purpose, fields):
    value = evidence.read(ref)
    when = timestamp(value["approved_at"])
    require(value["scope"] == claim["scope"] and value["batch_id"] == BATCH_ID
            and value["purpose"] == purpose and value["status"] == "approved"
            and value["release_owner"].casefold() == "jijiawei" and earliest <= when <= latest
            and all(value[key] == expected for key, expected in fields.items()), "separate bound owner approval required")
    return when


def verified_records(evidence, refs):
    require(isinstance(refs, list) and 0 < len(refs) <= 48, "missing independent evidence references")
    for ref in refs:
        evidence.read(ref, raw=True)


def exposure(evidence, claim, prelock, opened):
    refs = prelock["history"]
    for key, expected in HISTORY_SHA.items():
        if claim["scope"] == "prospective":
            require(refs[key]["sha256"] == expected, "frozen exposure history changed")
    previous = evidence.read(refs["previous_exposure"])
    supplement = evidence.read(refs["prior_window"])
    decision = evidence.read(refs["prior_decision"])
    old_ids = {row["number"] for row in previous["number_records"]}
    last_ids = {row["number"] for row in supplement["rows"]}
    require(len(old_ids) == len(previous["number_records"]) and len(last_ids) == len(supplement["rows"]),
            "duplicate historical issue number")
    if claim["scope"] == "prospective":
        require((len(old_ids), len(last_ids), len(old_ids & last_ids), len(old_ids | last_ids)) == (414, 143, 1, 556),
                "prior exposure union does not reconcile")
    seen = evidence.read(prelock["seen_lock"])
    ids = seen["issue_ids"]
    require(old_ids | last_ids <= set(seen["issue_ids"]) and timestamp(seen["locked_at"]) <= opened
            and set(previous["separate_known_pr_numbers"]) <= set(seen["pr_numbers"])
            and len(ids) == len(set(ids)) and all(type(i) is int and i > 0 for i in ids)
            and len(seen["pr_numbers"]) == len(set(seen["pr_numbers"]))
            and all(type(i) is int and i > 0 for i in seen["pr_numbers"]), "prelocked exposure drops issue or PR identities")
    verified_records(evidence, seen["originals"])
    if claim["scope"] == "prospective":
        prior_seen = evidence.read(refs["prior_seen"])
        require(set(prior_seen["issue_ids"]) <= set(ids), "prelocked exposure drops prior known issues")
        return {**seen, "fixes": sorted(exposed_fixes(seen, prior_seen, decision))}
    return {**seen, "fixes": sorted(exposed_fixes(seen))}


def fix_key(key):
    parts = key.removeprefix("apache/doris:").split(":", 1)
    if len(parts) == 2:
        kind, value = parts
        if kind in {"commit", "oid"} and is_hash(value.casefold(), 40):
            return "oid:" + value.casefold()
        if kind == "pr" and value.isascii() and value.isdecimal() and int(value) > 0:
            return "pr:" + str(int(value))
    require(not key.startswith(("apache/doris:", "pr:", "oid:", "commit:")),
            "malformed Apache Doris fix identity")
    return key


def exposed_fixes(seen, prior_seen=None, decision=None):
    keys = {fix_key(k) for k in retained_rules.fixes(seen)}
    if prior_seen is not None:
        keys.update(fix_key(k) for k in retained_rules.fixes(prior_seen))
        keys.update("pr:" + str(n) for n in prior_seen["separate_known_pr_numbers"])
        rows = decision["supplement_window"]["common_fix_exclusions"]
        known = {row["fix"] for row in rows.values()}
        require(known == PRIOR_MERGES.keys(), "prior common-fix decisions changed")
        keys.update("pr:" + str(n) for n in known)
        keys.update("oid:" + PRIOR_MERGES[n] for n in known)
    return keys


def opening(evidence, claim, lock_at, domains):
    from evaluation.prospective_readiness import identity, verify_ci

    verify_revision(evidence, claim["sampling_revision"])
    prelock_ref = claim["sampling_lock"]
    prelock = evidence.read(prelock_ref)
    opened = timestamp(prelock["locked_at"])
    real = claim["scope"] == "prospective"
    require(prelock["format"] == "cirrodata.linked-fix-prelock/v1" and prelock["scope"] == claim["scope"]
            and prelock["batch_id"] == claim["batch_id"] == BATCH_ID and prelock["protocol"] == claim["sampling_revision"]
            and prelock["arms"] == claim["arms"] and prelock["query_template"] == source.TEMPLATE
            and prelock["start"] == source.START and prelock["end"] == source.END
            and prelock["domains"] == list(domains) and prelock["quota"] == QUOTAS
            and prelock["pool_opened"] is False and prelock["seats_locked"] == prelock["arms_started"] == 0
            and timestamp(source.END + "T00:00:00Z") <= timestamp(prelock["prepared_at"]) <= opened <= lock_at
            and is_hash(prelock["master_oid"], 40), "approval, source window or exact product prelock drift")
    require(prelock["review"]["sha256"] == REVIEW_SHA, "linked-fix design review drift")
    evidence.read(prelock["review"], raw=True)
    for key in ("collector", "collector_algorithm"):
        evidence.read(prelock[key], raw=True)
    review = evidence.read(prelock["opening_review"])
    review_time(review, timestamp(prelock["prepared_at"]), opened)
    require(all(review[key] is True for key in ("pool_unopened", "exposure_verified", "collector_independent",
            "independent_candidate_review_passed", "historical_regressions_passed", "synthetic_verification_passed"))
            and review["arms"] == claim["arms"] and review["protocol"] == claim["sampling_revision"]
            and review["seen_lock"] == prelock["seen_lock"] and review["collector"] == prelock["collector"],
            "independent pre-open identity, history or readiness not confirmed")
    verified_records(evidence, review["originals"])
    if real:
        require(set(prelock["arm_manifests"]) == set(ARMS), "accurate arm manifests required")
        for name in ARMS:
            identity(evidence, {"identity": claim["arms"][name], "wheel": claim["arm_artifacts"][name],
                                "manifest": prelock["arm_manifests"][name]})
        verify_ci(evidence, evidence.read(review["candidate_ci"]), claim["arms"]["candidate"], claim["scope"])
    approval(evidence, prelock["opening_approval"], claim, timestamp(review["reviewed_at"]), opened,
             purpose="open_linked_fix_pool", fields={"protocol": claim["sampling_revision"], "arms": claim["arms"],
                 "master_oid": prelock["master_oid"], "seen_lock": prelock["seen_lock"]})
    seen = exposure(evidence, claim, prelock, opened)
    old = retained_rules.verify_retained_product(evidence, claim, prelock["prior"])
    origin = prelock["origin_4ee"]
    identity(evidence, origin, ORIGIN if real else None)
    payloads = [wheel_payload_digest(evidence.read(ref, raw=True))
                for ref in (old["wheel"], origin["wheel"], claim["arm_artifacts"]["candidate"])]
    require(len(set(payloads)) == 1, "old-nine retrieval/index payload differs across candidate chain")
    return prelock, opened, old, seen


def preseat_retention(evidence, claim, prelock, retained, earliest, latest):
    review = evidence.read(claim["retention_review"])
    review_time(review, earliest, latest)
    require(review["protocol"] == claim["sampling_revision"] and review["arms"] == claim["arms"]
            and review["prior"] == prelock["prior"] and review["saw_fix"] is False and review["verified_unchanged"] is True
            and review["original_labels"] == {cid: r["original_label"] for cid, r in retained.items()}
            and retained_rules.undisputed(review), "nine retained cases lack independent pre-lock applicability comparison")
    verified_records(evidence, review["evidence"])


def judgement(evidence, claim, row, pr, issue, witness, inventory_ref, exported, lock_at):
    rec = evidence.read(row["source_review"])
    when = review_time(rec, exported, lock_at)
    initial = witness["original"]
    require(rec["batch_id"] == BATCH_ID and rec["inventory"] == inventory_ref
            and rec["pr"] == pr and rec["issue"] == issue and rec["merge_oid"] == witness["merge_oid"]
            and rec["body_sha256"] == digest(initial["body"].encode())
            and rec["title_sha256"] == digest(initial["title"].encode())
            and read_basis(rec) == row["basis"], "source review drifted from official originals or recorded decision")
    verified_records(evidence, rec["evidence"])
    possible = rec["possible_domains"]
    require(isinstance(possible, list) and len(possible) == len(set(possible))
            and set(possible) <= QUOTAS.keys() and row["possible_domains"] == possible, "ambiguous target-domain projection")
    repair = retained_rules.fixes(rec)
    require(repair and row["fixes"] == rec["fixes"], "unbound or missing common-fix comparison")
    require(rec["decision"] == row["source_decision"]
            and rec["domain"] == row["domain"] and (rec["domain"] is None or rec["domain"] in possible)
            and rec["overlap_reviewed"] is True, "independent source/overlap classification differs")
    return rec, when, {fix_key(key) for key in repair}


def read_basis(row):
    value = row["basis"]
    require(isinstance(value, str) and value.strip(), "missing source disposition basis")
    return value


def lock_tree(evidence, rec, row, witness, merged):
    import re
    pre_fix = evidence.read(rec["commit_object"], raw=True)
    old = source.commit_object(pre_fix, row["doris_commit"])
    committer = re.findall(rb"(?m)^committer .+ ([0-9]+) [+-][0-9]{4}$", pre_fix.split(b"\n\n", 1)[0])
    require(len(committer) == 1 and datetime.fromtimestamp(int(committer[0]), timezone.utc) <= merged
            and row["doris_commit"] != witness["merge_oid"] and old["tree"] == row["doris_tree"],
            "defect witness does not bind an affected pre-fix commit/tree")
    require(rec["affected_version_confirmed"] is True and rec["tree_basis"] in ("first_parent", "affected_release")
            and (rec["tree_basis"] != "first_parent" or witness["parents"][:1] == [row["doris_commit"]]),
            "pre-fix parent or affected release was not proven")
    verified_records(evidence, rec["version_evidence"])


def measurement(evidence, claim, row, witness, source_review, source_at, exported, lock_at, merged):
    from evaluation.prospective_quality import approved_label, tree_blobs

    ref = row["measurement_review"]
    rec = evidence.read(ref)
    adjudicated = review_time(rec, source_at, lock_at)
    require(rec["source_review"] == row["source_review"] and rec["decision"] == row["measurement_decision"]
            and rec["domain"] == row["domain"] and rec["batch_id"] == BATCH_ID
            and rec["disagreement_resolved"] is True and retained_rules.undisputed(rec)
            and actor(rec) != actor(source_review), "measurement lacks independent resolved binding")
    verified_records(evidence, rec["evidence"])
    if rec["decision"] in MEASUREMENT_EXCLUSIONS:
        return False, {actor(rec)}
    require(rec["decision"] == "eligible" and rec["sensitive"] is False
            and source_review["real_defect"] is True and source_review["autonomous"] is True,
            "autonomous measurement requires an established nonsensitive defect")
    before = evidence.read(rec["blind_label"])
    blinded_at = review_time(before, exported, adjudicated)
    sanitizer = evidence.read(rec["sanitizer"])
    sanitized_at = review_time(sanitizer, exported, blinded_at)
    people = {actor(source_review), actor(before), actor(sanitizer), actor(rec)}
    require(len(people) == 4 and before["saw_fix"] is False and before["saw_source_review"] is False
            and before["saw_arm_identities"] is False and before["saw_rankings"] is False
            and before["original_sha256"] == source_review["body_sha256"]
            and sanitizer["saw_fix"] is False and sanitizer["saw_source_review"] is False
            and sanitizer["original_sha256"] == source_review["body_sha256"] and sanitizer["only_original"] is True
            and sanitizer["input"] == source_review["sanitized_input"]
            and sanitizer["query_sha256"] == source_review["sanitized_query_sha256"]
            and sanitized_at <= blinded_at <= adjudicated
            and rec["preseat_label"] == rec["blind_label"], "source, blind label, sanitizer or reconciliation leaked or drifted")
    verified_records(evidence, sanitizer["evidence"])
    lock_tree(evidence, source_review, row, witness, merged)
    blobs = tree_blobs(evidence.read(rec["tree"], raw=True), row["doris_tree"])
    require(approved_label(before, row, blobs, claim) == blinded_at, "blind same-tree label is not tied to this case")
    return True, people - {actor(source_review)}


class Families:
    def __init__(self):
        self.roots = {}

    def root(self, key):
        path = []
        while key in self.roots:
            path.append(key)
            key = self.roots[key]
        for seen in path:
            self.roots[seen] = key
        return key

    def join(self, key, values):
        for value in values:
            first, second = self.root(key), self.root(value)
            if first != second:
                self.roots[second] = first


def choose(evidence, claim, ledger, witnesses, seen, inventory_ref, exported, lock_at):
    require(len(ledger) == len(witnesses), "adjudication omitted timeline or PR rows")
    families = Families()
    exposed = {"pr:" + str(n) for n in seen["pr_numbers"]} | exposed_fixes(seen)
    occupied_issues = set(seen["issue_ids"])
    prepared = []
    for rank, (row, (merged, pr, issue, witness)) in enumerate(zip(ledger, witnesses), 1):
        require(row["rank"] == rank and row["pr"] == pr and row["issue"] == issue
                and timestamp(row["merged_at"]) == merged, "adjudication order differs from complete official pool")
        key = "pr:" + str(pr)
        if "merge_oid" in witness:
            families.join(key, {"oid:" + witness["merge_oid"]} |
                          {("oid:" if len(value) == 40 else "pr:") + value for value in witness["picks"]})
        if witness["mechanical"] is not None:
            require(row["source_decision"] == witness["mechanical"] and row["measurement_decision"] == "not_applicable"
                    and retained_rules.undisputed(row) and read_basis(row), "mechanical source exclusion drift")
            prepared.append((row, key, None, None, True, witness))
            continue
        families.join(key, {"issue:" + str(issue)})
        rec, when, repair = judgement(evidence, claim, row, pr, issue, witness, inventory_ref, exported, lock_at)
        families.join(key, repair)
        prepared.append((row, key, rec, when, False, witness))
    occupied_families = {families.root(k) for k in exposed | {"issue:" + str(n) for n in occupied_issues}}
    selected, taken, counts = {}, Counter(), Counter()
    source_people, blind_people = set(), set()
    for row, key, rec, when, mechanical, witness in prepared:
        if mechanical:
            counts[row["source_decision"]] += 1
            continue
        family = families.root(key)
        source_people.add(actor(rec))
        needs = {domain for domain in QUOTAS if taken[domain] < QUOTAS[domain]}
        if family in occupied_families or row["issue"] in occupied_issues:
            require(row["measurement_decision"] == "not_applicable", "same-fix or exposed row cannot enter measurement")
            counts["exposed_or_same_family"] += 1
            continue
        relevant = bool(needs & set(row["possible_domains"]))
        if not relevant and row["measurement_decision"] == "not_deep_checked":
            counts["not_deep_checked"] += 1
            continue
        require(retained_rules.undisputed(row) and retained_rules.undisputed(rec)
                and rec["disagreement_resolved"] is True, "earlier material source dispute could change seats")
        decision = row["source_decision"]
        if decision != "eligible":
            require(decision in SOURCE_EXCLUSIONS and row["measurement_decision"] == "not_applicable",
                    "source exclusion lacks a verifiable adjudication")
            counts[decision] += 1
            continue
        if row["domain"] not in needs and row["measurement_decision"] == "not_deep_checked":
            counts["not_deep_checked"] += 1
            continue
        require(row["domain"] is not None, "possible earlier seat has no resolved main domain")
        if row["measurement_decision"] == "eligible":
            qualify(evidence, {**row, "qualification": row["source_review"]}, witness["original"], row["issue"],
                    set(seen["issue_ids"]), exported, lock_at)
        valid, people = measurement(evidence, claim, row, witness, rec, when, exported, lock_at,
                                    timestamp(row["merged_at"]))
        blind_people.update(people)
        counts[row["measurement_decision"]] += 1
        if valid and row["domain"] in needs:
            require(row["case_id"] not in selected, "duplicated new case ID")
            selected[row["case_id"]] = row
            taken[row["domain"]] += 1
            occupied_issues.add(row["issue"])
            occupied_families.add(family)
    require(not source_people & blind_people, "a source-side actor also made a blind or sanitized input disposition")
    return selected, taken, counts


def verify_sampling(evidence, claim, seats, lock_at, domains, *, nomination_only=False):
    prelock, opened, old, seen = opening(evidence, claim, lock_at, domains)
    retained, _, _, original_scope, original_count = retained_rules.verify_retained(
        evidence, claim, prelock, opened, old, domains,
    )
    if not nomination_only:
        preseat_retention(evidence, claim, prelock, retained, opened, lock_at)
    ref = claim["source_inventory"]
    inventory = evidence.read(ref)
    exported = timestamp(inventory["exported_at"])
    require(inventory["format"] == "cirrodata.linked-fix-source/v1" and inventory["prelock"] == claim["sampling_lock"]
            and opened <= exported <= lock_at, "linked-fix census does not bind the pre-open lock")
    witnesses = source.verify_catalog(evidence, prelock, inventory, opened, exported)
    ledger = evidence.read(claim["source_adjudications"])
    require(ledger["inventory"] == ref and ledger["prelock"] == claim["sampling_lock"]
            and ledger["scope"] == claim["scope"] and exported <= timestamp(ledger["sealed_at"]) <= lock_at,
            "ordered adjudication is foreign or unsealed")
    selected, taken, counts = choose(evidence, claim, ledger["rows"], witnesses, seen, ref, exported,
                                      timestamp(ledger["sealed_at"]))
    complete = dict(taken) == QUOTAS
    unavailable_bodies = sorted({pr for _, pr, _, witness in witnesses if witness.get("body_history") == "unavailable"})
    if nomination_only:
        require(not seats, "source-only verification cannot lock any seat")
        return {"status": "nominated" if complete else "blocked", "counts": dict(counts),
                "quota": QUOTAS, "qualified": {domain: taken[domain] for domain in QUOTAS},
                "nominations": len(selected), "formal_seats": 0, "source_rows": len(witnesses),
                "unavailable_merge_body_history": unavailable_bodies,
                "nominated_cases": [{key: row[key] for key in ("case_id", "rank", "pr", "issue", "domain",
                                                              "doris_commit", "doris_tree")} for row in selected.values()]}
    require(complete, "linked-fix domain quota shortage")
    combined = {**retained, **selected}
    require(len(combined) == 12 and seats.keys() == combined.keys()
            and Counter(seat["domain"] for seat in seats.values()) == Counter(dict.fromkeys(domains, 2)),
            "locked seats differ from retained nine and globally ordered three")
    for cid, row in combined.items():
        retained_rules.identity_match(seats[cid], row)
    return {"retained": retained, "selected": selected, "prelock": prelock, "original_confirmation_scope": original_scope,
            "strata": {"retained": {"archived": original_count, "locked_seats": 9, "original_measurement_gaps": 3},
                        "supplement": {"archived": len(witnesses), "locked_seats": 3, "eligibility_counts": dict(counts),
                                       "unavailable_merge_body_history": unavailable_bodies}}}


def verify_label_seal(evidence, claim, claim_ref, seats, sampling, ref, lock_at):
    joint, sealed = retained_rules.verify_label_seal(evidence, claim, claim_ref, seats, sampling, ref, lock_at,
                                                    format_name="cirrodata.linked-fix-labels/v1")
    confirmation = evidence.read(joint["retained_confirmation"])
    require(joint["protocol"] == claim["sampling_revision"] and confirmation["human_signed"] is True
            and confirmation["signed_at"] == confirmation["reviewed_at"],
            "linked-fix protocol or exact retained-nine human sign-back missing")
    for cid, row in sampling["selected"].items():
        label = evidence.read(joint["labels"][cid]["label"])
        require(label["protocol"] == claim["sampling_revision"] and label["case_id"] == cid
                and label["preseat_label"] == evidence.read(row["measurement_review"])["blind_label"]
                and label["signed_at"] == label["reviewed_at"] and label["human_signed"] is True
                and retained_rules.undisputed(label), "one of three new cases lacks an exact independent human sign-back")
    return joint, sealed


def verify_run_gate(evidence, claim, claim_ref, label_ref, sealed, run_ref, seats, latest):
    from evaluation.linked_fix_isolation import verify_isolation

    run = evidence.read(run_ref)
    approved = approval(evidence, run["approval"], claim, sealed, latest, purpose="release_linked_fix_first_attempts",
                        fields={"protocol": claim["sampling_revision"], "batch": claim_ref, "labels": label_ref,
                                "arms": claim["arms"], "same_budget": LIMITS,
                                "isolation": run["isolation"], "mounts": run["mounts"]})
    require(run["format"] == "cirrodata.linked-fix-run-gate/v1" and set(run["mounts"]) == set(seats)
            and timestamp(evidence.read(claim["sampling_lock"])["prepared_at"])
            <= verify_isolation(evidence, run["isolation"], claim, claim_ref, approved) <= approved,
            "run gate lacks complete independently tested isolation")
    all_contexts, all_outputs = set(), set()
    for cid, refs in run["mounts"].items():
        require(set(refs) == set(ARMS), "both arms need separate permission handoffs")
        for arm, mount_ref in refs.items():
            mount = evidence.read(mount_ref)
            require(mount["case_id"] == cid and mount["arm"] == arm and mount["batch"] == claim_ref
                    and mount["product"] == claim["arms"][arm] and mount["commit"] == seats[cid]["doris_commit"]
                    and mount["tree"] == seats[cid]["doris_tree"] and mount["input_sha256"] == seats[cid]["input_sha256"]
                    and mount["index_sha256"] == seats[cid]["index_sha256"]
                    and mount["snapshot_verified"] is True and mount["readonly_inputs"] is True
                    and mount["separate_permissions"] is True and mount["persistent_evidence"] is True,
                    "private per-arm mount handoff differs from the exact locked contract")
            require(mount["context_id"] and mount["context_id"] not in all_contexts
                    and mount["output_identity"] and mount["output_identity"] not in all_outputs,
                    "arms reused a context or write destination")
            all_contexts.add(mount["context_id"])
            all_outputs.add(mount["output_identity"])
    return approved
