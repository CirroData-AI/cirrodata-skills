"""Verify the approved Doris source qualification against frozen upstream archives."""
from __future__ import annotations

import base64
import gzip
from io import BytesIO
import re

import yaml

from cirrodata_skills.repair_cycle_bootstrap import sha256_object
from cirrodata_skills.prospective_journal import (
    PROTOCOL_SHA, digest, read_json, require, timestamp,
)

REVISION_SHA = "8453b9f1daff8714c10dbe2f2fbea2449291ad77af946cd2ced4851ac771f5dc"
ORIGINAL_LOCK_SHA = "b2729fbd589bcef2a48ee5a6a4f6636b02e545a6760c471bf318a5f00d6d3435"
ARCHIVE_CONTENT_SHA = "e62e77358f817a2a4577689ec9e902c05117d2df49aad7fb00c2666bfd89a1bd"
ARCHIVE_QUERY = "repo:apache/doris is:issue is:closed closed:2026-05-26..2026-08-23"
LABELS = ("kind/bug", "kind/fix", "bug/asan", "bug/editlog", "bug/sqlsmith")
HEADINGS = ("Version", "What's Wrong?", "What You Expected?")
EMPTY = {"", "_no response_", "n/a", "none", "na", "null", "no response"}
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LOCATOR = re.compile(
    r"(?im)^.*\b(?:root cause|culprit|bug (?:is|lies)|fix (?:is|in))\b[^\n]{0,180}"
    r"(?:[\w./-]+\.(?:cpp|hpp|java|cc|h|groovy)\b|[\w]+(?:::|#)[\w]+)"
)
MAX_RESPONSE = 16 * 1024 * 1024


def verify_revision(evidence, binding):
    require(binding["sha256"] == REVISION_SHA, "unapproved source qualification revision")
    evidence.read(binding, raw=True)


def archive_policy(evidence, rules, revision, scope):
    verify_revision(evidence, revision)
    refs = rules["revised_public_source"]
    require(set(refs) == {"original_lock", "original_rules", "form", "seen", "exclusions"},
            "incomplete approved sampling anchors")
    if scope == "prospective":
        require(refs["original_lock"]["sha256"] == ORIGINAL_LOCK_SHA,
                "original source opening is not bound to the approved prelock")
    lock = evidence.read(refs["original_lock"])
    require(lock["kind"] == "sampling_rules_locked" and lock["real_cases_selected"] == 0
            and lock["real_runs_started"] == 0 and lock["bindings"]["prelock/approved-revision.md"] == REVISION_SHA,
            "original prelock did not precede sampling")
    for name, original in (("original_rules", "sampling-rules.json"), ("form", "bug-form.github.json"),
                           ("seen", "seen.json"), ("exclusions", "exclusions.json")):
        require(refs[name]["sha256"] == lock["bindings"]["prelock/" + original],
                f"original prelock binding drift: {original}")
    frozen_rules = evidence.read(refs["original_rules"])
    require(frozen_rules["approved_revision_sha256"] == REVISION_SHA
            and frozen_rules["protocol_sha256"] == PROTOCOL_SHA
            and frozen_rules["query"] == rules["query"] == ARCHIVE_QUERY
            and tuple(frozen_rules["bug_labels_any"]) == LABELS
            and timestamp(frozen_rules["window_utc"]["start_inclusive"]) == timestamp(rules["closed_from"])
            and timestamp(frozen_rules["window_utc"]["end_exclusive"]) == timestamp(rules["closed_until"])
            and frozen_rules["quota"] == {"per_domain": 2, "domains": 6, "total": 12}
            and set(frozen_rules["domains"]) == set(rules["domains"]), "approved source rules drift")
    form = evidence.read(refs["form"])
    require(form["encoding"] == "base64", "missing original GitHub form")
    try:
        template = yaml.safe_load(base64.b64decode("".join(form["content"].split()), validate=True))
    except yaml.YAMLError as exc:
        raise ValueError("invalid archived GitHub form") from exc
    required = [item["attributes"]["label"] for item in template["body"]
                if item["type"] == "textarea" and item.get("validations", {}).get("required") is True]
    require(template["title"] == "[Bug] " and required == list(HEADINGS), "approved form structure drift")
    seen = evidence.read(refs["seen"])
    excluded = evidence.read(refs["exclusions"])
    opened_at = timestamp(lock["locked_at_utc"])
    require(timestamp(seen["recorded_utc"]) <= opened_at <= timestamp(rules["locked_at"]),
            "exposure/prelock timing drift")
    prior = set(seen["issue_numbers"]) | set(excluded["previous_source_issue_numbers"])
    prior.update(excluded["historical_reference_issue_numbers"])
    return opened_at, prior


