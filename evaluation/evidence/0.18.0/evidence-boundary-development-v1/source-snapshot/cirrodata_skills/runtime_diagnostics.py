"""Pure diagnostics for observed Doris node tables and regression dependencies."""
from __future__ import annotations

import re
from pathlib import Path


def parse_node_table(text: str) -> list[dict[str, str]]:
    lines = text.rstrip("\r\n").splitlines()
    if not lines:
        raise ValueError("empty node response")
    headers = lines[0].split("\t")
    if not {"Alive", "Version"}.issubset(headers) or len(headers) != len(set(headers)):
        raise ValueError("node response requires unique Alive/Version columns")
    rows = []
    for line in lines[1:]:
        values = line.split("\t")
        if len(values) != len(headers):
            raise ValueError("incomplete node response; inspect full SHOW node tables")
        rows.append(dict(zip(headers, values)))
    return rows


def version_commit(version: str) -> str:
    match = re.search(r"-([a-f0-9]{7,40})(?:$|\s)", version)
    return match.group(1) if match else ""


def topology_checks(frontends: str, backends: str, expected_commit: str = "") -> list[dict]:
    checks = []
    try:
        nodes = {"fe": parse_node_table(frontends) if frontends.strip() else [],
                 "be": parse_node_table(backends) if backends.strip() else []}
    except ValueError as exc:
        return [{"name": "node_topology", "passed": False, "code": "topology_unavailable",
                 "detail": str(exc), "action": "Retrieve complete SHOW FRONTENDS/SHOW BACKENDS from the selected FE."}]
    observed = []
    for kind, rows in nodes.items():
        live = [row for row in rows if row["Alive"].lower() == "true"]
        checks.append({"name": f"{kind}_live_nodes", "passed": bool(live), "code": "missing_live_node",
                       "detail": f"{len(live)} live {kind} nodes", "action": "Start the matching declared runtime and verify its ports."})
        stale = [row for row in rows if row["Alive"].lower() != "true"]
        checks.append({"name": f"{kind}_inactive_nodes", "passed": not stale, "code": "inactive_registered_node",
                       "detail": f"{len(stale)} inactive registered {kind} nodes",
                       "action": "Review inactive nodes before testing; multi-node UDF distribution may attempt SSH. Restart or remove only after confirming ownership."})
        observed.extend((kind, row["Version"], version_commit(row["Version"])) for row in live)
    commits = [commit for _, _, commit in observed]
    compatible = bool(observed) and all(commits)
    if compatible:
        reference = expected_commit or max(commits, key=len)
        compatible = all(reference.startswith(commit) or commit.startswith(reference) for commit in commits)
    checks.append({"name": "node_source_versions", "passed": compatible, "code": "node_version_mismatch",
                   "detail": f"expected={expected_commit}; observed={observed}",
                   "action": "Deploy FE and BE from the same declared source baseline; retain source and artifact hashes."})
    return checks


def suite_udf_dependencies(repo: Path, tests: list[str]) -> list[Path]:
    dependencies = set()
    suites = (repo / "regression-test/suites").resolve()
    for relative in tests:
        source = (repo / relative).resolve()
        if not source.is_relative_to(suites) or not source.is_file() or source.suffix != ".groovy":
            continue
        text = source.read_text(encoding="utf-8")
        for match in re.finditer(r"\$\{(?:context\.)?config\.suitePath\}/([^\s\"']+\.jar)", text):
            path = suites / match.group(1)
            if not path.resolve().is_relative_to(suites):
                raise ValueError("UDF dependency escapes suite root")
            dependencies.add(path)
    return sorted(dependencies)


def verified_topology_report(report: dict, baseline: str) -> bool:
    topology = report.get("environment", {}).get("topology", {})
    expected = {"fe_live_nodes", "be_live_nodes", "fe_inactive_nodes", "be_inactive_nodes", "node_source_versions"}
    passed = {item.get("name") for item in report.get("checks", [])
              if item.get("status") == "pass" and item.get("required") is True}
    return topology.get("checked") is True and topology.get("expected_commit") == baseline and expected.issubset(passed)
