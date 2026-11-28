"""Exercise the four active profile roots and the CLI actually found on PATH."""
import json
import os
import subprocess

from cirrodata_skills.scope_runtime_evidence import require


def validate(records):
    require(set(records) == {"codex", "hermes", "claude-code", "generic"}, "four Agent profiles required")
    for runtime, entry in records.items():
        target = entry["target"]
        require(f"into {target} (runtime={runtime}," in entry["install_stdout"], "installation target differs")
        checks = entry["checks"]
        require(set(checks) == {"ready", "version_mismatch", "missing"}, "incomplete terminal profile matrix")
        for status, row in checks.items():
            report = row["report"]
            cli = report["terminal_cli"]
            skills = report["agent_skills"][runtime]
            require(cli["status"] == status and cli["expected_version"] == "0.19.2"
                    and cli["output"] == {"ready": "cirrodata-skills 0.19.2", "version_mismatch": "cirrodata-skills 0.19.1",
                                          "missing": ""}[status]
                    and (cli["executable"] is None) == (status == "missing")
                    and skills["target"] == target and skills["cli"] == cli
                    and len(skills["installed"]) == 5 and not skills["missing"] and not skills["stale"]
                    and report["status"] == ("input_blocked" if status == "ready" else "product_installation_blocked")
                    and row["exit"] == 2, f"{runtime} terminal check did not distinguish {status}")


def check(installed, directory):
    output = directory / "agent-installation.json"
    variables = {"codex": "CODEX_HOME", "hermes": "HERMES_HOME", "claude-code": "CLAUDE_CONFIG_DIR"}
    # Temporary profile roots and synthetic executables cannot touch a real agent home.
    scratch = installed.resolve().parent / "profiles"
    scratch.mkdir()
    old = scratch / "old"
    old.mkdir()
    stub = old / "cirrodata-skills"
    stub.write_text("#!/bin/sh\necho cirrodata-skills 0.19.1\n")
    stub.chmod(0o700)
    missing = scratch / "missing"
    missing.mkdir()
    binary = installed / "bin" / "cirrodata-skills"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CIRRODATA_", "PYTHON"))}
    env.update(PYTHONPATH=str(installed), HOME=str(scratch), CIRRODATA_SKILLS_ROOT=str(installed / "share/cirrodata-skills"))
    env.update({var: str(scratch / runtime) for runtime, var in variables.items()})
    records = {}
    for runtime in [*variables, "generic"]:
        target = scratch / runtime / "skills"
        generic = runtime == "generic"
        args = ["install-skills", "--runtime", runtime] + (["--target", str(target)] if generic else [])
        result = subprocess.run([binary, *args], cwd=scratch, env=env, capture_output=True, check=True, timeout=60)
        require(len(list(target.glob("*/SKILL.md"))) == 5, f"wrong active installation for {runtime}")
        records[runtime] = {"target": str(target), "install_stdout": result.stdout.decode(), "checks": {}}
        for status, path in (("ready", binary.parent), ("version_mismatch", old), ("missing", missing)):
            args = ["doctor", "--agent-runtime", runtime, "--json"]
            if generic:
                args.extend(["--generic-skills-root", str(target)])
            result = subprocess.run([binary, *args], cwd=scratch, env={**env, "PATH": str(path)},
                                    capture_output=True, timeout=60)
            records[runtime]["checks"][status] = {"report": json.loads(result.stdout), "exit": result.returncode}
    validate(records)
    output.write_text(json.dumps(records, indent=2) + "\n")