def raw_response(evidence, entry):
    receipt = evidence.read(entry["receipt"])
    require(receipt["exit_code"] == 0 and not receipt.get("error"), "archive request failed")
    compressed = evidence.read(entry["raw"], raw=True)
    try:
        with gzip.GzipFile(fileobj=BytesIO(compressed)) as stream:
            raw = stream.read(MAX_RESPONSE + 1)
    except EOFError as exc:
        raise ValueError("truncated original response") from exc
    require(len(raw) <= MAX_RESPONSE and digest(raw) == receipt["sha256"], "raw response digest or size mismatch")
    require(entry["raw"]["path"].rsplit("/", 1)[-1] == receipt["raw"], "receipt names another raw response")
    return receipt, read_json(raw)


def fetch_archived_sources(evidence, rules, revision, scope, inventory, lock_at):
    """Check every upstream result without consulting retrieval reports or allocating seats."""
    opened_at, prior = archive_policy(evidence, rules, revision, scope)
    rows, histories, content_sha = verify_archived_responses(
        evidence, inventory, query=ARCHIVE_QUERY, start_date=rules["closed_from"],
        end_date=rules["closed_until"], opened_at=opened_at, exported_at=lock_at,
    )
    if scope == "prospective":
        require(content_sha == ARCHIVE_CONTENT_SHA, "raw REST or GraphQL payloads differ from the frozen cohort archives")
    return rows, histories, prior


def verify_archived_responses(evidence, inventory, *, query, start_date, end_date, opened_at, exported_at):
    rows = {}
    total = None
    page_hashes, history_hashes = [], []
    end = opened_at
    require(0 < len(inventory["pages"]) <= 10 and 0 < len(inventory["creation_history"]) <= 1000,
            "missing or oversized REST pages or creation history")
    for page, entry in enumerate(inventory["pages"], 1):
        receipt, payload = raw_response(evidence, entry)
        start, stop = timestamp(receipt["start"]), timestamp(receipt["end"])
        params = [f"q={query}", "sort=updated", "order=asc", "per_page=100", f"page={page}"]
        require(end <= start <= stop <= exported_at and receipt["query"] == query
                and receipt["page"] == page and receipt["params"] == params
                and receipt["incomplete_results"] is False and payload["incomplete_results"] is False,
                "REST pagination request, sequence or completeness differs")
        end = stop
        page_hashes.append(receipt["sha256"])
        count = payload["total_count"]
        require(type(count) is int and 0 <= count < 1000 and count == receipt["total_count"]
                and total in (None, count), "REST total changed or reached GitHub's search cap")
        total = count
        require(len(payload["items"]) == receipt["item_count"] ==
                min(100, max(0, count - 100 * (page - 1))) and (page == 1 or count > 100 * (page - 1)),
                "REST response page length differs")
        for item in payload["items"]:
            number = item["number"]
            require(type(number) is int and number > 0 and number not in rows and "pull_request" not in item
                    and item["state"] == "closed" and item["url"] == f"https://api.github.com/repos/apache/doris/issues/{number}"
                    and item["html_url"] == f"https://github.com/apache/doris/issues/{number}"
                    and timestamp(start_date) <= timestamp(item["closed_at"]) < timestamp(end_date),
                    "foreign, duplicate or out-of-window raw issue")
            rows[number] = item
    require(total == len(rows) == inventory["reported_total"], "incomplete reconciliation of raw REST pages")
    histories = {}
    for entry in inventory["creation_history"]:
        receipt, payload = raw_response(evidence, entry)
        require(end <= timestamp(receipt["start"]) <= timestamp(receipt["end"]) <= exported_at
                and receipt["endpoint"] == "POST /graphql" and not payload.get("errors"), "invalid history transaction")
        history_hashes.append(receipt["sha256"])
        numbers = receipt["numbers"]
        require(0 < len(numbers) <= 100 and len(set(numbers)) == len(numbers)
                and set(re.findall(r"\bi(\d+):\s*issue\(number:\s*\1\)", receipt["query"])) == {str(n) for n in numbers}
                and 'repository(owner: "apache", name: "doris")' in receipt["query"],
                "history query does not identify the archived issues")
        records = payload["data"]["repository"]
        require(set(records) == {f"i{n}" for n in numbers}, "history response missing or adds issues")
        for number in numbers:
            item = records[f"i{number}"]
            require(number in rows and number not in histories and item["number"] == number
                    and item["url"] == rows[number]["html_url"]
                    and timestamp(item["createdAt"]) == timestamp(rows[number]["created_at"])
                    and timestamp(item["closedAt"]) == timestamp(rows[number]["closed_at"]),
                    "creation history does not bind the original REST row")
            histories[number] = item
    require(set(histories) == set(rows), "creation history not reconciled for every raw issue")
    return rows, histories, sha256_object([page_hashes, sorted(history_hashes)])


def history_nodes(connection):
    nodes = connection["nodes"]
    require(connection["pageInfo"]["hasNextPage"] is False and connection["totalCount"] == len(nodes),
            "incomplete issue history")
    return nodes


def normalized_body(text):
    return (text or "").replace("\r\n", "\n")


