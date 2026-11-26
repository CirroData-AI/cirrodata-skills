"""Cold checks for observed suite assertions, process identity and query profiles."""

from datetime import datetime, timedelta, timezone
import re
from pathlib import Path
from .sql_assertion_evidence import literal_queries


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ci_run(run, jobs, commit):
    names = {"test (" + v + ")" for v in ("3.10", "3.11", "3.12", "3.13", "3.14")} | {
        "release-package"
    }
    require(
        run["repository"]["full_name"] == "CirroData-AI/cirrodata-skills"
        and run["path"] == ".github/workflows/ci.yml"
        and type(run["id"]) is int
        and run["head_sha"] == commit
        and run["status"] == "completed"
        and run["conclusion"] == "success",
        "successful candidate control-plane workflow required",
    )
    records = jobs["jobs"]
    require(
        jobs["total_count"] == len(records) == 6
        and {j["name"] for j in records} == names
        and len({j["id"] for j in records}) == 6
        and all(
            j["run_id"] == run["id"]
            and j["run_attempt"] == run["run_attempt"]
            and j["head_sha"] == commit
            and j["status"] == "completed"
            and j["conclusion"] == "success"
            for j in records
        ),
        "six successful jobs from the same candidate run and attempt required",
    )


def sql_text(text):
    # Ignore only boundary padding; whitespace inside SQL strings is significant.
    return text.strip().removesuffix(";").rstrip()


def native_assertion(log, phase, tag, query, suite):
    escaped = re.escape(tag)
    target = Path(suite).stem
    start = list(
        re.finditer(
            r"(?m)^.*ScriptContext\.groovy:\d+\) - Run "
            + re.escape(target)
            + r" in [^\n]*"
            + re.escape(Path(suite).name)
            + r"\s*$",
            log,
        )
    )
    calls = list(
        re.finditer(
            r"(?m)^.*Suite\.groovy:\d+\) - Execute tag: " + escaped + r", sql:[ \t]*",
            log,
        )
    )
    require(
        len(start) == 1 and len(calls) == 1 and start[0].start() < calls[0].start(),
        "selected suite and unique target qt execution required",
    )
    tail = log[calls[0].end() :]
    body = re.split(r"(?m)^\d{4}-\d\d-\d\d[ T]\d\d:\d\d:", tail, maxsplit=1)[0]
    require(
        sql_text(body) == sql_text(query),
        "runner did not execute the reviewed literal SQL",
    )
    if phase == "before":
        failure = re.search(
            r"Check tag '" + escaped + r"' failed:[ \t]*\r?\n"
            r"[^\n]*(?:result mismatch|line \d+ mismatch)\b",
            tail,
            re.I,
        )
        require(
            failure
            and re.search(
                r"(?m)Run " + re.escape(target) + r" in [^\n]+ failed\s*$", tail
            ),
            "baseline failure must identify target golden result mismatch",
        )
    else:
        require(
            "Check tag '" + tag + "' failed" not in log
            and re.search(
                r"(?m)Run "
                + re.escape(target)
                + r" in [^\n]+ (?:succeed|success|succeeded)\s*$",
                tail,
            ),
            "candidate did not complete the same native suite after the target check",
        )
    return calls[0].start()


def event_time(line, offset):
    require(type(offset) is int and abs(offset) <= 14 * 60, "invalid runner UTC offset")
    timestamp = re.match(r"(\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:[.,]\d+)?)", line)
    require(timestamp, "native timestamp missing")
    return datetime.fromisoformat(timestamp[1].replace(",", ".")).replace(
        tzinfo=timezone(timedelta(minutes=offset))
    )


def window(log, offset):
    lines = [s for s in log.splitlines() if re.match(r"\d{4}-\d\d-\d\d ", s)]
    require(lines, "native timestamped run required")
    return event_time(lines[0], offset), event_time(lines[-1], offset)


def sources_in_suite(suite):
    q = literal_queries(suite, max_queries=4096)
    require(not q["queries_truncated"], "suite query scan truncated")
    return {
        row["tag"]: row["query"] for row in q["queries"] if row["tag_unique_in_source"]
    }


