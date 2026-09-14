#!/usr/bin/env python3
"""Install a CirroData wheel into an isolated target and exercise its public CLI."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


VERSION = "2026-09-11-v6-jdk17-auto-detection"


def run(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True, check=False)
    if result.returncode:
        if result.stdout:
            print(result.stdout, file=sys.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(command)}")
    return result


def resolve_python(value: str, cwd: Path) -> str:
    """Resolve a Python path without mistaking a PATH command for a relative file."""
    expanded = Path(value).expanduser()
    if expanded.is_absolute():
        return str(expanded.absolute())
    has_separator = os.sep in value or bool(os.altsep and os.altsep in value)
    if not has_separator:
        executable = shutil.which(value)
        if executable is None:
            raise SystemExit(f"ERROR: Python executable was not found on PATH: {value}")
        return str(Path(executable).absolute())
    return str((cwd / expanded).absolute())


def release_smoke_environment(base: dict[str, str]) -> dict[str, str]:
    """Bind JDK 17 for smoke without mutating the caller's environment."""
    env = base.copy()
    configured = env.get("JAVA_HOME", "")
    if configured and (Path(configured).expanduser() / "bin" / "java").is_file():
        return env
    java_home_tool = Path("/usr/libexec/java_home")
    if java_home_tool.is_file():
        result = subprocess.run(
            [str(java_home_tool), "-v", "17"],
            text=True,
            capture_output=True,
            check=False,
        )
        detected = result.stdout.strip().splitlines()
        if result.returncode == 0 and detected:
            env["JAVA_HOME"] = detected[-1]
            env["PATH"] = str(Path(detected[-1]) / "bin") + os.pathsep + env.get("PATH", "")
    return env


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--print-version", action="store_true")
    args = parser.parse_args()
    if args.print_version:
        print(VERSION)
        return 0

    wheel = args.wheel.resolve()
    work_dir = args.work_dir.resolve()
    # Keep a virtualenv interpreter symlink intact; resolving it would switch
    # sys.prefix and lose the environment's installed runtime dependencies.
    python = resolve_python(args.python, Path.cwd())
    if work_dir.exists():
        if not args.force:
            raise SystemExit(f"ERROR: smoke work directory exists: {work_dir}; use --force")
        shutil.rmtree(work_dir)
    target = work_dir / "target"
    codex_skills = work_dir / "codex-skills"
    hermes_skills = work_dir / "hermes-skills"
    claude_code_skills = work_dir / "claude-code-skills"
    generic_skills = work_dir / "generic-skills"
    workspace = work_dir / "workspace"
    target.mkdir(parents=True)

    pip_env = os.environ.copy()
    pip_env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    run(
        [python, "-m", "pip", "install", "--no-index", "--no-deps", "--target", str(target), str(wheel)],
        cwd=work_dir,
        env=pip_env,
    )
    env = release_smoke_environment(os.environ.copy())
    env.pop("CIRRODATA_SKILLS_ROOT", None)
    env["PYTHONPATH"] = str(target)
    env["PATH"] = str(target / "bin") + os.pathsep + env.get("PATH", "")
    cli = [str(target / "bin" / "cirrodata-skills")]
    command_result = run(cli + ["root", "--json"], cwd=work_dir, env=env)
    command_payload = json.loads(command_result.stdout)
    installed_root = Path(command_payload["root"])
    if not installed_root.is_relative_to(target):
        raise RuntimeError(f"CLI resolved outside isolated installation: {installed_root}")
    installed_version = (installed_root / "VERSION").read_text(encoding="utf-8").strip()
    if command_payload.get("version") != installed_version:
        raise RuntimeError(
            f"CLI version {command_payload.get('version')!r} does not match installed VERSION {installed_version!r}"
        )
    run(cli + ["validate"], cwd=work_dir, env=env)
    run(
        cli + ["install-skills", "--runtime", "codex", "--target", str(codex_skills)],
        cwd=work_dir,
        env=env,
    )
    run(
        cli + ["install-skills", "--runtime", "hermes", "--target", str(hermes_skills)],
        cwd=work_dir,
        env=env,
    )
    run(
        cli + ["install-skills", "--runtime", "claude-code", "--target", str(claude_code_skills)],
        cwd=work_dir,
        env=env,
    )
    run(
        cli + ["install-skills", "--runtime", "generic", "--target", str(generic_skills)],
        cwd=work_dir,
        env=env,
    )
    run(cli + ["make", "--workspace", str(workspace), "help"], cwd=work_dir, env=env)
    run(cli + ["make", "--workspace", str(workspace), "validate-no-repo"], cwd=work_dir, env=env)

    repo = work_dir / "clean-repo"
    repo.mkdir()
    run(["git", "init", "-q", str(repo)], cwd=work_dir, env=env)
    run(["git", "-C", str(repo), "config", "user.name", "Release Smoke"], cwd=work_dir, env=env)
    run(["git", "-C", str(repo), "config", "user.email", "release-smoke@example.com"], cwd=work_dir, env=env)
    (repo / "source.cpp").write_text("int value = 1;\n", encoding="utf-8")
    run(["git", "-C", str(repo), "add", "source.cpp"], cwd=work_dir, env=env)
    run(["git", "-C", str(repo), "commit", "-qm", "base"], cwd=work_dir, env=env)
    run_id = "release-smoke-hermes-v1"
    evidence = workspace / "inputs" / run_id / "issue.md"
    evidence.parent.mkdir(parents=True)
    evidence.write_text("reviewed release smoke evidence\n", encoding="utf-8")
    run(
        cli + [
            "bootstrap", "--workspace", str(workspace), "--run-id", run_id,
            "--repo", str(repo), "--base-ref", "HEAD", "--query", "release smoke issue",
            "--evidence", str(evidence),
        ],
        cwd=work_dir,
        env=env,
    )
    run(
        cli + [
            "bootstrap-check", "--workspace", str(workspace), "--run-id", run_id,
            "--repo", str(repo), "--base-ref", "HEAD",
        ],
        cwd=work_dir,
        env=env,
    )
    run(
        cli + [
            "doctor", "--repo", str(repo), "--base-ref", "HEAD", "--agent-runtime", "all",
            "--codex-skills-root", str(codex_skills), "--hermes-skills-root", str(hermes_skills),
            "--claude-code-skills-root", str(claude_code_skills),
            "--generic-skills-root", str(generic_skills), "--json",
        ],
        cwd=work_dir,
        env=env,
    )
    status_result = run(
        cli + ["status", "--workspace", str(workspace), "--run-id", run_id, "--json"],
        cwd=work_dir,
        env=env,
    )
    status_payload = json.loads(status_result.stdout)
    if status_payload.get("authoritative_stage") != "inputs_bound" or not status_payload.get("read_only"):
        raise RuntimeError(f"installed status command returned an unexpected input state: {status_payload}")

    skill_links = sorted(path.name for path in codex_skills.iterdir() if path.is_symlink())
    if len(skill_links) != 5:
        raise RuntimeError(f"expected five installed Skill links, found: {skill_links}")
    hermes_copies = sorted(
        path.name for path in hermes_skills.iterdir() if path.is_dir() and not path.is_symlink()
    )
    if len(hermes_copies) != 5:
        raise RuntimeError(f"expected five detached Hermes Skill copies, found: {hermes_copies}")
    claude_code_copies = sorted(
        path.name for path in claude_code_skills.iterdir() if path.is_dir() and not path.is_symlink()
    )
    if len(claude_code_copies) != 5:
        raise RuntimeError(f"expected five detached Claude Code Skill copies, found: {claude_code_copies}")
    generic_copies = sorted(
        path.name for path in generic_skills.iterdir() if path.is_dir() and not path.is_symlink()
    )
    if len(generic_copies) != 5:
        raise RuntimeError(f"expected five detached generic Skill copies, found: {generic_copies}")
    import yaml

    for name in hermes_copies:
        text = (hermes_skills / name / "SKILL.md").read_text(encoding="utf-8")
        metadata = yaml.safe_load(text.split("---", 2)[1])
        required = ((metadata.get("metadata") or {}).get("hermes") or {}).get("requires_toolsets")
        if required != ["terminal", "file", "skills"]:
            raise RuntimeError(f"Hermes toolset contract missing for {name}: {required}")
    for name in generic_copies:
        marker = json.loads((generic_skills / name / ".cirrodata-install.json").read_text(encoding="utf-8"))
        if marker.get("runtime") != "generic" or marker.get("mode") != "copy":
            raise RuntimeError(f"generic installation marker is invalid for {name}: {marker}")
    if not (workspace / "runs").is_dir() or not (workspace / "repo-index").is_dir():
        raise RuntimeError("CLI did not create caller-owned runtime workspace directories")
    reports = list((workspace / "runs").glob("*/validation-report.md"))
    if not reports:
        raise RuntimeError("installed bundle did not produce a knowledge-map validation report")
    print(
        f"Installed release smoke passed: root={installed_root}, "
        f"codex_skills={len(skill_links)}, hermes_skills={len(hermes_copies)}, "
        f"claude_code_skills={len(claude_code_copies)}, "
        f"generic_skills={len(generic_copies)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
