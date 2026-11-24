"""Export a single-commit repository and probe the local OS boundary on synthetic material."""

import argparse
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

if len(sys.argv) > 1 and sys.argv[1] == "_child":
    def require(condition, reason):
        if not condition:
            raise ValueError(reason)
else:
    from cirrodata_skills.prospective_journal import ARMS, is_hash, require, timestamp, verify_command

ROLE_CHECKS = {"source_read", "index_read", "input_read", "tool_read", "own_write", "source_write_denied",
               "parent_object_denied", "later_object_denied", "other_arm_denied", "host_denied",
               "private_denied", "network_denied", "shallow_verified", "process_info_denied"}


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
    require(argv[1:4] == ["-m", "evaluation.linked_fix_isolation", "probe"] and
            receipt["exit_status"] == 0 and timestamp(receipt["finished_at"]) <= when
            and report["format"] == "cirrodata.linked-fix-isolation-probe/v1" and report["fixture_only"] is True
            and report["status"] == "passed" and set(report["arms"]) == set(ARMS)
            and (claim["scope"] == "synthetic" or (report["actual"] is True and report["platform"] == "darwin-seatbelt")),
            "local isolation proof absent or not actually executed")
    require(set(record["policies"]) == set(ARMS), "both actual isolation policies required")
    for arm, result in report["arms"].items():
        policy = record["policies"][arm]
        raw = evidence.read(policy, raw=True)
        require(result["exit"] == 0 and result["status"] == "passed" and
                result["policy_sha256"] == policy["sha256"] and b"(deny network*)" in raw
                and set(result["checks"]) == ROLE_CHECKS and all(value is True for value in result["checks"].values()),
                "isolated arm failed a source, object, network or file boundary check")
    return when


def main():
    # Isolated child code has no access to the parent collector or private receipts.
    if len(sys.argv) == 3 and sys.argv[1] == "_child":
        return run_child(json.loads(sys.argv[2]))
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
