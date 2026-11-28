"""Read-only installation, repository, and optional runtime diagnostics."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


PROFILE_HOME_VARIABLES = {"codex": "CODEX_HOME", "hermes": "HERMES_HOME", "claude-code": "CLAUDE_CONFIG_DIR"}


def command(*args: str) -> tuple[int, str]:
    try:
        result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
        return result.returncode, result.stdout.rstrip()
    except OSError as exc:
        return 127, str(exc)


def skill_state(root: Path, target: Path, names: list[str], runtime: str, version: str) -> dict[str, Any]:
    installed: list[str] = []
    stale: list[str] = []
    missing: list[str] = []
    for name in names:
        destination = target / name
        if not destination.exists() and not destination.is_symlink():
            missing.append(name)
        elif not (destination / "SKILL.md").is_file():
            stale.append(name)
        elif destination.is_symlink() and destination.resolve() != (root / "skills" / name).resolve():
            stale.append(name)
        elif not destination.is_symlink():
            marker = destination / ".cirrodata-install.json"
            try:
                metadata = json.loads(marker.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                stale.append(name)
                continue
            if metadata.get("product_version") != version or metadata.get("runtime") != runtime:
                stale.append(name)
                continue
            installed.append(name)
        else:
            installed.append(name)
    return {
        "target": str(target),
        "status": "installed" if not missing and not stale else "incomplete",
        "installed": installed,
        "missing": missing,
        "stale": stale,
    }


def inspect_agent_cli(version: str) -> tuple[dict[str, Any], str]:
    executable = shutil.which("cirrodata-skills")
    check = {"executable": executable, "expected_version": version, "output": ""}
    if not executable:
        status = "missing"
    else:
        try:
            process = subprocess.run(
                [executable, "--version"], capture_output=True, text=True,
                errors="replace", timeout=5, check=False,
            )
            check["output"] = process.stdout.strip()
            if process.returncode:
                status = "failed"
            elif check["output"] != f"cirrodata-skills {version}":
                status = "version_mismatch"
            else:
                status = "ready"
        except (OSError, subprocess.TimeoutExpired) as exc:
            check["output"] = str(exc)
            status = "failed"
    check["status"] = status
    if status == "ready":
        return check, ""
    return check, (
        f"Agent CLI check {status}: expected cirrodata-skills {version}, "
        f"resolved {executable!r}, output {check['output']!r}. "
        "Put the matching executable directory first on the current Agent terminal PATH "
        "and run cirrodata-skills --version there."
    )


def inspect_repository(repo: Path, base_ref: str) -> tuple[dict[str, Any], list[str]]:
    blockers: list[str] = []
    if not repo.is_dir():
        return {"path": str(repo), "status": "missing"}, [f"Doris repository does not exist: {repo}"]
    inside_code, inside = command("git", "-C", str(repo), "rev-parse", "--is-inside-work-tree")
    if inside_code or inside != "true":
        return {"path": str(repo), "status": "not_git"}, [f"Doris repository is not a Git worktree: {repo}"]
    _, head = command("git", "-C", str(repo), "rev-parse", "HEAD")
    _, branch = command("git", "-C", str(repo), "branch", "--show-current")
    status_code, porcelain = command("git", "-C", str(repo), "status", "--porcelain=v1")
    base_code, base_sha = command("git", "-C", str(repo), "rev-parse", "--verify", f"{base_ref}^{{commit}}")
    dirty_paths = [line[3:] if len(line) > 3 else line for line in porcelain.splitlines() if line]
    if status_code:
        blockers.append("Doris worktree status could not be read")
    if base_code:
        blockers.append(f"BASE_REF cannot be resolved: {base_ref}")
    if dirty_paths:
        blockers.append("Doris worktree is dirty: " + ", ".join(dirty_paths))
    if not base_code and head != base_sha:
        blockers.append(f"Doris HEAD does not equal BASE_REF: head={head}, base={base_sha}")
    return {
        "path": str(repo),
        "status": "ready" if not blockers else "blocked",
        "branch": branch,
        "head": head,
        "base_ref": base_ref,
        "base_sha": base_sha if not base_code else "",
        "dirty": bool(dirty_paths),
        "dirty_paths": dirty_paths,
    }, blockers


def inspect_runtime(repo: Path | None, runtime_root: Path | None, regression_jar: Path | None) -> tuple[dict[str, Any], list[str]]:
    blockers: list[str] = []
    java = shutil.which("java") or ""
    java_code, java_output = command(java, "-version") if java else (127, "java not found")
    match = re.search(r'version "(\d+)', java_output)
    java_major = int(match.group(1)) if match else None
    java_home = os.environ.get("JAVA_HOME", "").strip()
    java_home_executable = Path(java_home) / "bin/java" if java_home else None
    java_home_code, java_home_output = (
        command(str(java_home_executable), "-version")
        if java_home_executable is not None
        else (127, "JAVA_HOME is not set")
    )
    java_home_match = re.search(r'version "(\d+)', java_home_output)
    java_home_major = int(java_home_match.group(1)) if java_home_match else None

    checks: dict[str, Any] = {
        "jdk": {
            "status": (
                "ready"
                if java_code == 0 and java_major == 17 and java_home_code == 0 and java_home_major == 17
                else ("missing" if java_code else "incompatible")
            ),
            "executable": java,
            "major": java_major,
            "java_home": java_home,
            "java_home_executable": str(java_home_executable) if java_home_executable is not None else "",
            "java_home_major": java_home_major,
        },
    }
    if java_code != 0 or java_major != 17:
        blockers.append(f"JDK 17 is required for Doris validation; detected major={java_major}")
    if not java_home:
        blockers.append("JAVA_HOME must explicitly select JDK 17 so Doris builds do not choose another installed JDK")
    elif java_home_code != 0 or java_home_major != 17:
        blockers.append(f"JAVA_HOME must select JDK 17; detected major={java_home_major} at {java_home}")
    if runtime_root is not None:
        fe = runtime_root / "fe/lib/doris-fe.jar"
        be = runtime_root / "be/lib/doris_be"
        checks["runtime_root"] = str(runtime_root)
        checks["fe"] = {"path": str(fe), "exists": fe.is_file()}
        checks["be"] = {"path": str(be), "exists": be.is_file()}
        if not fe.is_file():
            blockers.append(f"deployed FE artifact is missing: {fe}")
        if not be.is_file():
            blockers.append(f"deployed BE artifact is missing: {be}")
    if regression_jar is not None:
        checks["regression_jar"] = {"path": str(regression_jar), "exists": regression_jar.is_file()}
        if not regression_jar.is_file():
            blockers.append(f"regression framework jar is missing: {regression_jar}")
    elif repo is not None:
        matches = sorted((repo / "output/regression-test/lib").glob("regression-test-*.jar"))
        checks["regression_jar"] = {
            "path": str(matches[0]) if matches else "",
            "exists": bool(matches),
            "required": False,
        }
    return checks, blockers


def build_report(
    *,
    root: Path,
    version: str,
    skill_names: list[str],
    install_profiles: dict[str, tuple[Path, str]],
    agent_runtime: str,
    repo: Path | None,
    base_ref: str,
    runtime_root: Path | None,
    regression_jar: Path | None,
) -> dict[str, Any]:
    product_blockers: list[str] = []
    input_blockers: list[str] = []
    environment_blockers: list[str] = []
    dependencies = {
        "python": {"version": ".".join(map(str, sys.version_info[:3])), "supported": sys.version_info >= (3, 10)},
        "PyYAML": {"installed": importlib.util.find_spec("yaml") is not None},
    }
    if not dependencies["python"]["supported"]:
        product_blockers.append("Python 3.10 or newer is required")
    if not dependencies["PyYAML"]["installed"]:
        product_blockers.append("PyYAML is not installed")

    skills = {
        name: skill_state(root, target.expanduser().resolve(), skill_names, name, version)
        for name, (target, _mode) in install_profiles.items()
    }
    if agent_runtime == "auto":
        selected = [name for name, variable in PROFILE_HOME_VARIABLES.items()
                    if name in skills and os.environ.get(variable, "").strip()]
        if not selected:
            selected = list(skills)
    else:
        selected = list(skills) if agent_runtime == "all" else [agent_runtime]

    cli, cli_blocker = inspect_agent_cli(version)
    if cli_blocker:
        product_blockers.append(cli_blocker)
    for name in selected:
        skills[name]["cli"] = cli
        if cli_blocker and skills[name]["status"] == "installed":
            skills[name]["status"] = "cli_blocked"
    incomplete = [name for name in selected if skills[name]["status"] == "incomplete"]
    if incomplete and (agent_runtime != "auto" or len(incomplete) == len(selected)):
        product_blockers.append("Agent Skills are incomplete for: " + ", ".join(incomplete))
    if not selected:
        product_blockers.append("CirroData Skills are not installed for any configured Agent runtime")

    repository: dict[str, Any] = {"status": "not_requested"}
    if repo is None:
        input_blockers.append("Doris repository was not provided; pass --repo")
    else:
        repository, repo_errors = inspect_repository(repo, base_ref)
        input_blockers.extend(repo_errors)
    runtime, runtime_errors = inspect_runtime(repo, runtime_root, regression_jar)
    environment_blockers.extend(runtime_errors)

    if product_blockers:
        status = "product_installation_blocked"
    elif input_blockers:
        status = "input_blocked"
    elif environment_blockers:
        status = "environment_blocked"
    else:
        status = "ready"
    return {
        "schema_version": "cirrodata.doctor-output/v1",
        "status": status,
        "control_plane": {"root": str(root), "version": version},
        "dependencies": dependencies,
        "agent_skills": skills,
        "terminal_cli": cli,
        "repository": repository,
        "runtime": runtime,
        "blockers": {
            "product_installation": product_blockers,
            "input": input_blockers,
            "environment": environment_blockers,
        },
        "read_only": True,
    }
