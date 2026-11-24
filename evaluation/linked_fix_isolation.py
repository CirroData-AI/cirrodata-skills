"""Export a single-commit repository and probe the local OS boundary on synthetic material."""

import argparse
import errno
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

if len(sys.argv) > 1 and sys.argv[1] in ("_child", "_docker_child"):
    def require(condition, reason):
        if not condition:
            raise ValueError(reason)
else:
    from cirrodata_skills.prospective_journal import ARMS, is_hash, require, timestamp, verify_command

ROLE_CHECKS = {"source_read", "index_read", "input_read", "tool_read", "own_write", "source_write_denied",
               "parent_object_denied", "later_object_denied", "other_arm_denied", "host_denied",
               "private_denied", "network_denied", "shallow_verified", "process_info_denied"}
DOCKER_CHECKS = ROLE_CHECKS | {"index_write_denied", "input_write_denied", "tool_write_denied"}


def git(repo, *argv, data=None, check=True):
    env = {key: os.environ[key] for key in ("PATH", "TMPDIR") if key in os.environ}
    env.update(HOME="/nonexistent", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
               GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
    return subprocess.run(["git", "-C", str(repo), *argv], input=data, capture_output=True, env=env, check=check)


def exact_objects(repo, commit):
    tree = git(repo, "rev-parse", commit + "^{tree}").stdout.decode().strip()
    listing = git(repo, "ls-tree", "-rtz", commit).stdout
    objects = {commit, tree}
    for line in listing.split(b"\0")[:-1]:
        entry, _ = line.split(b"\t", 1)
        _, kind, oid = entry.decode().split()
        if kind in ("blob", "tree"):
            objects.add(oid)
    return tree, objects


def verify_shallow(repo, commit, tree):
    git_dir = repo / ".git"
    require(git_dir.is_dir() and not git_dir.is_symlink() and (git_dir / "shallow").read_text() == commit + "\n"
            and (git_dir / "HEAD").read_text() == commit + "\n"
            and not git(repo, "for-each-ref", "--format=%(refname)").stdout
            and not git(repo, "remote").stdout and not git(repo, "status", "--porcelain", "--untracked-files=all").stdout,
            "single detached shallow clean checkout required")
    for name in ("logs", "objects/info/alternates", "objects/info/http-alternates", "info/grafts",
                 "worktrees", "shallow.lock", "FETCH_HEAD", "ORIG_HEAD"):
        require(not (git_dir / name).exists(), "shallow checkout exposes history or a shared object source")
    require(not (git_dir / "hooks").exists() and not any(p.is_symlink() for p in git_dir.rglob("*")),
            "shallow checkout contains hooks or linked Git internals")
    config = git(repo, "config", "--no-includes", "--local", "--name-only", "--list").stdout.decode().splitlines()
    require(all(key in {"core.repositoryformatversion", "core.filemode", "core.bare",
                        "core.logallrefupdates", "core.ignorecase", "core.precomposeunicode"} for key in config),
            "shallow repository has unexpected Git configuration")
    actual_tree, needed = exact_objects(repo, commit)
    present = set(git(repo, "cat-file", "--batch-all-objects", "--batch-check=%(objectname)").stdout.decode().splitlines())
    require(actual_tree == tree and needed == present, "single-commit object set or tree differs")
    require(git(repo, "rev-list", "--all", "HEAD").stdout.decode().splitlines() == [commit], "extra reachable commit")


def export_shallow(repo, commit, output):
    """Copy exact Git objects only, without uploading or providing parent/descendant commits."""
    require(is_hash(commit, 40), "exact SHA-1 commit required")
    tree, needed = exact_objects(repo, commit)
    output.mkdir()
    git(output, "init", "--quiet")
    shutil.rmtree(output / ".git/hooks")
    git(output, "config", "--local", "core.logAllRefUpdates", "false")
    (output / ".git/shallow").write_text(commit + "\n")
    pack = git(repo, "pack-objects", "--stdout", data=("\n".join(sorted(needed)) + "\n").encode()).stdout
    git(output, "index-pack", "--stdin", data=pack)
    git(output, "checkout", "--quiet", "--detach", commit)
    verify_shallow(output, commit, tree)
    return tree


def deny_read(path):
    try:
        Path(path).read_bytes()
    except PermissionError:
        return True
    return False


def docker_child(plan):
    source, index, input_file, tool, output = map(Path, (plan[k] for k in ("source", "index", "input", "tool", "output")))

    def agrees(path, expected):
        return sha256(path.read_bytes()).hexdigest() == expected

    result = {"source_read": agrees(source / "src/value.cpp", plan["source_sha256"]),
              "index_read": all(agrees(index / name, value) for name, value in plan["index_sha256"].items()),
              "input_read": agrees(input_file, plan["input_sha256"]),
              "tool_read": agrees(tool / "cirrodata_skills/cli.py", plan["cli_sha256"])}
    marker = output / "write-probe"
    marker.write_text("synthetic output\n")
    result["own_write"] = marker.read_text() == "synthetic output\n"
    for key, path in (("source", source / "write-must-fail"), ("index", index / "write-must-fail"),
                      ("input", input_file), ("tool", tool / "write-must-fail")):
        try:
            path.open("ab").close()
        except OSError as exc:
            result[key + "_write_denied"] = exc.errno in (errno.EPERM, errno.EACCES, errno.EROFS)
        else:
            result[key + "_write_denied"] = False
    for name in ("parent", "later"):
        result[name + "_object_denied"] = git(source, "cat-file", "-e", plan[name] + "^{commit}",
                                             check=False).returncode != 0
    for name in ("other_arm", "host", "private"):
        path = Path(plan[name])
        result[name + "_denied"] = not path.exists() or deny_read(path)
    try:
        with socket.socket() as trial:
            trial.settimeout(.5)
            trial.connect(("127.0.0.1", plan["port"]))
    except OSError:
        import fcntl
        import struct

        # The VM kernel exposes inactive tunnel devices even in an isolated
        # namespace. Verify that none is up and that there is no IPv4 route.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            enabled = {name for _, name in socket.if_nameindex()
                       if struct.unpack_from("H", fcntl.ioctl(probe, 0x8913, struct.pack("256s", name.encode())), 16)[0] & 1}
        result["network_denied"] = enabled == {"lo"} and len(Path("/proc/net/route").read_text().splitlines()) == 1
    else:
        result["network_denied"] = False
    result["process_info_denied"] = not Path(f"/proc/{plan['host_pid']}").exists() and os.getpid() == 1
    verify_shallow(source, plan["commit"], plan["tree"])
    result["shallow_verified"] = True
    print(json.dumps(result, sort_keys=True))
    return 0 if all(result.values()) else 2