def at_creation(issue):
    created = timestamp(issue["createdAt"])
    title = issue["title"]
    renames = history_nodes(issue["timelineItems"])
    times = [timestamp(node["createdAt"]) for node in renames]
    require(times == sorted(times) and all(time >= created for time in times), "invalid rename timestamp")
    for rename in reversed(renames):
        require(rename["currentTitle"] == title and isinstance(rename["previousTitle"], str),
                "invalid title history chain")
        title = rename["previousTitle"]
    edits = sorted(history_nodes(issue["userContentEdits"]), key=lambda edit: timestamp(edit["editedAt"]))
    body = normalized_body(issue["body"])
    if not edits:
        require(issue["includesCreatedEdit"] is False and not issue["lastEditedAt"], "creation body unavailable")
        return title, body
    first, last = edits[0], edits[-1]
    require(issue["includesCreatedEdit"] is True and timestamp(first["editedAt"]) == created
            and not first["deletedAt"] and isinstance(first["diff"], str), "creation edit text unavailable")
    require(timestamp(last["editedAt"]) == timestamp(issue["lastEditedAt"])
            and not last["deletedAt"] and isinstance(last["diff"], str)
            and normalized_body(last["diff"]) == body, "latest edit does not validate as a full snapshot")
    return title, normalized_body(first["diff"])


def sections(body):
    result = {}
    current = None
    fence = ""
    for line in body.splitlines():
        marker = FENCE.match(line)
        if marker:
            chars, suffix = marker.groups()
            if not fence:
                fence = chars
            elif chars[0] == fence[0] and len(chars) >= len(fence) and not suffix.strip():
                fence = ""
        heading = HEADING.fullmatch(line) if not fence and not marker else None
        if heading:
            current = heading[1].strip()
            result.setdefault(current, [])
        elif current is not None:
            result[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in result.items()}


def structural_source(rest, history):
    labels = [item["name"] for item in rest["labels"]]
    try:
        title, body = at_creation(history)
    except (TypeError, ValueError, KeyError, AttributeError) as exc:
        return {"labels": labels, "route": None, "reason": str(exc)}
    fields = sections(body)
    matched = set(LABELS) & {label.casefold() for label in labels}
    form = title.startswith("[Bug]") and all(heading in fields for heading in HEADINGS) and all(
        fields[heading].casefold() not in EMPTY for heading in HEADINGS[:2])
    route = "label" if matched else "form" if form else None
    return {"labels": labels, "route": route, "title": title, "body": body, "sections": fields,
            "direct_locator": bool(LOCATOR.search(title + "\n" + body))}


def qualify(evidence, row, source, issue, occupied, checked_at, locked_at):
    require(source["route"] is not None and source["body"].strip() and source["title"].strip(),
            "eligible row lacks approved label/form or recoverable initial report")
    require(issue not in occupied and source["direct_locator"] is False, "prior exposure or direct locator in initial report")
    review = evidence.read(row["qualification"])
    require(review["issue"] == issue and review["route"] == source["route"]
            and review["initial_title_sha256"] == digest(source["title"].encode())
            and review["initial_body_sha256"] == digest(source["body"].encode()), "qualification initial text drift")
    require(checked_at <= timestamp(review["reviewed_at"]) <= locked_at and review["independent"] is True
            and isinstance(review["reviewer"], str) and review["reviewer"].strip() and review["saw_predictions"] is False
            and review["real_defect"] is True and review["direct_locator"] is False
            and review["support_or_enhancement"] is False and review["decisions_resolved"] is True,
            "independent pre-seat defect and exposure adjudication required")
    content = source["sections"] if source["route"] == "form" else {key: source["body"] for key in HEADINGS[:2]}
    for name, heading in (("version_excerpt", "Version"), ("symptom_excerpt", "What's Wrong?")):
        excerpt = review[name]
        require(isinstance(excerpt, str) and excerpt.strip().casefold() not in EMPTY and excerpt in content[heading],
                "affected version or defect excerpt is not in initial text")
    ref = review["sanitized_input"]
    raw = evidence.read(ref, raw=True)
    require(raw.strip() and ref["sha256"] == row["input_sha256"]
            and review["sanitized_query_sha256"] == digest(row["query"].encode())
            and not LOCATOR.search(row["query"] + "\n" + raw.decode())
            and review["doris_commit"] == row["doris_commit"] and review["doris_tree"] == row["doris_tree"]
            and review["domain"] == row["domain"] and review["case_id"] == row["case_id"],
            "qualification lost exact frozen tree or sanitized input binding")


def verify_revised_sources(evidence, rules, claim, inventory, lock_at):
    archives, histories, prior = fetch_archived_sources(evidence, rules, claim["sampling_revision"],
                                                        claim["scope"], inventory, timestamp(inventory["exported_at"]))
    require([item["issue"] for item in inventory["items"]] == list(archives),
            "source inventory discarded, reordered or substituted a raw issue")
    for item in inventory["items"]:
        number = item["issue"]
        rest = archives[number]
        require(timestamp(item["closed_at"]) == timestamp(rest["closed_at"])
                and item["labels"] == [label["name"] for label in rest["labels"]],
                "inventory changed a raw close time or original GitHub label")
        if item["decision"] == "eligible":
            qualify(evidence, item, structural_source(rest, histories[number]), number, prior,
                    timestamp(inventory["exported_at"]), lock_at)
