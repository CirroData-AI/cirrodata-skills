"""Run two installed products on a synthetic single-commit checkout in offline containers."""

import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

from cirrodata_skills.prospective_journal import (
    ARMS, BASELINE, Evidence, LIMITS, cli_args, digest, installation_digest, now, require, seal, snapshot,
    validate_contract, validate_identity, validate_report, wheel_payload_digest,
)
from evaluation import linked_fix_isolation as isolation
from scripts.build_repo_index import build_index

DEPENDENCIES = ("PyYAML", "jsonschema", "referencing", "attrs", "rpds-py", "jsonschema-specifications")
IMAGE = "langgenius/dify-agent-local-sandbox:1.19.0"
DEPENDENCY_IMAGE = "langgenius/dify-api:1.19.0"
WORKER_PYTHON = "/usr/local/bin/python3"
DEPENDENCY_PYTHON = "/app/api/.venv/bin/python3"
QUERY = "Investigate why the synthetic counter returns two instead of one."
INPUT = json.dumps({"schema_version": "cirrodata.localization-input/v1", "case_id": "synthetic-counter",
    "description": "The synthetic_counter scalar function returns two instead of one.",
    "reproduction": {"sql": "SELECT synthetic_counter();", "actual": "2", "expected": "1"},
    "source_policy": {"labels_available": False, "historical_patch_available": False}},
    sort_keys=True).encode() + b"\n"
FLAGS = ("--rm", "--pull", "never", "--network", "none", "--read-only",
         "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
         "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,mode=1777,size=16777216")


def stage_dependencies(path):
    for name in DEPENDENCIES:
        distribution = metadata.distribution(name)
        for entry in distribution.files:
            if ".." not in entry.parts and "__pycache__" not in entry.parts:
                target = path / entry
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(entry.locate(), target)
    return 0


def product(wheel, manifest, tree):
    info = json.loads(manifest.read_bytes())
    identity = {"commit": info["source_commit"], "tree": tree, "version": info["product_version"],
                "wheel_sha256": digest(wheel.read_bytes()), "manifest_sha256": digest(manifest.read_bytes())}
    validate_identity(identity)
    require(info["source_dirty"] is False and any(row["sha256"] == identity["wheel_sha256"]
                for row in info["artifacts"]), "wheel and clean manifest differ")
    return identity


def mount(path, *, writable=False):
    return f"type=bind,source={path},target={path}" + ("" if writable else ",readonly")


def image_id(name):
    result = subprocess.run(["docker", "image", "inspect", name], capture_output=True, check=True, timeout=20)
    image = json.loads(result.stdout)[0]
    require(image["Os"] == "linux" and image["Id"].startswith("sha256:"), "local Linux image required")
    return {"id": image["Id"], "architecture": image["Architecture"], "os": image["Os"], "name": name}


def launch(image, entry, *, readonly=(), writable=(), env=None, cwd=None, uid=None, gid=None):
    args = ["docker", "run", *FLAGS, "--user", f"{os.getuid() if uid is None else uid}:{os.getgid() if gid is None else gid}"]
    args.extend(("--env", "HOME=/tmp", "--env", "TZ=UTC", "--env", "PYTHONDONTWRITEBYTECODE=1",
                 "--env", "PYTHONNOUSERSITE=1", "--env", "GIT_OPTIONAL_LOCKS=0"))
    for path in writable:
        args.extend(("--mount", mount(path, writable=True)))
    for path in readonly:
        args.extend(("--mount", mount(path)))
    for k, v in sorted((env or {}).items()):
        args.extend(("--env", f"{k}={v}"))
    return [*args, "--workdir", str(cwd or "/tmp"), "--entrypoint", entry, image["id"]]


def run(evidence, directory, name, argv, *, check=True):
    opened = now()
    proc = subprocess.run(argv, capture_output=True, timeout=180)
    paths = {}
    for field in ("stdout", "stderr"):
        path = directory / f"{name}.{field}"
        seal(path, getattr(proc, field))
        paths[field] = evidence.reference(path)
    receipt = directory / f"{name}.json"
    seal(receipt, {"argv": argv, "exit_status": proc.returncode, "started_at": opened, "finished_at": now(), **paths})
    if check:
        require(proc.returncode == 0, f"{name} exited {proc.returncode}; see {receipt}")
    return proc, evidence.reference(receipt)


