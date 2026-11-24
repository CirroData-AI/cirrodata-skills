"""Offline verification of the official PR census and merge-time issue relationships."""

from base64 import b64decode
from datetime import date, timedelta
from hashlib import sha1
import re

from cirrodata_skills.prospective_journal import is_hash, read_json, require, timestamp
from evaluation.prospective_source import structural_source

START, END = "2025-11-25", "2026-02-25"
REPO = "apache/doris"
API = "https://api.github.com/repos/" + REPO
GITHUB = "https://github.com/" + REPO
TEMPLATE = f"repo:{REPO} is:pr is:merged merged:{{start}}..{{last}}"
CLOSERS = r"(?:clos(?:e[sd]?|ing)|fix(?:e[sd]|ing)?|resolv(?:e[sd]?|ing))"
ISSUE = r"(?:#([1-9]\d*)|apache/doris#([1-9]\d*)|https://github\.com/apache/doris/issues/([1-9]\d*))"
CLOSE = re.compile(r"\b" + CLOSERS + r"\s*:?\s+" + ISSUE + r"(?=$|[\s,.;:)])", re.I)
MORE = re.compile(r"\s*(?:,\s*(?:and\s+)?|\band\s+)" + ISSUE + r"(?=$|[\s,.;:)])", re.I)
PICK = re.compile(r"\b(?:cherry[- ]pick(?:ed)?|backport(?:ed)?)\s+(?:from\s+)?(?:commit\s+)?(?:apache/doris)?"
                  r"(?:(?:#|https://github\.com/apache/doris/pull/)([1-9]\d*)|([0-9a-f]{40}))\b", re.I)
NEXT = re.compile(r'<[^>]*[?&]page=(\d+)[^>]*>;\s*rel="next"')


def oid(raw):
    return sha1(f"commit {len(raw)}\0".encode() + raw).hexdigest()


def commit_object(raw, expected):
    require(is_hash(expected, 40) and oid(raw) == expected, "Git commit object does not match advertised OID")
    headers, body = raw.split(b"\n\n", 1)
    lines = headers.decode().splitlines()
    trees = [line[5:] for line in lines if line.startswith("tree ")]
    parents = [line[7:] for line in lines if line.startswith("parent ")]
    require(len(trees) == 1 and all(is_hash(value, 40) for value in trees + parents), "invalid Git commit headers")
    return {"tree": trees[0], "parents": parents, "message": body.decode(errors="strict")}


def raw_exchange(evidence, exchanges, operation, params, after, before):
    """Require all recorded retries to bind the same request; only the final one is successful."""
    require(isinstance(exchanges, list) and 0 < len(exchanges) <= 20, "missing official request or excess retries")
    for i, ref in enumerate(exchanges):
        receipt = evidence.read(ref)
        start, stop = map(timestamp, (receipt["started_at"], receipt["finished_at"]))
        require(receipt["operation"] == operation and receipt["params"] == params
                and after <= start <= stop <= before, "official request or capture timeline differs")
        raw = evidence.read(receipt["response"], raw=True)
        if "stderr" in receipt:
            evidence.read(receipt["stderr"], raw=True)
        last = i == len(exchanges) - 1
        succeeded = receipt["exit_status"] == 0 and receipt["http_status"] == 200
        if succeeded:
            try:
                payload = read_json(raw)
            except ValueError:
                succeeded = False
            else:
                succeeded = not isinstance(payload, dict) or not payload.get("errors")
        require(bool(succeeded) == last, "official request failed or succeeded before its final retry")
        after = stop
    return payload, receipt, after


def query(start, end):
    return TEMPLATE.format(start=start, last=end - timedelta(days=1))


