#!/usr/bin/env python3
"""Check whether a Doris worktree can execute manifest-required tests."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text  # type: ignore


VERSION = "2026-07-17-v1-doris-test-runtime-preflight"
SCHEMA_VERSION = "cirrodata.test-runtime/v1"


def read_object(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return value


def command_result(command: List[str], *, env: Dict[str, str], timeout: int) -> Dict[str, Any]:
    try:
        proc = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=timeout, check=False)
        return {"returncode": proc.returncode, "output": proc.stdout.strip()[:2000]}
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        return {"returncode": None, "output": output[:2000], "timed_out": True}
    except OSError as exc:
        return {"returncode": None, "output": str(exc)}


def build_report(args: argparse.Namespace, manifest: Dict[str, Any]) -> Dict[str, Any]:
    repo = Path(args.repo_dir).expanduser().resolve()
    required_tests = [str(item) for item in manifest.get("required_tests") or [] if str(item).strip()]
    regression_required = any(path.startswith("regression-test/") and path.endswith(".groovy") for path in required_tests)
    checks: List[Dict[str, Any]] = []

    def record(name: str, passed: bool, detail: str, *, required: bool = True) -> None:
        checks.append({"name": name, "status": "pass" if passed else "failure", "required": required, "detail": detail})

    java_home_raw = args.java_home
    java_home_tool = Path("/usr/libexec/java_home")
    if not java_home_raw and java_home_tool.is_file():
        detected = command_result([str(java_home_tool), "-v", "17"], env=os.environ.copy(), timeout=args.timeout_sec)
        if detected.get("returncode") == 0 and str(detected.get("output") or "").strip():
            java_home_raw = str(detected["output"]).strip().splitlines()[-1]
    java_home = Path(java_home_raw).expanduser().resolve() if java_home_raw else None
    java_raw = str(java_home / "bin/java") if java_home else (shutil.which("java") or "")
    java_result = command_result([java_raw, "-version"], env=os.environ.copy(), timeout=args.timeout_sec) if java_raw else {"returncode": None, "output": "java not found"}
    match = re.search(r'version "(\d+)', str(java_result.get("output") or ""))
    java_major = int(match.group(1)) if match else None
    record("jdk17", java_result.get("returncode") == 0 and java_major == 17, f"java={java_raw}, major={java_major}, output={java_result.get('output', '')[:300]}")

    jar_matches = sorted((repo / "output/regression-test/lib").glob("regression-test-*.jar")) if regression_required else []
    jar_ready = bool(jar_matches) if regression_required else True
    external_jar = Path(args.regression_framework_jar).expanduser().resolve() if args.regression_framework_jar else None
    jar_detail = f"worktree_jars={[str(path) for path in jar_matches]}"
    if external_jar:
        jar_detail += f", external_candidate={external_jar}, exists={external_jar.is_file()}"
    record("regression_framework_jar", jar_ready, jar_detail, required=regression_required)

    be_passed = True
    be_detail = "not required"
    sql_passed = True
    sql_detail = "not required"
    if regression_required:
        try:
            with urllib.request.urlopen(args.be_health_url, timeout=args.timeout_sec) as response:
                body = response.read(2000).decode("utf-8", errors="replace")
                be_passed = response.status == 200 and ("OK" in body or '"status"' in body)
                be_detail = f"http_status={response.status}, body={body[:500]}"
        except Exception as exc:
            be_passed = False
            be_detail = str(exc)
        mysql = args.mysql_client or shutil.which("mysql") or ""
        if not mysql:
            sql_passed, sql_detail = False, "mysql client not found"
        else:
            env = os.environ.copy()
            if args.mysql_password_env:
                password = os.environ.get(args.mysql_password_env, "")
                if password:
                    env["MYSQL_PWD"] = password
            command = [mysql, "--protocol=TCP", f"--connect-timeout={args.timeout_sec}", f"-h{args.fe_host}", f"-P{args.fe_query_port}", f"-u{args.mysql_user}", "--batch", "--skip-column-names", "-e", args.sql]
            sql_result = command_result(command, env=env, timeout=args.timeout_sec)
            sql_passed = sql_result.get("returncode") == 0
            sql_detail = f"returncode={sql_result.get('returncode')}, output={sql_result.get('output', '')[:1000]}"
        record("be_health", be_passed, be_detail)
        record("simple_sql", sql_passed, sql_detail)

    failures = [item for item in checks if item["required"] and item["status"] == "failure"]
    return {
        "preflight_version": VERSION,
        "status": "ready" if not failures else "environment_blocked",
        "repository": str(repo),
        "required_tests": required_tests,
        "checks": checks,
        "environment": {
            "java_home": str(java_home) if java_home else "",
            "java_major": java_major,
            "be_health_url": args.be_health_url,
            "fe_endpoint": f"{args.fe_host}:{args.fe_query_port}",
            "regression_framework_jar": str(jar_matches[0]) if jar_matches else "",
        },
        "decision": {
            "can_execute_required_tests": not failures,
            "next_action": "Run manifest required tests." if not failures else "Resolve failed runtime checks before executing tests; do not change production code.",
        },
        "errors": [f"{item['name']}: {item['detail']}" for item in failures],
        "inputs": {},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = ["# Test Runtime Preflight", "", f"- Status: `{report['status']}`", f"- Repository: `{report['repository']}`", "", "## Checks", ""]
    lines.extend(f"- `{item['status']}` {item['name']} (required={str(item['required']).lower()}): {item['detail']}" for item in report["checks"])
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Preflight the runtime needed for manifest-required Doris tests.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--manifest", default=".skill-runs/patch-apply/patch-edit-manifest.json")
    parser.add_argument("--java-home", default=os.environ.get("JAVA_HOME", ""))
    parser.add_argument("--regression-framework-jar", default="")
    parser.add_argument("--be-health-url", default="http://127.0.0.1:8040/api/health")
    parser.add_argument("--fe-host", default="127.0.0.1")
    parser.add_argument("--fe-query-port", type=int, default=9030)
    parser.add_argument("--mysql-client", default="")
    parser.add_argument("--mysql-user", default="root")
    parser.add_argument("--mysql-password-env", default="DORIS_MYSQL_PASSWORD")
    parser.add_argument("--sql", default="SELECT 1")
    parser.add_argument("--timeout-sec", type=int, default=10)
    parser.add_argument("--output-dir", default=".skill-runs/test-runtime")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "test-runtime-preflight.json"
    output_md = output_dir / "test-runtime-preflight.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    try:
        manifest_path = Path(args.manifest).expanduser().resolve()
        report = build_report(args, read_object(manifest_path))
        report["inputs"] = {"manifest": str(manifest_path)}
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="test_runtime_preflight",
            producer_name="test_runtime_preflight.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=[str(manifest_path)],
        )
        atomic_write_json(output_json, report)
        atomic_write_text(output_md, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Test runtime preflight status: {report['status']}")
    print(f"Report written to: {output_json}")
    return 0 if report["status"] == "ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