def profile_observations(
    reader, observations, launch, phase, log, queries, offset, suite, bounds, target_tag
):
    # The sampler exports the native profile and a query-ID ledger from this session.
    # Require matching SQL, query time, identity and opposing scan/index evidence.
    rows = reader.read(observations)
    require(
        rows["run_id"] == launch and rows["phase"] == phase,
        "profile observations from another run",
    )
    require(
        rows["on"]["tag"] == target_tag,
        "index profile must cover the actual target assertion",
    )
    ids = set()
    suite_start = re.search(
        r"(?m)^.*ScriptContext\.groovy:\d+\) - Run "
        + re.escape(Path(suite).stem)
        + r" in ",
        log,
    )
    require(suite_start, "selected suite start missing")
    statements = []
    audit = reader.read(rows["audit"], raw=True).decode().splitlines()
    clients = []

    for mode in ("on", "off"):
        entry = rows[mode]
        tag = entry["tag"]
        require(
            tag in queries and entry["query_id"] not in ids,
            "unbound or duplicate profiled query",
        )
        ids.add(entry["query_id"])
        require(
            re.fullmatch(r"[a-fA-F0-9]{16}-[a-fA-F0-9]{16}", entry["query_id"]),
            "invalid query ID",
        )
        match = re.search(
            r"(?m)^.*Suite\.groovy:\d+\) - Execute tag: "
            + re.escape(tag)
            + r", sql:[ \t]*",
            log,
        )
        require(
            match and match.start() > suite_start.start(),
            "profile tag absent from native run",
        )
        changes = re.findall(
            r"(?im)Suite\.groovy:\d+\) - Execute sql:\s*SET\s+enable_inverted_index_query\s*=\s*(true|false|0|1)\b",
            log[suite_start.start() : match.start()],
        )
        require(
            changes
            and changes[-1].lower()
            in (("true", "1") if mode == "on" else ("false", "0")),
            "index mode change absent or in the wrong order",
        )

        statement = re.split(
            r"(?m)^\d{4}-\d\d-\d\d[ T]\d\d:\d\d:", log[match.end() :], maxsplit=1
        )[0]
        require(
            sql_text(statement) == sql_text(queries[tag]), "profiled runner SQL differs"
        )
        statements.append(sql_text(statement))
        profile = reader.read(entry["profile"], raw=True).decode()

        def field(name):
            found = re.findall(r"(?m)^\s*- " + name + r":[ \t]*(.*?)\s*$", profile)
            require(len(found) == 1, "missing or ambiguous profile " + name)
            return found[0]

        require(
            field("Profile ID") == entry["query_id"]
            and field("Profile Completion State") == "COMPLETE"
            and field("Task State") == "OK",
            "incomplete or mismatched native query profile",
        )
        sql = re.search(
            r"(?ms)^\s*- Sql Statement:[ \t]*(.*?)\n\s*- [A-Za-z][A-Za-z ]+: ", profile
        )
        require(
            sql and sql_text(sql[1]) == sql_text(queries[tag]), "profile SQL differs"
        )
        entries = [
            line
            for line in audit
            if re.search(
                r"\|QueryId=" + re.escape(entry["query_id"]) + r"(?:\||$)", line
            )
        ]
        require(
            len(entries) == 1, "query ID missing or duplicated in original FE audit"
        )
        fields = dict(
            part.split("=", 1) for part in entries[0].split("|") if "=" in part
        )
        require(
            sql_text(fields["Stmt"]) == sql_text(statement)
            and fields["Db"] == field("Default Db")
            and fields["Client"],
            "FE audit query or database differs from the target check",
        )
        clients.append(fields["Client"])
        t = event_time(field("Start Time"), offset)
        require(
            bounds[0].replace(microsecond=0) <= t <= bounds[1],
            "profile outside native verification run",
        )
        rows_filtered = [
            int(n)
            for n in re.findall(
                r"(?m)^\s*- RowsInvertedIndexFiltered: (\d+)\s*$", profile
            )
        ]
        require(
            rows_filtered
            and (sum(rows_filtered) > 0 if mode == "on" else sum(rows_filtered) == 0),
            "profile does not distinguish actual index filtering from scan",
        )
        if mode == "off":
            times = re.findall(r"(?m)^\s*- InvertedIndexQueryTime: ([^\n]+)$", profile)
            require(
                times
                and all(
                    re.fullmatch(r"0(?:\.0+)?(?:ns|us|ms|s)", v.strip()) for v in times
                ),
                "scan control reports actual inverted index work",
            )
    require(
        clients[0] == clients[1] and statements[0] == statements[1],
        "on and off observations must compare the same SQL on the runner session",
    )
    require(
        rows["on"]["tag"] != rows["off"]["tag"],
        "two profile observations must belong to distinct checked tags",
    )


def verify_process(record, role, run_id, phase, point, digest):
    require(
        record["role"] == role
        and record["run_id"] == run_id
        and record["phase"] == phase
        and record["point"] == point
        and record["sha256"] == digest
        and type(record["pid"]) is int
        and record["pid"] > 0,
        "process observation identity differs",
    )
    command = record["ps"]
    require(
        (
            "org.apache.doris.DorisFE" in command
            if role == "fe"
            else re.search(r"(?:^|/)doris_be(?:\s|$)", command)
        ),
        "PID command is not the requested running engine",
    )
    inode, dev, path = record["inode"], record["dev"], record["artifact"]
    if record["backend"] == "proc":
        if role == "be":
            matched = (record["exe"], record["exe_inode"], record["exe_dev"]) == (
                path,
                inode,
                dev,
            )
        else:
            matched = any(
                (fd["name"], fd["ino"], fd["dev"]) == (path, inode, dev)
                for fd in record["fds"]
            )
            for line in record["maps"].splitlines():
                parts = line.split(maxsplit=5)
                if len(parts) == 6 and parts[5] == path:
                    major, minor = (int(n, 16) for n in parts[3].split(":"))
                    matched |= (
                        int(parts[4]) == inode
                        and [major, minor] == record["device_pair"]
                    )
    elif record["backend"] == "lsof":
        lines = record["fields"].splitlines()
        require(
            lines.count("p" + str(record["pid"])) == 1
            and sum(x.startswith("p") for x in lines) == 1,
            "lsof process identity differs",
        )
        entries = []
        for line in lines:
            if line.startswith("f"):
                entries.append({})
            if entries:
                entries[-1][line[:1]] = line[1:]
        matched = any(
            r.get("n") == path
            and r.get("i") == str(inode)
            and int(r.get("D", "-1"), 0) == dev
            and (role != "be" or r.get("f") == "txt")
            for r in entries
        )
    else:
        matched = False
    require(matched, "deployed bytes are not backed by the observed process artifact")
    stamp = datetime.fromisoformat(record["captured"])
    require(
        stamp.utcoffset() is not None,
        "process observation needs a timestamp with timezone",
    )
    return (record["pid"], command, record["host"], dev, inode), stamp


def process_interval(reader, refs, role, run_id, phase, digest, bounds):
    captures = [
        verify_process(reader.read(refs[point]), role, run_id, phase, point, digest)
        for point in ("start", "end")
    ]
    require(
        captures[0][0] == captures[1][0]
        and captures[0][1] <= bounds[0]
        and captures[1][1] >= bounds[1],
        "the same loaded process must bracket actual native suite execution",
    )
    return captures[0][0]
