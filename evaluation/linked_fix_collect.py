"""Build and cold-replay a linked-fix inventory from captured official exchanges."""

import argparse
from base64 import b64encode
from collections import deque
from datetime import date, timedelta
from pathlib import Path
import sys

from cirrodata_skills.prospective_journal import Evidence, read_json, require, seal, timestamp
from evaluation import linked_fix_source as source


class CapturedTransport:
    """Feed raw official request receipts in capture order, without opening a network connection."""

    def __init__(self, evidence, transcript):
        self.evidence = evidence
        self.entries = deque(transcript["requests"])
        self.objects = transcript["objects"]

    def request(self, operation, params):
        require(self.entries, f"original capture exhausted at {operation}")
        row = self.entries.popleft()
        require(row["operation"] == operation and row["params"] == params,
                f"original capture request differs at {operation}")
        return {**row, "response": self.evidence.read(row["response"], raw=True),
                "stderr": self.evidence.read(row["stderr"], raw=True)}

    def object(self, oid):
        require(oid in self.objects, f"original Git commit object missing: {oid}")
        return self.evidence.read(self.objects[oid], raw=True)


class Collector:
    def __init__(self, evidence, output, transport):
        self.evidence = evidence
        self.output = output
        self.transport = transport
        self.requests = []
        self.git_objects = []

    def save(self, name, material):
        file = self.output / name
        seal(file, material)
        return self.evidence.reference(file)

    def exchange(self, operation, params):
        attempts = []
        for _ in range(20):
            result = self.transport.request(operation, params)
            item = f"requests/{len(self.requests)+1:06}"
            receipt = self.save(item + ".receipt.json", {
                **result,
                "response": self.save(item + ".response", result["response"]),
                "stderr": self.save(item + ".stderr", result["stderr"]),
            })
            self.requests.append(receipt)
            attempts.append(receipt)
            if result["http_status"] == 200 and result["exit_status"] == 0:
                try:
                    payload = read_json(result["response"])
                except ValueError:
                    continue
                if not isinstance(payload, dict) or not payload.get("errors"):
                    return payload, attempts, result
        raise ValueError(f"official exchange still incomplete after retries: {operation}")

    def search(self, start, end):
        result = {"start": start.isoformat(), "end": end.isoformat(), "pages": []}
        ids = set()
        total = None
        for page in range(1, 11):
            raw, attempts, _ = self.exchange("GET /search/issues", {"q": source.query(start, end), "sort": "updated",
                "order": "asc", "per_page": 100, "page": page})
            result["pages"].append(attempts)
            count = raw["total_count"]
            require(type(count) is int and count >= 0 and total in (None, count), "official search count drift")
            total = count
            if total >= 1000 or raw["incomplete_results"]:
                require(page == 1 and (end - start).days > 1, "cannot enumerate a capped or incomplete day")
                mid = start + timedelta(days=(end - start).days // 2)
                first, left = self.search(start, mid)
                second, right = self.search(mid, end)
                require(not left & right, "duplicate PR from separate search shards")
                result["children"] = [first, second]
                return result, left | right
            ids.update(row["number"] for row in raw["items"])
            if page * 100 >= total:
                return result, ids
        raise ValueError("search pagination exceeded protocol")

    def capture(self, start, end):
        offset = len(self.requests)
        search, numbers = self.search(start, end)
        details, objects = {}, {}
        for number in sorted(numbers):
            raw, refs, _ = self.exchange(f"GET /pulls/{number}", {})
            details[str(number)] = refs
            objects[number] = raw
        first, last = map(self.evidence.read, (self.requests[offset], self.requests[-1]))
        return {"search": search, "details": details, "started_at": first["started_at"],
                "completed_at": last["finished_at"]}, objects

    def commit(self, oid_value):
        raw = self.transport.object(oid_value)
        parsed = source.commit_object(raw, oid_value)
        self.git_objects.append(oid_value)
        return parsed, {"oid": oid_value, "base64": b64encode(raw).decode()}

    def history(self, master, details):
        wanted = {row["merge_commit_sha"] for row in details.values()}
        shards, rows, examined, on_chain = [], [], set(), {}
        while master:
            require(master not in examined and len(examined) < 250000, "Git ancestry repeats or exceeds bound")
            examined.add(master)
            obj, item = self.commit(master)
            if master in wanted:
                on_chain[master] = obj
            rows.append(item)
            if len(rows) == 500:
                shards.append(self.save(f"git/first-parent-{len(shards):03}.json", rows))
                rows = []
            master = next(iter(obj["parents"]), None)
        if rows:
            shards.append(self.save(f"git/first-parent-{len(shards):03}.json", rows))
        missing = sorted(wanted - on_chain.keys())
        off_chain = [self.save(f"git/off-chain-{offset//500:03}.json",
                     [self.commit(value)[1] for value in missing[offset:offset + 500]])
                     for offset in range(0, len(missing), 500)]
        return shards, off_chain, on_chain

    def connection(self, op, number, field):
        cursor, pages, nodes = None, [], []
        for _ in range(100):
            raw, attempts, _ = self.exchange(op, {"owner": "apache", "repo": "doris", "number": number,
                                                     "first": 100, "after": cursor})
            pr = raw["data"]["repository"]["pullRequest"]
            conn = pr[field]
            pages.append(attempts)
            nodes.extend(conn["nodes"])
            meta = conn["pageInfo"]
            if not meta["hasNextPage"]:
                return pages, pr, nodes
            following = meta["endCursor"]
            require(following and following != cursor, "official GraphQL next cursor did not advance")
            cursor = following
        raise ValueError("official GraphQL pagination exceeded protocol")

    def events(self, issue):
        pages = []
        for page in range(1, 101):
            _, attempts, receipt = self.exchange(f"GET /issues/{issue}/timeline", {"page": page, "per_page": 100})
            pages.append(attempts)
            next_pages = source.NEXT.findall(receipt["link"])
            if not next_pages:
                return pages
            require(next_pages == [str(page + 1)], "official timeline is missing a consecutive page")
        raise ValueError("official timeline pagination exceeded protocol")

    def related(self, details, commits):
        relationships, issues = {}, {}
        for number, item in sorted(details.items()):
            oid_value = item["merge_commit_sha"]
            merged = timestamp(item["merged_at"])
            if oid_value not in commits:
                continue
            closes, _, located = self.connection("graphql.closing_issues", number, "closingIssuesReferences")
            history, pr, edits = self.connection("graphql.pr_body_history", number, "userContentEdits")
            body = source.body_at_merge(pr, edits, timestamp(item["created_at"]), merged) or ""
            marked = source.close_numbers(commits[oid_value]["message"]) | source.close_numbers(body)
            official = {node["number"] for node in located if node["repository"]["nameWithOwner"].casefold() == source.REPO}
            events = {str(issue): self.events(issue) for issue in sorted(official - marked)}
            relationships[str(number)] = {"closing_references": closes, "body_history": history, "events": events}
            for issue in sorted(official | marked):
                if str(issue) not in issues:
                    _, rest, _ = self.exchange(f"GET /issues/{issue}", {})
                    _, creation, _ = self.exchange("graphql.issue_creation", {"owner": "apache", "repo": "doris",
                                                                                "number": issue})
                    issues[str(issue)] = {"rest": rest, "creation": creation}
        return relationships, issues

    def collect(self, prelock_ref, prelock):
        start, end = map(date.fromisoformat, (source.START, source.END))
        first, _ = self.capture(start, end)
        cold, details = self.capture(start, end)
        details = {n: row for n, row in details.items() if start <= timestamp(row["merged_at"]).date() < end}
        first_parent, off_chain, commits = self.history(prelock["master_oid"], details)
        relationships, issues = self.related(details, commits)
        last = max((self.evidence.read(ref)["finished_at"] for ref in self.requests), key=timestamp)
        return self.save("inventory.json", {"format": "cirrodata.linked-fix-source/v1", "prelock": prelock_ref,
            "capture": first, "cold_capture": cold, "first_parent": first_parent, "off_chain": off_chain,
            "relationships": relationships, "issues": issues, "exported_at": last})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", required=True, type=Path)
    parser.add_argument("--prelock", required=True)
    parser.add_argument("--prelock-sha256", required=True)
    parser.add_argument("--transcript", required=True)
    parser.add_argument("--transcript-sha256", required=True)
    parser.add_argument("--out", required=True, help="new directory relative to the evidence root")
    args = parser.parse_args(argv)
    evidence = Evidence(args.evidence_root)
    output = evidence.at(args.out)
    output.mkdir(parents=True)
    prelock_ref = {"path": args.prelock, "sha256": args.prelock_sha256}
    transcript_ref = {"path": args.transcript, "sha256": args.transcript_sha256}
    try:
        prelock = evidence.read(prelock_ref)
        transcript = evidence.read(transcript_ref)
        require(transcript["format"] == "cirrodata.linked-fix-raw-transcript/v1" and transcript["prelock"] == prelock_ref
                and transcript["scope"] == prelock["scope"]
                and prelock["format"] == "cirrodata.linked-fix-prelock/v1", "capture is not bound to this prelock")
        transport = CapturedTransport(evidence, transcript)
        collector = Collector(evidence, output, transport)
        inv = collector.collect(prelock_ref, prelock)
        require(not transport.entries, "unconsumed official requests at end of replay")
        cold = Evidence(args.evidence_root)
        inventory = cold.read(inv)
        rows = source.verify_catalog(cold, cold.read(prelock_ref), inventory, timestamp(prelock["locked_at"]),
                                     timestamp(inventory["exported_at"]))
        cold.verify()
        report = {"status": "verified", "inventory": inv, "requests": collector.requests, "source_rows": len(rows),
                  "git_objects": collector.git_objects, "transcript": transcript_ref,
                  "read_set": [{"path": path.relative_to(cold.root).as_posix(), "sha256": value}
                               for path, value in sorted(cold.bindings.items())]}
        seal(output / "receipt.json", report)
        print(inv["sha256"])
        return 0
    except (OSError, KeyError, TypeError, ValueError) as exc:
        seal(output / "receipt.json", {"status": "blocked", "transcript": transcript_ref, "reason": str(exc)})
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