def census_segment(evidence, node, start, end, opened, done):
    require(node["start"] == start.isoformat() and node["end"] == end.isoformat(), "shard dates differ")
    pages = node["pages"]
    require(0 < len(pages) <= 10, "search pages missing or above GitHub cap")
    rows, total = {}, None
    for page, attempts in enumerate(pages, 1):
        params = {"q": query(start, end), "sort": "updated", "order": "asc", "per_page": 100, "page": page}
        raw, _, opened = raw_exchange(evidence, attempts, "GET /search/issues", params, opened, done)
        count, incomplete = raw["total_count"], raw["incomplete_results"]
        require(type(count) is int and count >= 0 and type(incomplete) is bool and total in (None, count),
                "search count drift or invalid response")
        total = count
        if total >= 1000 or incomplete:
            require(page == len(pages) == 1 and (end - start).days > 1 and len(node["children"]) == 2,
                    "capped/incomplete single day or invalid shard split")
            mid = start + timedelta(days=(end - start).days // 2)
            first, _, opened = census_segment(evidence, node["children"][0], start, mid, opened, done)
            second, _, opened = census_segment(evidence, node["children"][1], mid, end, opened, done)
            require(not first.keys() & second.keys(), "PR ID repeats across date shards")
            out = {**first, **second}
            require(incomplete or len(out) == total, "complete parent total disagrees with leaves")
            return out, total, opened
        require(not node.get("children") and len(pages) == max(1, (total + 99) // 100)
                and len(raw["items"]) == min(100, max(0, total - 100 * (page - 1))), "search missing pages or items")
        for item in raw["items"]:
            number, database_id = item["number"], item["id"]
            require(type(number) is int and number > 0 and number not in rows and type(database_id) is int
                    and database_id > 0 and item["state"] == "closed"
                    and item["url"] == f"{API}/issues/{number}"
                    and item["pull_request"]["url"] == f"{API}/pulls/{number}", "foreign or duplicate search PR")
            rows[number] = (database_id, start, end, item["pull_request"].get("merged_at"))
    require(len(rows) == total, "census and totals disagree")
    return rows, total, opened


def census_pass(evidence, capture, opened, done):
    rows, _, _ = census_segment(evidence, capture["search"], date.fromisoformat(START), date.fromisoformat(END), opened, done)
    require(set(capture["details"]) == {str(n) for n in rows}, "official PR detail set omits or adds hits")
    results = {}
    identities = set()
    for number, (database_id, start, end, search_time) in rows.items():
        raw, _, _ = raw_exchange(evidence, capture["details"][str(number)], f"GET /pulls/{number}", {}, opened, done)
        pull_id = raw["id"]
        require(raw["number"] == number and type(pull_id) is int and pull_id > 0 and pull_id not in identities
                and raw["url"] == f"{API}/pulls/{number}" and raw["merged"] is True
                and is_hash(raw["merge_commit_sha"], 40), "official PR identity, merge OID or state differs")
        identities.add(pull_id)
        created, merged = timestamp(raw["created_at"]), timestamp(raw["merged_at"])
        require(created <= merged and (search_time is None or timestamp(search_time) == merged),
                "official merge time differs from search")
        if date.fromisoformat(START) <= merged.date() < date.fromisoformat(END):
            require(start <= merged.date() < end, "authoritative merge time is in another shard")
        results[number] = ((database_id, pull_id), created, merged, raw["merge_commit_sha"])
    return results


def commit_shards(evidence, shards):
    require(isinstance(shards, list) and 0 < len(shards) <= 500, "missing or oversized commit-object archive")
    seen = set()
    for ref in shards:
        for row in evidence.read(ref):
            value = row["oid"]
            require(value not in seen and len(seen) < 250000, "duplicate or excessive Git object history")
            seen.add(value)
            yield value, commit_object(b64decode(row["base64"], validate=True), value)


def mainline(evidence, prelock, inventory, records, opened):
    ref, _, _ = raw_exchange(evidence, prelock["master_ref"], "GET /git/ref/heads/master", {},
                             timestamp(prelock["prepared_at"]), opened)
    require(ref["ref"] == "refs/heads/master" and ref["object"]["type"] == "commit"
            and ref["object"]["sha"] == prelock["master_oid"], "official master ref does not bind the prelock")
    wanted = {row[3] for row in records.values()}
    remaining, on_chain = prelock["master_oid"], {}
    require(is_hash(remaining, 40), "missing prelocked master OID")
    for value, record in commit_shards(evidence, inventory["first_parent"]):
        require(value == remaining, "first-parent chain broken or reordered")
        if value in wanted:
            on_chain[value] = record
        remaining = next(iter(record["parents"]), None)
    require(remaining is None, "first-parent chain incomplete")
    off_chain = dict(commit_shards(evidence, inventory["off_chain"])) if inventory["off_chain"] else {}
    require(off_chain.keys() == wanted - on_chain.keys(), "official off-mainline merge objects missing or substituted")
    return on_chain, off_chain


def prose(raw):
    fence, out = None, []
    raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
    for line in raw.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            token, tail = marker.groups()
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not tail.strip():
                fence = None
        elif fence is None and not line.startswith(("    ", "\t")):
            out.append(re.sub(r"(`+).*?\1", "", line))
    return "\n".join(out)


def close_numbers(raw):
    text = prose(raw)
    numbers = set()
    for match in CLOSE.finditer(text):
        numbers.add(int(next(n for n in match.groups() if n)))
        end = match.end()
        while extra := MORE.match(text, end):
            numbers.add(int(next(n for n in extra.groups() if n)))
            end = extra.end()
    return numbers


def graph_connection(evidence, pages, operation, number, root, field, opened, done):
    """Validate page counts, stable object fields, explicit final page and cursors."""
    require(0 < len(pages) <= 100, "official GraphQL connection pages missing")
    after, objects, stable, total, cursors = None, [], None, None, set()
    for i, attempts in enumerate(pages):
        raw, _, opened = raw_exchange(evidence, attempts, operation,
            {"owner": "apache", "repo": "doris", "number": number, "first": 100, "after": after}, opened, done)
        node = raw["data"]["repository"][root]
        require(node["number"] == number, "GraphQL relation belongs to another object")
        current = {k: v for k, v in node.items() if k != field}
        require(stable is None or stable == current, "GraphQL PR metadata changed between pages")
        stable = current
        conn = node[field]
        count = conn["totalCount"]
        next_page = i < len(pages) - 1
        require(type(count) is int and total in (None, count) and 0 <= count
                and conn["pageInfo"]["hasNextPage"] is next_page
                and len(conn["nodes"]) == min(100, count - len(objects))
                and (i == 0 or bool(conn["nodes"])), "GraphQL pagination, counts or final page differ")
        total = count
        after = conn["pageInfo"]["endCursor"]
        require(not next_page or (isinstance(after, str) and after and after not in cursors), "invalid GraphQL cursor")
        cursors.add(after)
        objects.extend(conn["nodes"])
    require(len(objects) == total, "GraphQL relationship inventory incomplete")
    return stable, objects


def body_at_merge(stable, edits, created, merged):
    require(timestamp(stable["createdAt"]) == created, "PR creation time differs")
    body = stable["body"]
    if not isinstance(body, str):
        return None
    if not edits:
        return body if stable["lastEditedAt"] is None and stable["includesCreatedEdit"] is False else None
    if any(edit["deletedAt"] is not None or not isinstance(edit["diff"], str) or not edit["editedAt"] for edit in edits):
        return None
    times = [timestamp(edit["editedAt"]) for edit in edits]
    if (times != sorted(set(times)) or times[0] != created or stable["includesCreatedEdit"] is not True
            or stable["lastEditedAt"] is None or times[-1] != timestamp(stable["lastEditedAt"])
            or edits[-1]["diff"] != body):
        return None
    return next(edit["diff"] for when, edit in reversed(list(zip(times, edits))) if when <= merged)


def event_link(evidence, pages, issue, value, merged, opened, done):
    require(0 < len(pages) <= 100, "official issue timeline is incomplete")
    ids, events = set(), []
    for page, attempts in enumerate(pages, 1):
        raw, receipt, opened = raw_exchange(
            evidence, attempts, f"GET /issues/{issue}/timeline", {"page": page, "per_page": 100}, opened, done,
        )
        expect = [str(page + 1)] if page < len(pages) else []
        require(NEXT.findall(receipt["link"]) == expect and isinstance(raw, list) and len(raw) <= 100
                and (not expect or len(raw) == 100), "issue timeline lacks a verified last page")
        for item in raw:
            if item.get("id") is not None:
                require(item["id"] not in ids, "duplicate issue timeline event")
                ids.add(item["id"])
            if item.get("event") in ("closed", "reopened"):
                events.append((timestamp(item["created_at"]), item))
    require([when for when, _ in events] == sorted(when for when, _ in events),
            "issue lifecycle events are out of order")
    # GitHub can record the close on the next UTC second. A reopen after the
    # merge starts a different lifecycle; it cannot attest this merge.
    previously_open = True
    for when, item in events:
        if when < merged:
            previously_open = item["event"] == "reopened"
            continue
        return (previously_open and when <= merged + timedelta(seconds=1) and item["event"] == "closed"
                and item.get("commit_id") == value and item.get("commit_url") == f"{API}/commits/{value}")
    return False


def source_issue(evidence, archive, number, opened, done):
    raw, _, _ = raw_exchange(evidence, archive["rest"], f"GET /issues/{number}", {}, opened, done)
    initial, _, _ = raw_exchange(evidence, archive["creation"], "graphql.issue_creation", {
        "owner": "apache", "repo": "doris", "number": number,
    }, opened, done)
    issue = initial["data"]["repository"]["issue"]
    require(raw["number"] == issue["number"] == number and "pull_request" not in raw
            and raw["url"] == f"{API}/issues/{number}" and raw["html_url"] == issue["url"] == f"{GITHUB}/issues/{number}"
            and timestamp(raw["created_at"]) == timestamp(issue["createdAt"]), "foreign or unbound original issue")
    return structural_source(raw, issue), timestamp(raw["created_at"])


def verify_catalog(evidence, prelock, inventory, opened, done):
    first = inventory["capture"]
    cold = inventory["cold_capture"]
    require(first != cold and timestamp(first["completed_at"]) < timestamp(cold["started_at"]) <= done,
            "cold census must repeat from separate originals")
    a = census_pass(evidence, first, opened, timestamp(first["completed_at"]))
    b = census_pass(evidence, cold, timestamp(cold["started_at"]), done)
    require(a == b, "cold census disagrees on official PR IDs, OIDs or merge times")
    records = {n: row for n, row in a.items() if date.fromisoformat(START) <= row[2].date() < date.fromisoformat(END)}
    commits, off_chain = mainline(evidence, prelock, inventory, records, opened)
    main = {n for n, row in records.items() if row[3] in commits}
    require(set(inventory["relationships"]) == {str(n) for n in main}, "all mainline PR relationship records required")
    issue_cache = {}
    ordered = []
    for number, (_, created, merged, value) in records.items():
        if number not in main:
            picks = sorted({a or b for a, b in PICK.findall(prose(off_chain[value]["message"]))})
            ordered.append((merged, number, None, {"mechanical": "outside_first_parent", "merge_oid": value,
                                                   "picks": picks}))
            continue
        rel = inventory["relationships"][str(number)]
        pr, related = graph_connection(evidence, rel["closing_references"], "graphql.closing_issues", number,
            "pullRequest", "closingIssuesReferences", opened, done)
        require(pr["mergeCommit"]["oid"] == value, "related issues are from another merge")
        direct = set()
        for node in related:
            require(type(node["number"]) is int and node["number"] > 0
                    and isinstance(node["repository"]["nameWithOwner"], str), "invalid official issue reference")
            if node["repository"]["nameWithOwner"].casefold() == REPO:
                require(node["number"] not in direct and node["url"] == f"{GITHUB}/issues/{node['number']}",
                        "duplicate or foreign official issue reference")
                direct.add(node["number"])
        stable, edits = graph_connection(evidence, rel["body_history"], "graphql.pr_body_history", number,
            "pullRequest", "userContentEdits", opened, done)
        old_body = body_at_merge(stable, edits, created, merged)
        meta = commits[value]
        explicit = close_numbers(meta["message"]) | close_numbers(old_body or "")
        picks = {a or b for a, b in PICK.findall(prose(meta["message"] + "\n" + (old_body or "")))}
        require(set(rel["events"]) == {str(n) for n in direct - explicit},
                "closing event lists missing for official links without merge-time directives")
        issues = direct | explicit
        require(issues or old_body is not None, "unavailable merge-time body could conceal a closing relationship")
        if not issues:
            ordered.append((merged, number, None, {"mechanical": "no_related_issue", "merge_oid": value,
                "picks": sorted(picks), "body_history": "verified"}))
        for issue in issues:
            if issue not in issue_cache:
                issue_cache[issue] = source_issue(evidence, inventory["issues"][str(issue)], issue, opened, done)
            initial, opened_issue = issue_cache[issue]
            linked = issue in explicit or event_link(evidence, rel["events"][str(issue)], issue, value, merged, opened, done)
            require(linked or old_body is not None or opened_issue >= created
                    or initial["route"] is None or initial["direct_locator"],
                    "unavailable merge-time body leaves a material closing relationship unresolved")
            mechanical = None
            if not linked:
                mechanical = "no_merge_time_close"
            elif opened_issue >= created:
                mechanical = "issue_not_before_pr"
            elif initial["route"] is None:
                mechanical = "no_original_defect_route"
            elif initial["direct_locator"]:
                mechanical = "original_direct_locator"
            ordered.append((merged, number, issue, {"mechanical": mechanical, "merge_oid": value,
                "parents": meta["parents"], "original": initial, "picks": sorted(picks),
                "body_history": "unavailable" if old_body is None else "verified"}))
    require(set(inventory["issues"]) == {str(n) for n in issue_cache}, "unexpected or omitted issue originals")
    return sorted(ordered, key=lambda row: (row[0], row[1], row[2] or 0))
