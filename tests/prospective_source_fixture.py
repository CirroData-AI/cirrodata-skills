"""Build harmless archived GitHub responses with the revised input shape."""
import base64
import gzip
from pathlib import Path

from cirrodata_skills.prospective_journal import PROTOCOL_SHA, digest, json_bytes
from evaluation.prospective_source import ARCHIVE_QUERY, HEADINGS, LABELS, REVISION_SHA

CLOSE = "2026-06-30T12:00:00Z"
CREATED = "2026-05-30T12:00:00Z"
RENAME = "2026-07-01T12:00:00Z"
FORM = "\n".join(
    ("### Version", "0.0.1", "### What's Wrong?", "Sample counter returns two", "### What You Expected?", "One")
)


def revised_archives(evidence, save, official, sampling, inventory, stamp, *, fault=None, directory="revised", query=ARCHIVE_QUERY,
                     start_date="2026-05-26T00:00:00Z", end_date="2026-08-24T00:00:00Z",
                     close=CLOSE, created=CREATED, rename=RENAME):
    def ref(name, data):
        return save(evidence, directory + "/" + name, data)

    approved = Path(__file__).resolve().parents[1] / "evaluation/protocols/doris-source-qualification-8453b9f1.md"
    revision = ref("approved.md", approved.read_bytes())
    assert revision["sha256"] == REVISION_SHA
    form = {"title": "[Bug] ", "body": [{"type": "textarea", "attributes": {"label": heading},
                                         "validations": {"required": True}} for heading in HEADINGS]}
    original = {
        "original_rules": ref("original-rules.json", {"approved_revision_sha256": REVISION_SHA,
            "protocol_sha256": PROTOCOL_SHA, "query": query, "bug_labels_any": LABELS,
            "window_utc": {"start_inclusive": start_date, "end_exclusive": end_date}, "domains": sampling["domains"],
            "quota": {"per_domain": 2, "domains": 6, "total": 12}}),
        "form": ref("form.json", {"encoding": "base64", "content": base64.b64encode(json_bytes(form)).decode()}),
        "seen": ref("seen.json", {"recorded_utc": stamp(-20), "issue_numbers": [999]}),
        "exclusions": ref("exclusions.json", {"previous_source_issue_numbers": [], "historical_reference_issue_numbers": []}),
    }
    filenames = {"original_rules": "sampling-rules.json", "form": "bug-form.github.json",
                 "seen": "seen.json", "exclusions": "exclusions.json"}
    original["original_lock"] = ref("original-lock.json", {"kind": "sampling_rules_locked", "locked_at_utc": stamp(-10),
        "real_cases_selected": 0, "real_runs_started": 0,
        "bindings": {"prelock/approved-revision.md": REVISION_SHA,
                     **{"prelock/" + filenames[k]: v["sha256"] for k, v in original.items()}}})
    sampling.pop("bug_label")
    sampling.update(query=query, closed_from=start_date, closed_until=end_date, locked_at=stamp(-10),
                    revised_public_source=original)
    rest, histories = [], {}
    for row in official:
        number = row["issue"]
        row.update(closed_at=close, labels=["BuG/AsAn"] if number % 2 else [])
        if fault == "shortfall" and number == 12:
            row.update(decision="excluded", basis="synthetic exclusion")
        title = ("Defect report without a prefix" if number % 2 else "[Bug] Counter defect")
        body = FORM if number % 2 == 0 else "Observed on 0.0.1. Sample counter returns two instead of one."
        if row.get("synthetic_no_route"):
            title, body, row["labels"] = "Synthetic documentation question", "Where can I find the counter manual?", []
        renamed_title, original_title = title, title
        if number == 2:
            renamed_title = "[Bug] Later title"
        if fault == "locator" and number == 2:
            body += "\nRoot cause is in Counter.java."
        if fault == "rewritten_title" and number == 2:
            original_title = "Later unsupported initial title"
        raw_labels = [{"name": label} for label in row["labels"]]
        if fault == "fictional_label" and number == 2:
            row["labels"] = ["kind/fix"]
        url = f"https://github.com/apache/doris/issues/{number}"
        rest.append({"number": number, "created_at": created, "closed_at": close, "state": "closed",
                     "url": f"https://api.github.com/repos/apache/doris/issues/{number}", "html_url": url,
                     "title": renamed_title, "labels": raw_labels})
        renames = [] if number != 2 else [{"createdAt": rename, "previousTitle": original_title, "currentTitle": renamed_title}]
        paginated = lambda nodes: {"totalCount": len(nodes), "pageInfo": {"hasNextPage": False}, "nodes": nodes}
        edits = [] if fault != "missing_initial" or number != 2 else [
            {"editedAt": rename, "deletedAt": None, "diff": body}]
        histories[f"i{number}"] = {"number": number, "url": url, "title": renamed_title, "body": body,
            "createdAt": created, "closedAt": close, "timelineItems": paginated(renames), "userContentEdits": paginated(edits),
            "includesCreatedEdit": False, "lastEditedAt": rename if edits else None}
        raw = evidence.reference(evidence.root / row["case_id"] / "input.original")
        row["qualification"] = ref(f"qualified-{number}.json", {"issue": number, "route": "label" if number % 2 else "form",
            "initial_title_sha256": digest(title.encode()), "initial_body_sha256": digest(body.encode()),
            "reviewed_at": stamp(.5), "independent": True, "reviewer": "fixture-reviewer", "saw_predictions": False,
            "real_defect": True, "direct_locator": False, "support_or_enhancement": False, "decisions_resolved": True,
            "version_excerpt": "0.0.1", "symptom_excerpt": "Sample counter returns two",
            "sanitized_input": raw, "sanitized_query_sha256": digest(row["query"].encode()), "doris_commit": row["doris_commit"], "doris_tree": row["doris_tree"],
            "domain": row["domain"], "case_id": row["case_id"]})

    def response(name, raw, **receipt):
        payload = json_bytes(raw)
        record = ref(name + ".json.gz", gzip.compress(payload, mtime=0))
        if fault == "hash_drift" and name == "search":
            record = dict(record, sha256="0" * 64)
        return {"raw": record, "receipt": ref(name + ".receipt.json", dict(receipt, raw=name + ".json.gz",
                sha256=digest(payload), exit_code=0))}

    nums = [row["issue"] for row in official]
    pages = [response("search", {"total_count": len(rest), "items": rest, "incomplete_results": False},
                      start=stamp(-9), end=stamp(-8), query=query, page=1,
                      params=[f"q={query}", "sort=updated", "order=asc", "per_page=100", "page=1"],
                      incomplete_results=False, total_count=len(rest), item_count=len(rest))]
    aliases = " ".join(f"i{n}: issue(number: {n}) {{ title }}" for n in nums)
    timelines = [response("creation", {"data": {"repository": histories}}, start=stamp(-7), end=stamp(-6),
                          endpoint="POST /graphql", numbers=nums,
                          query='query { repository(owner: "apache", name: "doris") {' + aliases + '} }')]
    inventory.update(query=query, pages=pages, creation_history=timelines)
    return revision