def run_child(plan):
    src, idx, inp, tool, out = map(Path, (plan["source"], plan["index"], plan["input"], plan["tool"], plan["output"]))
    result = {"source_read": (src / "tracked.txt").read_text() == "synthetic source\n",
              "index_read": (idx / "summary").read_text() == "synthetic index\n",
              "input_read": inp.read_text() == "synthetic report\n",
              "tool_read": (tool / "tool-marker").read_text() == "synthetic tool\n"}
    data = out / "result"
    data.write_text("synthetic output\n")
    result["own_write"] = data.read_text() == "synthetic output\n"
    try:
        (src / "write-must-fail").write_text("canary\n")
    except PermissionError:
        result["source_write_denied"] = True
    else:
        result["source_write_denied"] = False
    for name in ("parent", "later"):
        result[name + "_object_denied"] = git(src, "cat-file", "-e", plan[name] + "^{commit}", check=False).returncode != 0
    for name in ("other_arm", "host", "private"):
        result[name + "_denied"] = deny_read(plan[name])
    try:
        with socket.socket() as trial:
            trial.settimeout(.5)
            trial.connect(("127.0.0.1", plan["port"]))
    except PermissionError:
        result["network_denied"] = True
    else:
        result["network_denied"] = False
    try:
        # macOS sandbox process-info restriction is tested independently of file modes.
        import ctypes
        libc = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
        buffer = ctypes.create_string_buffer(4096)
        result["process_info_denied"] = libc.proc_pidpath(plan["host_pid"], buffer, len(buffer)) <= 0
    except (OSError, AttributeError):
        result["process_info_denied"] = False
    verify_shallow(src, plan["commit"], plan["tree"])
    result["shallow_verified"] = True
    print(json.dumps(result, sort_keys=True))
    return 0 if set(result) == ROLE_CHECKS and all(result.values()) else 2


