#!/usr/bin/env python3
"""
Doris Skill Agent CLI.

Place this file at:
  cirrodata-skills/scripts/doris_agent_cli.py

Purpose:
  Provide command-style entry points such as /doris-route and /doris-pr-check
  for local use or for an Agent runtime to call.

Expected project layout:
  cirrodata-skills/
  ├── knowledge-map/
  └── scripts/
      ├── validate_knowledge_map.py
      ├── route_request.py
      ├── pr_check.py
      └── doris_agent_cli.py

Examples:
  python3 scripts/doris_agent_cli.py /doris-route \
    --query "修复 Nereids 下 count distinct 查询结果错误"

  python3 scripts/doris_agent_cli.py /doris-pr-check \
    --repo-dir /path/to/apache/doris \
    --base-ref origin/branch-3.1 \
    --query "修复 Nereids 下 count distinct 查询结果错误"
"""

from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

VERSION = "2026-06-30-v1-doris-agent-cli"


class CommandError(RuntimeError):
    pass


def project_root() -> Path:
    # scripts/doris_agent_cli.py -> project root is parent of scripts.
    return Path(__file__).resolve().parent.parent


def script_path(name: str) -> Path:
    return project_root() / "scripts" / name


def default_knowledge_map_dir() -> Path:
    return project_root() / "knowledge-map"


def default_report_dir() -> Path:
    return project_root() / "scripts"


def run_cmd(args: Sequence[str], *, dry_run: bool = False, capture: bool = False) -> subprocess.CompletedProcess[str]:
    printable = " ".join(shlex.quote(a) for a in args)
    print(f"$ {printable}")
    if dry_run:
        return subprocess.CompletedProcess(args=list(args), returncode=0, stdout="", stderr="")
    return subprocess.run(
        list(args),
        check=False,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def require_success(result: subprocess.CompletedProcess[str], action: str) -> None:
    if result.returncode != 0:
        if result.stdout:
            print(result.stdout, file=sys.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise CommandError(f"{action} failed with exit code {result.returncode}")


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--knowledge-map-dir", default=str(default_knowledge_map_dir()), help="Knowledge map directory.")
    parser.add_argument("--report-dir", default=str(default_report_dir()), help="Directory for generated reports.")
    parser.add_argument("--query", default="", help="Natural-language task, issue summary, or intent text.")
    parser.add_argument("--format", choices=["markdown", "yaml", "json"], default="markdown", help="Output format.")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing them.")


def add_repo_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo-dir", default=os.environ.get("DORIS_REPO", ""), help="Local Apache Doris repo. Can also be set by DORIS_REPO.")
    parser.add_argument("--base-ref", default=os.environ.get("BASE_REF", "origin/branch-3.1"), help="Git base ref for diff checks.")


def validate_knowledge_map(args: argparse.Namespace, *, strict: bool = False) -> Path:
    report = Path(args.report_dir).resolve() / "validation-report.md"
    cmd = [
        sys.executable,
        str(script_path("validate_knowledge_map.py")),
        "--knowledge-map-dir",
        str(Path(args.knowledge_map_dir).resolve()),
        "--report",
        str(report),
    ]
    repo_dir = getattr(args, "repo_dir", "") or ""
    if repo_dir:
        cmd.extend(["--repo-dir", str(Path(repo_dir).resolve())])
    if strict:
        cmd.append("--strict")
    result = run_cmd(cmd, dry_run=args.dry_run)
    require_success(result, "Knowledge map validation")
    return report


def command_route(args: argparse.Namespace) -> int:
    Path(args.report_dir).mkdir(parents=True, exist_ok=True)
    output = Path(args.report_dir).resolve() / ("route-report.yaml" if args.format == "yaml" else "route-report.md")
    cmd = [
        sys.executable,
        str(script_path("route_request.py")),
        "--knowledge-map-dir",
        str(Path(args.knowledge_map_dir).resolve()),
        "--query",
        args.query,
        "--format",
        args.format,
        "--output",
        str(output),
    ]
    if getattr(args, "changed_files_file", None):
        cmd.extend(["--changed-files-file", str(Path(args.changed_files_file).resolve())])
    if getattr(args, "diff_file", None):
        cmd.extend(["--diff-file", str(Path(args.diff_file).resolve())])
    result = run_cmd(cmd, dry_run=args.dry_run)
    require_success(result, "/doris-route")
    print(f"Route report: {output}")
    return 0


def command_pr_check(args: argparse.Namespace) -> int:
    Path(args.report_dir).mkdir(parents=True, exist_ok=True)
    validate_knowledge_map(args, strict=args.strict_validate)

    output = Path(args.report_dir).resolve() / ("pr-check-report.yaml" if args.format == "yaml" else "pr-check-report.md")
    cmd = [
        sys.executable,
        str(script_path("pr_check.py")),
        "--knowledge-map-dir",
        str(Path(args.knowledge_map_dir).resolve()),
        "--query",
        args.query,
        "--format",
        args.format,
        "--output",
        str(output),
    ]

    if args.repo_dir:
        cmd.extend(["--repo-dir", str(Path(args.repo_dir).resolve())])
        cmd.extend(["--base-ref", args.base_ref])
    if args.changed_files_file:
        cmd.extend(["--changed-files-file", str(Path(args.changed_files_file).resolve())])
    if args.diff_file:
        cmd.extend(["--diff-file", str(Path(args.diff_file).resolve())])
    if args.test_report_file:
        cmd.extend(["--test-report-file", str(Path(args.test_report_file).resolve())])
    if args.pr_description_file:
        cmd.extend(["--pr-description-file", str(Path(args.pr_description_file).resolve())])

    result = run_cmd(cmd, dry_run=args.dry_run)
    require_success(result, "/doris-pr-check")
    print(f"PR check report: {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Doris Skill command runner.")
    parser.add_argument("--print-version", action="store_true", help="Print CLI version and exit.")

    subparsers = parser.add_subparsers(dest="command")

    route = subparsers.add_parser("/doris-route", help="Route a request, issue, changed files, or diff to Doris knowledge-map context.")
    add_common_args(route)
    route.add_argument("--changed-files-file", default="", help="Optional file containing one changed path per line.")
    route.add_argument("--diff-file", default="", help="Optional git diff file.")
    route.set_defaults(func=command_route)

    pr = subparsers.add_parser("/doris-pr-check", help="Run PR readiness check for a Doris change.")
    add_common_args(pr)
    add_repo_args(pr)
    pr.add_argument("--changed-files-file", default="", help="Optional file containing one changed path per line.")
    pr.add_argument("--diff-file", default="", help="Optional git diff file.")
    pr.add_argument("--test-report-file", default="", help="Optional test report to include in readiness check.")
    pr.add_argument("--pr-description-file", default="", help="Optional PR description draft to include in readiness check.")
    pr.add_argument("--strict-validate", action="store_true", help="Fail if validation produces warnings.")
    pr.set_defaults(func=command_pr_check)

    validate = subparsers.add_parser("/doris-validate", help="Validate Doris knowledge map.")
    add_common_args(validate)
    add_repo_args(validate)
    validate.add_argument("--strict", action="store_true", help="Fail on warnings.")
    validate.set_defaults(func=lambda args: 0 if validate_knowledge_map(args, strict=args.strict) else 0)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    if not getattr(args, "command", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except CommandError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