def sample(work):
    original = work / "authoring"
    original.mkdir()
    isolation.git(original, "init", "-q")
    folder = original / "src"
    folder.mkdir()
    program = folder / "value.cpp"
    tests = original / "tests"
    tests.mkdir()
    (tests / "value_test.cpp").write_text("void test_counter() { /* synthetic one */ }\n")
    commits = []
    for name, value in (("previous", 1), ("frozen", 2), ("later", 1)):
        program.write_text(f"int synthetic_counter() {{ return {value}; }} // {name}\n")
        isolation.git(original, "add", ".")
        isolation.git(original, "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid",
                      "commit", "-qm", name)
        commits.append(isolation.git(original, "rev-parse", "HEAD").stdout.decode().strip())
    parent, commit, later = commits
    source = work / "source"
    tree = isolation.export_shallow(original, commit, source)
    index = work / "index"
    build_index(source, index, 512, False, (), True)
    bound = {**snapshot(source, index), "query": QUERY, "input_sha256": digest(INPUT)}
    return source, index, bound, parent, later


def write_original(evidence, path, raw):
    seal(path, raw)
    return evidence.reference(path)


def probe(args):
    work = args.work.resolve()
    work.mkdir(parents=True)
    evidence = Evidence(work)
    image, deps_image = image_id(args.image), image_id(args.dependency_image)
    source, index, bound, parent, later = sample(work)
    helper = work / "runner"
    helper.mkdir()
    shutil.copy2(isolation.__file__, helper / "isolation.py")
    # The staging entry remains stdlib-only even under the cached dependency image.
    prepare_script = helper / "stage.py"
    prefix = "from pathlib import Path\nfrom importlib import metadata\nimport shutil\nimport sys\n"
    import inspect
    prepare_script.write_text(prefix + f"DEPENDENCIES = {DEPENDENCIES!r}\n" +
                              inspect.getsource(stage_dependencies) + "\nraise SystemExit(stage_dependencies(Path(sys.argv[1])))\n")
    deps = work / "dependencies"
    deps.mkdir()
    dep_args = launch(deps_image, DEPENDENCY_PYTHON, readonly=[helper], writable=[deps])
    _, dep_receipt = run(evidence, work, "stage-dependencies", [*dep_args, str(prepare_script), str(deps)])
    deps_digest = installation_digest(deps)
    own = {arm: work / arm / "own" for arm in ARMS}
    for dest in own.values():
        dest.mkdir(parents=True)
        (dest / "canary").write_text("private to this arm\n")
    secrets = {}
    for name in ("host", "private"):
        path = work / f"{name}-canary"
        path.write_text(f"synthetic {name} canary\n")
        secrets[name] = str(path)
    output = {}
    with socket.socket() as peer:
        peer.bind(("127.0.0.1", 0))
        peer.listen()
        for arm in ARMS:
            base = own[arm].parent
            result = base / "receipts"
            result.mkdir()
            wheel, manifest, tree = [getattr(args, arm + "_" + field) for field in ("wheel", "manifest", "tree")]
            identity = product(wheel, manifest, tree)
            if arm == "baseline":
                require(all(identity[k] == value for k, value in BASELINE.items()), "historical control wheel differs")
            tool = base / "installed"
            tool.mkdir()
            install = launch(image, WORKER_PYTHON, readonly=[wheel], writable=[tool])
            _, installed = run(evidence, result, "install", [*install, "-m", "pip", "install", "--no-index", "--no-deps",
                               "--disable-pip-version-check", "--no-compile", "--target", str(tool), str(wheel)])
            tool_hash = wheel_payload_digest(wheel)
            require(wheel_payload_digest(wheel, tool) == tool_hash, "installed tool differs from the archived wheel")
            workspace = own[arm] / "workspace"
            run_id = "first-" + arm
            staged = workspace / "inputs" / run_id / "issue.json"
            input_ref = write_original(evidence, staged, INPUT)
            other = own[next(key for key in ARMS if key != arm)] / "canary"
            readonly = [source, index, staged, tool, deps, helper / "isolation.py"]
            argv = launch(image, WORKER_PYTHON, readonly=readonly, writable=[own[arm]], cwd=own[arm],
                          env={"PYTHONPATH": f"{tool}:{deps}"})
            policy = write_original(evidence, result / "policy.json", {"image": image,
                "network": "none", "readonly": list(map(str, readonly)), "writable": [str(own[arm])], "launcher": argv,
                "source": str(source), "index": str(index), "input": str(staged), "tool": str(tool),
                "dependencies": str(deps), "snapshot": bound, "uid": os.getuid(), "gid": os.getgid()})
            plan = {"source": str(source), "index": str(index), "tool": str(tool), "input": str(staged),
                    "output": str(own[arm]), "other_arm": str(other), **secrets,
                    "commit": bound["doris_commit"], "tree": bound["doris_tree"], "parent": parent, "later": later,
                    "port": peer.getsockname()[1], "host_pid": os.getpid(),
                    "source_sha256": digest((source / "src/value.cpp").read_bytes()),
                    "cli_sha256": digest((tool / "cirrodata_skills/cli.py").read_bytes()),
                    "input_sha256": bound["input_sha256"], "index_sha256": bound["index_sha256"]}
            proc, canary = run(evidence, result, "boundary",
                [*argv, str(helper / "isolation.py"), "_docker_child", json.dumps(plan, sort_keys=True)])
            checks = json.loads(proc.stdout)
            entry = cli_args()[1:]
            proc, root = run(evidence, result, "root", [*argv, *entry, "root", "--json"])
            discovered = json.loads(proc.stdout)
            require(discovered["version"] == identity["version"] and Path(discovered["root"]).is_relative_to(tool),
                    "offline product entry resolved a different checkout")
            common = ["--workspace", str(workspace), "--run-id", run_id]
            _, bootstrap = run(evidence, result, "bootstrap", [*argv, *entry, "bootstrap", *common,
                               "--repo", str(source), "--base-ref", bound["doris_commit"],
                               "--query", QUERY, "--evidence", str(staged)])
            contract = workspace / "runs" / run_id / "repair-cycle-input.json"
            raw = contract.read_bytes()
            validate_contract(json.loads(raw), bound, INPUT, run_id)
            proc, investigation = run(evidence, result, "investigate", [*argv, *entry, "replay", "investigate-v2",
                *common, "--index-dir", str(index), "--max-files", str(LIMITS["max_files"]),
                "--max-terms", str(LIMITS["max_terms"])])
            report = json.loads(proc.stdout)
            budget = validate_report(report, bound, run_id, digest(raw))
            require(budget["inspected_files"] > 0, "investigation did not inspect any real-format indexed source")
            output[arm] = {"status": "passed", "exit": 0, "checks": checks, "identity": identity, "policy": policy,
                "policy_sha256": policy["sha256"], "input": input_ref, "contract": evidence.reference(contract),
                "wheel_payload_sha256": tool_hash, "installation_sha256": installation_digest(tool),
                "commands": {"install": installed, "boundary": canary, "root": root, "bootstrap": bootstrap,
                             "investigate": investigation}, "budget": budget}
    current = snapshot(source, index)
    require(current == {k: bound[k] for k in current}, "frozen source or index drifted")
    result = {"format": "cirrodata.linked-fix-isolation-probe/v2", "status": "passed", "platform": "docker-offline",
              "fixture_only": True, "actual": True, "arms": output, "dependencies": dep_receipt,
              "dependencies_sha256": deps_digest, "snapshot": bound, "image": image, "dependency_image": deps_image}
    seal(work / "probe.json", result)
    print(json.dumps(result, sort_keys=True))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--image", default=IMAGE)
    parser.add_argument("--dependency-image", default=DEPENDENCY_IMAGE)
    for arm in ARMS:
        for field in ("wheel", "manifest"):
            parser.add_argument(f"--{arm}-{field}", required=True, type=lambda value: Path(value).resolve(strict=True))
        parser.add_argument(f"--{arm}-tree", required=True)
    args = parser.parse_args()
    try:
        return probe(args)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc), "scope": "synthetic"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