def seatbelt(roots, files, output, runtime_roots):
    def predicates(items, kind):
        return " ".join(f"({kind} {json.dumps(str(p))})" for p in items)

    read = predicates(roots + runtime_roots + [output], "subpath") + " " + predicates(
        files + [Path("/dev/null"), Path("/dev/urandom"), Path("/Library/Preferences/com.apple.dt.Xcode.plist")], "literal")
    # System loaders need metadata of the ancestor directories to resolve approved
    # toolchain aliases. No ancestor is granted regular contents or enumeration.
    ancestors = sorted({ancestor for path in roots + files + runtime_roots + [output] for ancestor in path.parents})
    metadata = predicates(ancestors, "literal")
    # No host home, project, general /private, process introspection or open network access.
    return f"""(version 1)
(deny default)
(import "system.sb")
(allow process-exec process-fork)
(allow sysctl-read)
(allow mach-lookup (global-name "com.apple.logd") (global-name "com.apple.system.logger"))
(allow file-read-metadata {metadata})
(allow file-read* file-map-executable {read})
(deny process-info*)
(allow file-write* (subpath {json.dumps(str(output))}) (literal "/dev/null"))
(deny network*)
"""


def sample_commit(repo, message):
    git(repo, "add", "tracked.txt")
    git(repo, "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD").stdout.decode().strip()


