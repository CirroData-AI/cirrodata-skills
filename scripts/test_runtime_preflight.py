#!/usr/bin/env python3
"""Check whether a Doris worktree can execute manifest-required tests."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text  # type: ignore


VERSION = "2026-10-14-v1.4-topology-dependencies"
SCHEMA_VERSION = "cirrodata.test-runtime/v2"

MODULE_PREFIXES = {"fe": "fe/", "be": "be/"}
BUILD_ARTIFACT_CANDIDATES = {
    "fe": ("output/fe/lib/doris-fe.jar", "fe/fe-core/target/doris-fe.jar"),
    "fe_common": (
        "output/fe/lib/fe-common-1.2-SNAPSHOT.jar",
        "fe/fe-common/target/doris-fe-common.jar",
    ),
    "be": ("output/be/lib/doris_be", "be/output/lib/doris_be"),
}
DEPLOYED_ARTIFACT_PATHS = {
    "fe": "fe/lib/doris-fe.jar",
    "fe_common": "fe/lib/fe-common-1.2-SNAPSHOT.jar",
    "be": "be/lib/doris_be",
}
DEPLOYABLE_PREFIXES = (
    ("fe_common", "fe/fe-common/"),
    ("fe", "fe/"),
    ("be", "be/"),
)


def read_object(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return value


def command_result(command: List[str], *, env: Dict[str, str], timeout: int, max_output_chars: int = 2000) -> Dict[str, Any]:
    try:
        proc = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=timeout, check=False)
        output = proc.stdout.rstrip("\r\n")
        return {"returncode": proc.returncode, "output": output[:max_output_chars], "truncated": len(output) > max_output_chars}
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        return {"returncode": None, "output": output[:2000], "timed_out": True}
    except OSError as exc:
        return {"returncode": None, "output": str(exc)}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def artifact_snapshot(path: Optional[Path]) -> Dict[str, Any]:
    if path is None:
        return {"path": "", "resolved_path": "", "exists": False, "symlink": False, "sha256": "", "mtime_ns": 0}
    requested = path.expanduser().absolute()
    resolved = requested.resolve(strict=False)
    exists = resolved.is_file()
    return {
        "path": str(requested),
        "resolved_path": str(resolved),
        "exists": exists,
        "symlink": requested.is_symlink(),
        "sha256": sha256_file(resolved) if exists else "",
        "mtime_ns": resolved.stat().st_mtime_ns if exists else 0,
    }


def repository_head(repo: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        text=True,
        capture_output=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def timezone_aware_timestamp(value: str) -> bool:
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None


def select_build_artifact(repo: Path, module: str, override: str) -> Path:
    if override:
        return Path(override)
    candidates = [repo / rel for rel in BUILD_ARTIFACT_CANDIDATES[module]]
    return next((path for path in candidates if path.is_file()), candidates[0])


def select_deployed_artifact(module: str, override: str, runtime_root: str) -> Optional[Path]:
    if override:
        return Path(override)
    if runtime_root:
        return Path(runtime_root) / DEPLOYED_ARTIFACT_PATHS[module]
    return None


def resolve_patch_scope(manifest: Dict[str, Any], execution: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    execution_paths = ((execution or {}).get("patch") or {}).get("paths") if execution else None
    if isinstance(execution_paths, list) and execution_paths:
        paths = [str(path) for path in execution_paths if str(path).strip()]
        source = "patch_execution"
    else:
        paths = [str(path) for path in manifest.get("allowed_files") or [] if str(path).strip()]
        source = "patch_manifest"
    modules = [module for module, prefix in MODULE_PREFIXES.items() if any(path.startswith(prefix) for path in paths)]
    deployable_paths: Dict[str, List[str]] = {}
    for path in paths:
        for deployable, prefix in DEPLOYABLE_PREFIXES:
            if path.startswith(prefix):
                deployable_paths.setdefault(deployable, []).append(path)
                break
    return {
        "source": source,
        "paths": list(dict.fromkeys(paths)),
        "modules": modules,
        "deployables": list(deployable_paths),
        "deployable_paths": deployable_paths,
    }


def build_report(
    args: argparse.Namespace,
    manifest: Dict[str, Any],
    execution: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    repo = Path(args.repo_dir).expanduser().resolve()
    required_tests = [str(item) for item in manifest.get("required_tests") or [] if str(item).strip()]
    regression_required = any(path.startswith("regression-test/") and path.endswith(".groovy") for path in required_tests)
    checks: List[Dict[str, Any]] = []
    blocker_codes: List[str] = []
    patch_scope = resolve_patch_scope(manifest, execution)
    artifacts: Dict[str, Dict[str, Any]] = {}

    def record(name: str, passed: bool, detail: str, *, required: bool = True, blocker_code: str = "") -> None:
        item = {"name": name, "status": "pass" if passed else "failure", "required": required, "detail": detail}
        if blocker_code:
            item["blocker_code"] = blocker_code
        checks.append(item)
        if required and not passed and blocker_code and blocker_code not in blocker_codes:
            blocker_codes.append(blocker_code)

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

    jar_matches = (
        sorted(path for path in (repo / "output/regression-test/lib").glob("regression-test-*.jar") if path.is_file())
        if regression_required
        else []
    )
    jar_ready = bool(jar_matches) if regression_required else True
    external_jar = Path(args.regression_framework_jar).expanduser().resolve() if args.regression_framework_jar else None
    if regression_required and external_jar and external_jar.is_file():
        jar_ready = True
    jar_detail = f"worktree_jars={[str(path) for path in jar_matches]}"
    if external_jar:
        jar_detail += f", external_candidate={external_jar}, exists={external_jar.is_file()}"
    record("regression_framework_jar", jar_ready, jar_detail, required=regression_required)

    for deployable in patch_scope["deployables"]:
        build_path = select_build_artifact(
            repo,
            deployable,
            str(getattr(args, f"build_{deployable}_artifact", "") or ""),
        )
        deployed_path = select_deployed_artifact(
            deployable,
            str(getattr(args, f"deployed_{deployable}_artifact", "") or ""),
            str(getattr(args, "runtime_root", "") or ""),
        )
        build = artifact_snapshot(build_path)
        deployed = artifact_snapshot(deployed_path)
        source_paths = patch_scope["deployable_paths"][deployable]
        source_mtimes = [
            (repo / path).stat().st_mtime_ns
            for path in source_paths
            if (repo / path).is_file() and not (repo / path).is_symlink()
        ]
        newest_source_mtime_ns = max(source_mtimes, default=0)
        hash_match = bool(build["exists"] and deployed["exists"] and build["sha256"] == deployed["sha256"])
        fresh = bool(build["exists"] and newest_source_mtime_ns and build["mtime_ns"] >= newest_source_mtime_ns)
        artifacts[deployable] = {
            "required": True,
            "source_paths": source_paths,
            "newest_source_mtime_ns": newest_source_mtime_ns,
            "build": build,
            "deployed": deployed,
            "hash_match": hash_match,
            "fresh": fresh,
        }
        record(
            f"{deployable}_build_artifact",
            bool(build["exists"]),
            f"path={build['path']}, resolved={build['resolved_path']}",
            blocker_code="missing_build_artifact",
        )
        record(
            f"{deployable}_deployed_artifact",
            bool(deployed["exists"]),
            f"path={deployed['path']}, resolved={deployed['resolved_path']}",
            blocker_code="missing_deployed_artifact",
        )
        record(
            f"{deployable}_artifact_hash",
            hash_match,
            f"build_sha256={build['sha256']}, deployed_sha256={deployed['sha256']}",
            blocker_code="deployed_artifact_mismatch",
        )
        record(
            f"{deployable}_build_freshness",
            fresh,
            f"newest_source_mtime_ns={newest_source_mtime_ns}, build_mtime_ns={build['mtime_ns']}",
            blocker_code="stale_build",
        )

    source_commit = str(getattr(args, "source_commit", "") or repository_head(repo))
    deployed_source_commit = str(getattr(args, "deployed_source_commit", "") or "")
    require_provenance = bool(getattr(args, "require_deployment_provenance", False))
    nodes: Dict[str, Dict[str, Any]] = {}
    for module in patch_scope["modules"]:
        version = str(getattr(args, f"deployed_{module}_version", "") or "")
        start_time = str(getattr(args, f"{module}_start_time", "") or "")
        nodes[module] = {
            "version": version,
            "start_time": start_time,
            "start_time_valid": timezone_aware_timestamp(start_time),
        }
        if require_provenance:
            record(
                f"{module}_node_version",
                bool(version),
                f"version={version}",
                blocker_code="missing_node_version",
            )
            record(
                f"{module}_process_start_time",
                timezone_aware_timestamp(start_time),
                f"start_time={start_time}",
                blocker_code="missing_process_start_time",
            )
    commit_match = bool(source_commit and deployed_source_commit and source_commit == deployed_source_commit)
    if require_provenance and patch_scope["modules"]:
        record(
            "deployed_source_commit",
            commit_match,
            f"source_commit={source_commit}, deployed_source_commit={deployed_source_commit}",
            blocker_code="deployed_source_commit_mismatch",
        )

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

    try:
        from cirrodata_skills.runtime_diagnostics import suite_udf_dependencies, topology_checks
    except ModuleNotFoundError:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from cirrodata_skills.runtime_diagnostics import suite_udf_dependencies, topology_checks
    if regression_required:
        dependencies = suite_udf_dependencies(repo, required_tests)
        dependencies.extend(Path(path).expanduser() for path in getattr(args, "udf_jar", []))
        for index, dependency in enumerate(dict.fromkeys(dependencies)):
            record(f"udf_dependency_{index}", dependency.is_file() and not dependency.is_symlink(),
                   f"path={dependency}; build the suite's UDF artifact before running regression",
                   blocker_code="missing_udf_dependency")
    if regression_required and getattr(args, "check_topology", False):
        if not mysql:
            record("node_topology", False, "Install/select mysql client for SHOW FRONTENDS/SHOW BACKENDS",
                   blocker_code="topology_unavailable")
        else:
            prefix = [mysql, "--protocol=TCP", f"--connect-timeout={args.timeout_sec}",
                      f"-h{args.fe_host}", f"-P{args.fe_query_port}", f"-u{args.mysql_user}", "--batch"]
            tables = [command_result(prefix + ["-e", sql], env=env, timeout=args.timeout_sec, max_output_chars=65536)
                      for sql in ("SHOW FRONTENDS", "SHOW BACKENDS")]
            if any(table.get("returncode") != 0 or table.get("truncated") for table in tables):
                record("node_topology", False, "Cannot retrieve complete node tables from selected FE",
                       blocker_code="topology_unavailable")
            else:
                for check in topology_checks(tables[0]["output"], tables[1]["output"],
                                             getattr(args, "expected_runtime_commit", "")):
                    record(check["name"], check["passed"], check["detail"] + "; " + check["action"],
                           blocker_code=check["code"])
    release_commit = getattr(args, "release_commit", "")
    if release_commit:
        baseline = getattr(args, "baseline_commit", "") or source_commit
        ancestry = command_result(["git", "-C", str(repo), "merge-base", "--is-ancestor", baseline, release_commit],
                                  env=os.environ.copy(), timeout=args.timeout_sec)
        shallow = command_result(["git", "-C", str(repo), "rev-parse", "--is-shallow-repository"],
                                 env=os.environ.copy(), timeout=args.timeout_sec)
        code = "baseline_not_ancestor" if ancestry.get("returncode") == 1 and shallow.get("output") == "false" else "git_history_incomplete"
        record("baseline_ancestry", ancestry.get("returncode") == 0,
               f"baseline={baseline}, release={release_commit}; fetch the exact missing history and retry inspection",
               blocker_code=code)

    failures = [item for item in checks if item["required"] and item["status"] == "failure"]
    return {
        "preflight_version": VERSION,
        "status": "ready" if not failures else "environment_blocked",
        "repository": str(repo),
        "required_tests": required_tests,
        "patch_scope": patch_scope,
        "artifacts": artifacts,
        "deployment_provenance": {
            "required": require_provenance,
            "source_commit": source_commit,
            "deployed_source_commit": deployed_source_commit,
            "commit_match": commit_match,
            "nodes": nodes,
        },
        "checks": checks,
        "environment": {
            "platform": "macos" if platform.system() == "Darwin" else platform.system().lower(),
            "architecture": platform.machine(),
            "topology": {"checked": bool(getattr(args, "check_topology", False)),
                         "expected_commit": getattr(args, "expected_runtime_commit", "")},
            "java_home": str(java_home) if java_home else "",
            "java_major": java_major,
            "be_health_url": args.be_health_url,
            "fe_endpoint": f"{args.fe_host}:{args.fe_query_port}",
            "regression_framework_jar": str(jar_matches[0]) if jar_matches else (str(external_jar) if external_jar else ""),
        },
        "decision": {
            "can_execute_required_tests": not failures,
            "next_action": "Run manifest required tests." if not failures else "Resolve failed runtime checks before executing tests; do not change production code.",
        },
        "errors": [f"{item['name']}: {item['detail']}" for item in failures],
        "blocker_codes": blocker_codes,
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
    parser.add_argument("--patch-execution-report", default="")
    parser.add_argument("--runtime-root", default="")
    parser.add_argument("--build-fe-artifact", default="")
    parser.add_argument("--deployed-fe-artifact", default="")
    parser.add_argument("--build-fe-common-artifact", default="")
    parser.add_argument("--deployed-fe-common-artifact", default="")
    parser.add_argument("--build-be-artifact", default="")
    parser.add_argument("--deployed-be-artifact", default="")
    parser.add_argument("--source-commit", default="")
    parser.add_argument("--deployed-source-commit", default="")
    parser.add_argument("--deployed-fe-version", default="")
    parser.add_argument("--deployed-be-version", default="")
    parser.add_argument("--fe-start-time", default="")
    parser.add_argument("--be-start-time", default="")
    parser.add_argument("--require-deployment-provenance", action="store_true")
    parser.add_argument("--check-topology", action="store_true", help="Inspect live FE/BE node versions and inactive registrations before regression")
    parser.add_argument("--expected-runtime-commit", default="")
    parser.add_argument("--udf-jar", action="append", default=[], help="Additional required UDF artifact; standard suitePath JAR references are checked automatically")
    parser.add_argument("--release-commit", default="", help="Exact release commit for historical ancestry verification")
    parser.add_argument("--baseline-commit", default="")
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
        execution_path = Path(args.patch_execution_report).expanduser().resolve() if args.patch_execution_report else None
        execution = read_object(execution_path) if execution_path and execution_path.is_file() else None
        report = build_report(args, read_object(manifest_path), execution)
        report["inputs"] = {
            "manifest": str(manifest_path),
            "patch_execution_report": str(execution_path) if execution_path else "",
        }
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="test_runtime_preflight",
            producer_name="test_runtime_preflight.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=[str(manifest_path), str(execution_path) if execution_path else None],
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