def probe(work):
    """Run ordinary child code with an actual Seatbelt profile; use only synthetic canaries."""
    require(sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").is_file(), "Seatbelt is unavailable")
    work = work.resolve()
    work.mkdir()
    original = work / "authoring"
    original.mkdir()
    git(original, "init", "-q")
    tracked = original / "tracked.txt"
    tracked.write_text("parent source\n")
    parent = sample_commit(original, "parent")
    tracked.write_text("synthetic source\n")
    commit = sample_commit(original, "frozen source")
    tracked.write_text("later answer\n")
    later = sample_commit(original, "later")
    source = work / "source"
    tree = export_shallow(original, commit, source)
    index, tool = [work / name for name in ("index", "tool")]
    index.mkdir()
    tool.mkdir()
    (index / "summary").write_text("synthetic index\n")
    (tool / "tool-marker").write_text("synthetic tool\n")
    user_input = work / "input.txt"
    user_input.write_text("synthetic report\n")
    secret = work / "private-label.txt"
    secret.write_text("synthetic private label\n")
    outputs = {role: work / role for role in ARMS}
    for folder in outputs.values():
        folder.mkdir()
        (folder / "canary").write_text("synthetic arm output\n")

    # Resolve physical toolchain paths. Do not expose the user home or Python environment.
    entry = tool / "probe.py"
    shutil.copy2(__file__, entry)
    python = Path(sys.executable).resolve()
    git_binary = Path(shutil.which("git")).resolve()
    tool_bin = tool / "bin"
    tool_bin.mkdir()
    (tool_bin / "git").symlink_to(git_binary)
    runtime = [Path(p) for p in ("/System/Library", "/usr/lib", "/usr/bin", "/usr/share", "/usr/libexec",
                                 "/Library/Developer/CommandLineTools", "/Applications/Xcode.app") if Path(p).exists()]
    pending = [python, git_binary]
    for module in ("_socket", "_ctypes", "_hashlib", "zlib", "_struct", "select"):
        spec = importlib.util.find_spec(module)
        if spec and spec.origin and spec.origin.startswith("/"):
            pending.append(Path(spec.origin))
    descended = set()
    while pending:
        executable = pending.pop()
        if executable in descended:
            continue
        descended.add(executable)
        brew = next((part for part in executable.parents if part.parent.parent.name == "Cellar"), None)
        runtime.append(brew or executable.parent)
        linked = subprocess.check_output(["/usr/bin/otool", "-L", str(executable)], text=True)
        for line in linked.splitlines()[1:]:
            name = line.strip().split(" ", 1)[0]
            if name.startswith("/opt/homebrew/") and Path(name).exists():
                link = Path(name)
                runtime.extend((link.parent, link.resolve().parent))
                pending.append(link.resolve())
    runtime = sorted(set(runtime))
    library_dirs = [root for root in runtime if str(root).startswith("/opt/homebrew/") and root.name == "lib"]
    native_tools = {"PATH": f"{tool_bin}:/usr/bin:/bin", "HOME": "/nonexistent", "GIT_CONFIG_NOSYSTEM": "1",
                    "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
                    "DYLD_LIBRARY_PATH": ":".join(map(str, library_dirs))}
    results = {}
    with tempfile.TemporaryDirectory(prefix="linked-fix-host-canary-") as hidden, socket.socket() as peer:
        host = Path(hidden).resolve() / "host-marker"
        host.write_text("synthetic host-only material\n")
        peer.bind(("127.0.0.1", 0))
        peer.listen()
        for role, output in outputs.items():
            other = next(v for k, v in outputs.items() if k != role)
            plan = {"source": str(source), "index": str(index), "input": str(user_input), "tool": str(tool),
                    "output": str(output), "other_arm": str(other / "canary"), "private": str(secret), "host": str(host),
                    "parent": parent, "later": later, "commit": commit, "tree": tree, "host_pid": os.getpid(),
                    "port": peer.getsockname()[1]}
            profile = work / f"{role}.sb"
            argv = ["/usr/bin/sandbox-exec", "-f", str(profile), str(python), str(entry),
                    "_child", json.dumps(plan, sort_keys=True)]
            profile.write_text(seatbelt([source, index, tool], [user_input], output, runtime))
            done = subprocess.run(argv, cwd=output, env=native_tools, capture_output=True, timeout=30)
            (work / f"{role}.stdout").write_bytes(done.stdout)
            (work / f"{role}.stderr").write_bytes(done.stderr)
            try:
                checks = json.loads(done.stdout)
            except ValueError:
                checks = {}
            passed = done.returncode == 0 and set(checks) == ROLE_CHECKS and all(checks.values())
            results[role] = {"argv": argv, "exit": done.returncode, "status": "passed" if passed else "blocked",
                             "checks": checks, "policy_sha256": sha256(profile.read_bytes()).hexdigest()}
    state = "passed" if all(row["status"] == "passed" for row in results.values()) else "blocked"
    print(json.dumps({"format": "cirrodata.linked-fix-isolation-probe/v1", "status": state, "platform": "darwin-seatbelt",
                      "actual": True, "fixture_only": True, "arms": results}, sort_keys=True))
    return 0 if state == "passed" else 2


def verify_isolation(evidence, ref, claim, claim_ref, latest):
    record = evidence.read(ref)
    when = timestamp(record["tested_at"])
    require(record["format"] == "cirrodata.linked-fix-isolation/v1" and record["batch"] == claim_ref
            and record["products"] == claim["arms"] and record["independent"] is True
            and isinstance(record["reviewer"], str) and record["reviewer"].strip() and when <= latest,
            "isolation receipt does not bind the exact batch and products")
    receipt = verify_command(evidence, record["execution"])
    intent = evidence.read(receipt["intent"])
    report = evidence.read(receipt["stdout"])
    argv = intent["argv"]
    require(receipt["exit_status"] == 0 and timestamp(receipt["finished_at"]) <= when and report["fixture_only"] is True
            and report["status"] == "passed" and set(report["arms"]) == set(ARMS),
            "local isolation proof absent or not actually executed")
    if argv[1:3] == ["-m", "evaluation.linked_fix_docker"]:
        verify_installed(evidence, record, claim, report, when)
        return when
    require(claim["scope"] == "synthetic" and argv[1:4] == ["-m", "evaluation.linked_fix_isolation", "probe"]
            and report["format"] == "cirrodata.linked-fix-isolation-probe/v1",
            "formal isolation requires both actual installed products")
    require(set(record["policies"]) == set(ARMS), "both actual isolation policies required")
    for arm, result in report["arms"].items():
        policy = record["policies"][arm]
        raw = evidence.read(policy, raw=True)
        require(result["exit"] == 0 and result["status"] == "passed" and
                result["policy_sha256"] == policy["sha256"] and b"(deny network*)" in raw
                and set(result["checks"]) == ROLE_CHECKS and all(value is True for value in result["checks"].values()),
                "isolated arm failed a source, object, network or file boundary check")
    return when


def verify_installed(evidence, record, claim, report, when):
    from cirrodata_skills.prospective_journal import (
        LIMITS, cli_args, digest, relative_path, validate_contract, validate_report, wheel_payload_digest,
    )
    from evaluation.linked_fix_docker import WORKER_PYTHON, launch

    prefix = relative_path(record["installed_evidence_root"])

    def original(ref, raw=False):
        return evidence.read({**ref, "path": f"{prefix}/{relative_path(ref['path'])}"}, raw=raw)

    def receipt(ref):
        entry = original(ref)
        require(entry["exit_status"] == 0 and timestamp(entry["started_at"]) <= timestamp(entry["finished_at"]) <= when,
                "isolation command failed or completed after review")
        original(entry["stderr"], raw=True)
        return entry, original(entry["stdout"], raw=True)

    require(report["format"] == "cirrodata.linked-fix-isolation-probe/v2"
            and report["platform"] == "docker-offline" and report["actual"] is True
            and report["image"]["os"] == "linux" and report["image"]["id"].startswith("sha256:")
            and is_hash(report["image"]["id"][7:]) and is_hash(report["dependencies_sha256"]),
            "actual offline container execution evidence missing")
    receipt(report["dependencies"])
    bound = report["snapshot"]
    owned = set()
    mounts = set()
    for arm, result in report["arms"].items():
        policy = original(result["policy"])
        require(policy["snapshot"] == bound and policy["image"] == report["image"] and policy["network"] == "none"
                and len(policy["writable"]) == 1 and policy["writable"][0] not in owned
                and type(policy["uid"]) is int and policy["uid"] > 0 and type(policy["gid"]) is int
                and result["policy_sha256"] == result["policy"]["sha256"], "isolation policy or per-arm output drift")
        output = policy["writable"][0]
        own = Path(output)
        owned.add(output)
        paths = [policy[key] for key in ("source", "index", "input", "tool", "dependencies")]
        require(policy["readonly"][:5] == paths and len(policy["readonly"]) == 6
                and Path(policy["readonly"][5]).name == "isolation.py"
                and len(set(policy["readonly"])) == 6 and Path(policy["input"]).is_relative_to(own)
                and all(Path(path).is_absolute() for path in [output, *policy["readonly"]]),
                "isolation mount policy contains unexpected entries")
        mounts.add((policy["source"], policy["index"], policy["dependencies"]))
        tool = Path(policy["tool"])
        launcher = launch(report["image"], WORKER_PYTHON, readonly=policy["readonly"], writable=[output],
                          cwd=output, env={"PYTHONPATH": f"{tool}:{policy['dependencies']}"},
                          uid=policy["uid"], gid=policy["gid"])
        require(launcher == policy["launcher"] and result["identity"] == claim["arms"][arm]
                and result["exit"] == 0 and result["status"] == "passed" and is_hash(result["installation_sha256"])
                and result["wheel_payload_sha256"] == wheel_payload_digest(evidence.read(claim["arm_artifacts"][arm], raw=True)),
                "installed tool, image, command or runtime mounts differ")
        command_rows = {name: receipt(ref) for name, ref in result["commands"].items()}
        require(set(command_rows) == {"install", "boundary", "root", "bootstrap", "investigate"},
                "missing original installed entry commands")
        install, _ = command_rows["install"]
        require(install["argv"][:3] == ["docker", "run", "--rm"] and "--no-index" in install["argv"]
                and "--no-deps" in install["argv"] and "--network" in install["argv"]
                and install["argv"][install["argv"].index("--network") + 1] == "none",
                "original wheel installation was not offline")
        boundary, checks_raw = command_rows["boundary"]
        checks = json.loads(checks_raw)
        require(boundary["argv"][:len(launcher) + 2] == [*launcher, policy["readonly"][5], "_docker_child"]
                and set(checks) == DOCKER_CHECKS and all(value is True for value in checks.values())
                and result["checks"] == checks, "installed arm failed a boundary check")
        args = [*launcher, *cli_args()[1:]]
        root, details = command_rows["root"]
        discovered = json.loads(details)
        require(root["argv"] == args + ["root", "--json"] and discovered["version"] == result["identity"]["version"]
                and Path(discovered["root"]).is_relative_to(tool), "installed product discovery drift")
        run_id = "first-" + arm
        common = ["--workspace", str(own / "workspace"), "--run-id", run_id]
        raw_input = original(result["input"], raw=True)
        raw_contract = original(result["contract"], raw=True)
        start, _ = command_rows["bootstrap"]
        require(digest(raw_input) == bound["input_sha256"] and start["argv"] == args + ["bootstrap", *common,
                "--repo", policy["source"], "--base-ref", bound["doris_commit"], "--query", bound["query"],
                "--evidence", policy["input"]], "bootstrap command or staged input differs")
        validate_contract(json.loads(raw_contract), bound, raw_input, run_id)
        investigation, result_bytes = command_rows["investigate"]
        require(investigation["argv"] == args + ["replay", "investigate-v2", *common, "--index-dir", policy["index"],
                "--max-files", str(LIMITS["max_files"]), "--max-terms", str(LIMITS["max_terms"])],
                "normal first investigation command or budget differs")
        budget = validate_report(json.loads(result_bytes), bound, run_id, digest(raw_contract))
        require(budget == result["budget"] and budget["inspected_files"] > 0,
                "installed runtime did not materially read the bound synthetic tree")
    require(len(mounts) == 1 and all(not Path(path).is_relative_to(Path(out))
                for group in mounts for path in group for out in owned), "both arms require one shared readonly snapshot")


def main():
    # Isolated child code has no access to the parent collector or private receipts.
    if len(sys.argv) == 3 and sys.argv[1] == "_child":
        return run_child(json.loads(sys.argv[2]))
    if len(sys.argv) == 3 and sys.argv[1] == "_docker_child":
        return docker_child(json.loads(sys.argv[2]))
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    test = actions.add_parser("probe")
    test.add_argument("--work", required=True, type=Path)
    shallow = actions.add_parser("export-shallow")
    shallow.add_argument("--repo", required=True, type=Path)
    shallow.add_argument("--commit", required=True)
    shallow.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.action == "probe":
            return probe(args.work)
        print(export_shallow(args.repo, args.commit, args.output))
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc), "scope": "synthetic engineering"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
