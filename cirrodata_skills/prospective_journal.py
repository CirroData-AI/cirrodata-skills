"""Persist the first attempt of each arm before running paired read-only retrieval."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

from .index_binding import validate_index
from .repair_cycle_bootstrap import RUN_ID_PATTERN, sha256_file, sha256_object

PROFILE = "doris-prospective-12/v1"
PROTOCOL_SHA = "b322627c3940ba6d4fbd08c7f8af9a09871d934096b50307fccaa966f9e21b30"
ARMS = ("baseline", "candidate")
LIMITS = {"max_files": 11, "max_terms": 12, "max_inspected_files": 64,
          "max_blob_bytes": 65536, "max_source_bytes": 262144}
INDEX_FILES = {"summary.json", "files.jsonl", "symbols.jsonl", "tests.jsonl", "relations.jsonl"}
BASELINE = {"commit": "b9f560b7ff2dd729b5f70cce0603f6260488dd44",
            "wheel_sha256": "e5a5dcae0a11378fecfaac0795d63dfb49b824a2621e5baf055e372e2f141755"}
MAX_EVIDENCE_BYTES = 16 * 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat()


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() != timezone.utc.utcoffset(None):
        raise ValueError("UTC timestamp required")
    return parsed


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def is_hash(value, size=64):
    return isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{size}}}", value) is not None


def relative_path(value):
    path = PurePosixPath(value)
    require(not path.is_absolute() and path.parts and ".." not in path.parts and
            path.as_posix() == value and "\\" not in value and
            all(ord(char) >= 32 and ord(char) != 127 for char in value), "invalid relative path")
    return path


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def _unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(raw):
    def invalid_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=invalid_constant)


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def mkdir(path):
    parents = []
    while not path.exists():
        parents.append(path)
        path = path.parent
    for parent in reversed(parents):
        parent.mkdir(mode=0o700, exist_ok=True)
        sync_directory(parent.parent)


def seal(path, value):
    """Fsync the original bytes, then publish their name without replacing anything."""
    mkdir(path.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".seal-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(value if isinstance(value, bytes) else json_bytes(value))
            stream.flush()
            os.fsync(stream.fileno())
            os.link(temporary, path, follow_symlinks=False)
            sync_directory(path.parent)
        finally:
            temporary.unlink()


def bounded_file(path, limit=MAX_EVIDENCE_BYTES):
    require(not path.is_symlink() and path.is_file(), f"regular evidence file required: {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, f"evidence exceeds byte limit: {path.name}")
    return raw


class Evidence:
    """Read only bounded relative references within an exported evidence directory."""

    def __init__(self, root, maximum_bytes=384 * 1024 * 1024):
        self.root = Path(root).resolve()
        self.maximum_bytes = maximum_bytes
        self.consumed = 0
        self.bindings = {}

    def at(self, relative):
        path = self.root / relative_path(relative)
        require(path.resolve() == path, f"symlink evidence path: {relative}")
        return path

    def reference(self, path):
        path = Path(path)
        require(self.at(path.relative_to(self.root).as_posix()) == path, "invalid reference")
        bounded_file(path)
        return {"path": path.relative_to(self.root).as_posix(), "sha256": sha256_file(path)}

    def read(self, ref, *, raw=False):
        require(isinstance(ref, dict) and set(ref) == {"path", "sha256"} and is_hash(ref["sha256"]),
                "relative evidence path and SHA-256 required")
        path = self.at(ref["path"])
        value = bounded_file(path)
        previous = self.bindings.get(path)
        if previous is None:
            self.consumed += len(value)
        require(self.consumed <= self.maximum_bytes and previous in (None, ref["sha256"])
                and digest(value) == ref["sha256"], f"evidence hash or size mismatch: {ref['path']}")
        self.bindings[path] = ref["sha256"]
        return value if raw else read_json(value)

    def verify(self):
        for path, expected in self.bindings.items():
            require(path.resolve() == path and digest(bounded_file(path)) == expected,
                    f"evidence changed during verification: {path.name}")


def digest(raw):
    import hashlib

    return hashlib.sha256(raw).hexdigest()


def _git(repo, *args):
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                            capture_output=True, timeout=60, check=True)
    return result.stdout.decode().strip()


def snapshot(repo, index):
    binding = validate_index(repo, index)
    hashes = {"summary.json": sha256_file(index / "summary.json"), **binding["index_files_sha256"]}
    require(set(hashes) == INDEX_FILES, "relation index required")
    git_index = Path(_git(repo, "rev-parse", "--path-format=absolute", "--git-path", "index"))
    return {"doris_commit": binding["head_sha"], "doris_tree": binding["tree_sha"],
            "index_sha256": hashes, "index_config_sha256": sha256_object(binding["extraction_config"]),
            "git_index_sha256": sha256_file(git_index)}


def validate_identity(value):
    for field, size in (("commit", 40), ("tree", 40), ("wheel_sha256", 64), ("manifest_sha256", 64)):
        require(is_hash(value[field], size), f"invalid product identity: {field}")
    require(isinstance(value["version"], str) and value["version"], "product version required")


def validate_contract(contract, locked, raw, run_id):
    fields = ("run_id", "workspace", "run_dir", "input_root", "query", "repository", "evidence",
              "allowed_read_roots", "source_policy")
    require(contract["schema_version"] == "cirrodata.repair-cycle-input/v1" and contract["status"] == "ready"
            and contract["binding_sha256"] == sha256_object({field: contract[field] for field in fields})
            and contract["run_id"] == run_id and contract["query"] == locked["query"]
            and contract["repository"]["base_sha"] == contract["repository"]["head_sha"] == locked["doris_commit"]
            and contract["source_policy"] == {"filesystem_discovery_allowed": False, "prior_run_used": False,
                                             "prior_candidate_used": False, "historical_fix_used": False}
            and len(contract["evidence"]) == 1 and contract["evidence"][0]["sha256"] == digest(raw)
            and contract["evidence"][0]["size"] == len(raw), "first contract differs from the frozen input")


def validate_report(report, locked, run_id, contract_sha):
    require(report["schema_version"] == "cirrodata.localization-investigation/v2"
            and report["mode"] == "investigation_only" and report["run_id"] == run_id
            and report["baseline_commit"] == locked["doris_commit"] and report["input_sha256"] == contract_sha
            and report.get("automatic_mutation_authorized") is False
            and all(report.get(key) == [] for key in ("allowed_files", "allowed_test_files", "required_tests")),
            "report binding or read-only authority drift")
    budget = report["budget"]
    files = report["files"]
    require(isinstance(files, list) and len(files) <= LIMITS["max_files"], "file limit exceeded")
    for key, limit in LIMITS.items():
        require(type(budget[key]) is int and budget[key] == limit, f"budget limit drift: {key}")
    for key, cap in (("inspected_bytes", LIMITS["max_source_bytes"]),
                     ("inspected_files", LIMITS["max_inspected_files"]), ("total_search_probes", LIMITS["max_terms"]),
                     ("selected_files", LIMITS["max_files"])):
        require(type(budget[key]) is int and 0 <= budget[key] <= cap, f"missing or excessive physical cost: {key}")
    for key, maximum in (("golden_files", LIMITS["max_inspected_files"] - budget["inspected_files"]),
                         ("golden_bytes", budget["inspected_bytes"])):
        require(type(budget[key]) is int and 0 <= budget[key] <= maximum, f"invalid golden cost: {key}")
    require(budget["selected_files"] == len(files) and len(report["search_terms"]) <= LIMITS["max_terms"],
            "materialization or term budget drift")
    require(report["problem_features"]["query_source"]["sha256"] == locked["input_sha256"],
            "report input source differs")
    require(report["relation_binding"]["relations_sha256"] == locked["index_sha256"]["relations.jsonl"]
            and budget["native_companions"]["files_sha256"] == locked["index_sha256"]["files.jsonl"]
            and budget["business_navigation"]["symbols_sha256"] == locked["index_sha256"]["symbols.jsonl"],
            "report index bindings drift")
    return budget


def engineering_spec(*, batch_id, case_id, scope, repo, index, problem, query, products):
    """Generate a registration spec for an existing test fixture without running either arm."""
    require(scope in ("synthetic", "engineering"), "template mode is limited to engineering and synthetic examples")
    problem = Path(problem).resolve(strict=True)
    repo, index = Path(repo).resolve(strict=True), Path(index).resolve(strict=True)
    arms = {}
    for arm, values in zip(ARMS, products):
        wheel, manifest, tree = values
        wheel, manifest = Path(wheel).resolve(strict=True), Path(manifest).resolve(strict=True)
        original = read_json(bounded_file(manifest))
        identity = {"commit": original["source_commit"], "tree": tree,
                    "wheel_sha256": sha256_file(wheel), "manifest_sha256": sha256_file(manifest),
                    "version": original["product_version"], "wheel": str(wheel), "manifest": str(manifest)}
        validate_identity(identity)
        arms[arm] = identity
    return {**snapshot(repo, index), "profile": PROFILE, "protocol_sha256": PROTOCOL_SHA,
            "batch_id": batch_id, "case_id": case_id, "scope": scope, "repo": str(repo), "index": str(index),
            "input": str(problem), "input_sha256": digest(bounded_file(problem, 262144)), "query": query, "arms": arms}


class PairJournal:
    def __init__(self, path, export_root=None):
        self.path = Path(path).resolve()
        self.evidence = Evidence(self.path if export_root is None else export_root)
        require(self.path.is_relative_to(self.evidence.root), "journal must be inside evidence root")

    @contextmanager
    def lock(self, name):
        mkdir(self.path)
        descriptor = os.open(self.path / name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield descriptor
        finally:
            os.close(descriptor)

    def read(self, path):
        full = self.path / relative_path(path)
        return read_json(bounded_file(self.evidence.at(full.relative_to(self.evidence.root).as_posix())))

    def initialize(self, spec):
        """Use a caller-approved case specification; this module never selects cases."""
        require(all(RUN_ID_PATTERN.fullmatch(spec[key]) for key in ("batch_id", "case_id")), "invalid case or batch ID")
        require(spec["profile"] == PROFILE and spec["protocol_sha256"] == PROTOCOL_SHA
                and spec["scope"] in ("synthetic", "engineering", "prospective"), "unknown protocol or scope")
        require(set(spec["arms"]) == set(ARMS), "exactly two arms are required")
        require(isinstance(spec["query"], str) and 0 < len(spec["query"]) <= 16384, "bounded query required")
        source = {key: str(Path(spec[key]).resolve(strict=True)) for key in ("repo", "index")}
        require(all(not self.path.is_relative_to(Path(path)) and not Path(path).is_relative_to(self.path)
                    for path in source.values()), "journal, source and index must use separate paths")
        with self.lock(".pair.lock"):
            input_path = Path(spec["input"])
            suffix = input_path.suffix.lower()
            require(suffix in (".yaml", ".yml", ".json"), "frozen structured input must preserve a supported suffix")
            raw = bounded_file(input_path, 262144)
            for key in ("doris_commit", "doris_tree", "index_sha256", "index_config_sha256"):
                require(spec[key] is not None, f"approved binding required: {key}")
            original = snapshot(Path(source["repo"]), Path(source["index"]))
            require(all(spec[key] == value for key, value in original.items()) and spec["input_sha256"] == digest(raw),
                    "source, index or input differs from the approved case")
            identities = {}
            for arm in ARMS:
                identity = spec["arms"][arm]
                validate_identity(identity)
                if arm == "baseline" and spec["scope"] == "prospective":
                    require(all(identity[key] == value for key, value in BASELINE.items()), "unapproved control arm")
                wheel, manifest = (Path(identity[key]).resolve(strict=True) for key in ("wheel", "manifest"))
                metadata = read_json(bounded_file(manifest))
                require(wheel.suffix == ".whl" and sha256_file(wheel) == identity["wheel_sha256"]
                        and sha256_file(manifest) == identity["manifest_sha256"]
                        and metadata["source_commit"] == identity["commit"] and metadata["source_dirty"] is False
                        and metadata["product_version"] == identity["version"]
                        and any(item["sha256"] == identity["wheel_sha256"] for item in metadata["artifacts"]),
                        "wheel or manifest identity mismatch")
                identities[arm] = {**identity, "wheel": str(wheel), "manifest": str(manifest)}
            locked = {key: spec[key] for key in ("batch_id", "case_id", "profile", "protocol_sha256", "scope", "query")}
            inputs = self.path / "input.original"
            if not inputs.exists():
                seal(inputs, raw)
            require(bounded_file(inputs) == raw, "partial initial registration contains different input")
            sealed = dict(locked, **original, **source, arms=identities, limits=LIMITS,
                          input_sha256=digest(raw), input_suffix=suffix, registered_at=now(), environment=environment_identity())
            seal(self.path / "case.json", sealed)
            return {"status": "registered", "case": self.evidence.reference(self.path / "case.json")}

    def assert_snapshot(self, locked):
        require(environment_identity() == locked["environment"], "execution environment drift")
        current = snapshot(Path(locked["repo"]), Path(locked["index"]))
        require(all(locked[key] == value for key, value in current.items()), "source or index drift")
        require(digest(bounded_file(self.path / "input.original")) == locked["input_sha256"], "case input drift")
        return current

    def prepare(self, arm, attempt="first", reason=None):
        require(arm in ARMS and RUN_ID_PATTERN.fullmatch(attempt), "invalid arm or attempt")
        require((attempt == "first" and reason is None) or (attempt != "first" and bool(reason)),
                "retry requires a distinct attempt ID and reason")
        with self.lock(f".{arm}.lock") as lock:
            locked = self.read("case.json")
            require(not (self.path / "published.json").exists() or attempt != "first", "first pair already published")
            folder = self.path / arm / attempt
            if attempt != "first":
                require((self.path / arm / "first" / "outcome.json").is_file(), "first outcome required before retry")
            raw = bounded_file(self.path / "input.original")
            snapshot_before = self.assert_snapshot(locked)
            identity = locked["arms"][arm]
            run_id = "first-" + arm if attempt == "first" else "retry-" + digest(attempt.encode())[:16]
            staged = folder / "workspace" / "inputs" / run_id / ("issue" + locked["input_suffix"])
            seal(folder / "registration.json", {
                "case": self.evidence.reference(self.path / "case.json"), "arm": arm, "attempt": attempt,
                "parent": None if attempt == "first" else self.evidence.reference(self.path / arm / "first" / "outcome.json"),
                "retry_reason": reason, "run_id": run_id, "registered_at": now(), "snapshot": snapshot_before,
            })
            seal(staged, raw)
            wheel = Path(identity["wheel"])
            require(sha256_file(wheel) == identity["wheel_sha256"], "wheel changed before offline install")
            install = folder / "installed"
            receipt = self.command(folder, "install", [sys.executable, "-m", "pip", "install", "--no-index",
                "--no-deps", "--disable-pip-version-check", "--target", str(install), identity["wheel"]], lock)
            require(receipt["exit_status"] == 0 and sha256_file(Path(identity["wheel"])) == identity["wheel_sha256"]
                    and sha256_file(Path(identity["manifest"])) == identity["manifest_sha256"],
                    "offline installation or product verification failed")
            installed = self.command(folder, "root", cli_args("root", "--json"), lock, install=install)
            require(installed["exit_status"] == 0, "installed control-plane discovery failed")
            root = self.evidence.read(installed["stdout"])
            require(root["version"] == identity["version"] and Path(root["root"]).is_relative_to(install),
                    "installed control plane identity differs")
            common = ["--workspace", str(folder / "workspace"), "--run-id", run_id]
            result = self.command(folder, "bootstrap", cli_args("bootstrap", *common, "--repo", locked["repo"],
                "--base-ref", locked["doris_commit"], "--query", locked["query"], "--evidence", str(staged)),
                lock, install=install)
            require(result["exit_status"] == 0, "bootstrap did not produce a first contract")
            original = folder / "workspace" / "runs" / run_id / "repair-cycle-input.json"
            contract = bounded_file(original)
            validate_contract(read_json(contract), locked, raw, run_id)
            seal(folder / "contract.original.json", contract)
            installed_sha = installation_digest(install)
            require(wheel_payload_digest(wheel, install) == wheel_payload_digest(wheel),
                    "installed import or data files differ from the wheel")
            ready = {
                "registration": self.evidence.reference(folder / "registration.json"),
                "input": self.evidence.reference(staged), "contract": self.evidence.reference(folder / "contract.original.json"),
                "original_workspace_contract_sha256": digest(contract), "run_id": run_id,
                "commands": {name: self.evidence.reference(folder / f"{name}.exit.json")
                             for name in ("install", "root", "bootstrap")},
                "snapshot": self.assert_snapshot(locked), "sealed_at": now(), "installation_sha256": installed_sha,
                "wheel_payload_sha256": wheel_payload_digest(wheel),
            }
            seal(folder / "prepared.json", ready)
            return {"status": "prepared", "arm": arm, "attempt": attempt}

    def release(self):
        with self.lock(".pair.lock"):
            locked = self.read("case.json")
            require(not (self.path / "published.json").exists(), "first pair already published")
            bindings, gaps = {}, []
            for arm in ARMS:
                path = self.path / arm / "first" / "prepared.json"
                try:
                    bindings[arm] = self.evidence.reference(path)
                    verify_prepared(self.evidence, bindings[arm], locked, arm,
                                    case_ref=self.evidence.reference(self.path / "case.json"))
                except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
                    gaps.append({"arm": arm, "path": path.relative_to(self.path).as_posix(), "reason": str(exc)})
            if gaps:
                destination = self.path / "release-blocks" / (str(time.time_ns()) + ".json")
                seal(destination, {"status": "blocked", "case_id": locked["case_id"], "gaps": gaps, "at": now()})
                return {"status": "blocked", "receipt": self.evidence.reference(destination)}
            self.assert_snapshot(locked)
            path = self.path / "released.json"
            if not path.exists():
                seal(path, {"case": self.evidence.reference(self.path / "case.json"), "arms": bindings, "released_at": now()})
            require(self.read("released.json")["arms"] == bindings, "pair release binding drift")
            return {"status": "released", "receipt": self.evidence.reference(path)}

    def run(self, arm, attempt="first"):
        require(arm in ARMS and RUN_ID_PATTERN.fullmatch(attempt), "invalid arm or attempt")
        with self.lock(f".{arm}.lock") as lock:
            locked = self.read("case.json")
            release = self.evidence.reference(self.path / "released.json")
            verify_release(self.evidence, release, locked)
            folder = self.path / arm / attempt
            prepared = self.read(f"{arm}/{attempt}/prepared.json")
            require(not (folder / "outcome.json").exists(), "attempt already finalized")
            registration = self.evidence.read(prepared["registration"])
            self.assert_snapshot(locked)
            require(installation_digest(folder / "installed") == prepared["installation_sha256"],
                    "installed wheel payload drifted")
            raw = self.evidence.read(prepared["contract"], raw=True)
            run_id = registration["run_id"]
            require(registration["arm"] == arm and registration["attempt"] == attempt
                    and registration["case"] == self.evidence.reference(self.path / "case.json"),
                    "attempt registration drift")
            validate_contract(read_json(raw), locked, self.evidence.read(prepared["input"], raw=True), run_id)
            workspace = folder / "workspace"
            require(bounded_file(workspace / "runs" / run_id / "repair-cycle-input.json") == raw,
                    "live contract drifted after sealing")
            require(self.evidence.read(prepared["input"], raw=True) == bounded_file(self.path / "input.original"),
                    "live input drifted after sealing")
            args = cli_args("replay", "investigate-v2", "--workspace", str(workspace), "--run-id", run_id,
                            "--index-dir", locked["index"], "--max-files", "11", "--max-terms", "12")
            self.command(folder, "first-pass", args, lock, install=folder / "installed", release=release)
            return self.finalize(folder, locked, arm, attempt, recovered=False)

    def recover(self, arm, attempt="first"):
        require(arm in ARMS and RUN_ID_PATTERN.fullmatch(attempt), "invalid arm or attempt")
        with self.lock(f".{arm}.lock"):
            locked = self.read("case.json")
            folder = self.path / arm / attempt
            require((folder / "registration.json").is_file(), "no registered attempt to recover")
            outcome = folder / "outcome.json"
            if outcome.exists():
                return {"status": self.read(f"{arm}/{attempt}/outcome.json")["status"],
                        "receipt": self.evidence.reference(outcome)}
            require(not (self.path / "published.json").exists() or attempt != "first", "first pair already published")
            return self.finalize(folder, locked, arm, attempt, recovered=True)

    def finalize(self, folder, locked, arm, attempt, *, recovered):
        outcome = {"arm": arm, "attempt": attempt, "status": "blocked", "recovered": recovered,
                   "finalized_at": now(), "cost": None, "cost_status": "unknown",
                   "registration": self.evidence.reference(folder / "registration.json")}
        if not any((folder / name).exists() for name in
                   ("first-pass.intent.json", "first-pass.exit.json", "first-pass.stdout", "first-pass.stderr")):
            outcome.update(cost_status="known_not_started", cost={"inspected_bytes": 0, "inspected_files": 0,
                           "golden_files": 0, "golden_bytes": 0, "total_search_probes": 0})
        try:
            exit_path = folder / "first-pass.exit.json"
            outcome["execution"] = self.evidence.reference(exit_path)
            receipt = verify_command(self.evidence, outcome["execution"])
            require(receipt["exit_status"] == 0, "first pass exited unsuccessfully")
            verify_release(self.evidence, self.read(f"{arm}/{attempt}/first-pass.intent.json")["release"], locked)
            prepared = self.read(f"{arm}/{attempt}/prepared.json")
            snapshot_after = self.assert_snapshot(locked)
            require(installation_digest(folder / "installed") == prepared["installation_sha256"],
                    "installed product drift before recording outcome")
            require(digest(bounded_file(folder / "workspace" / "runs" / prepared["run_id"] / "repair-cycle-input.json"))
                    == prepared["contract"]["sha256"] and self.evidence.read(prepared["input"], raw=True)
                    == bounded_file(self.path / "input.original"), "first contract or input drift")
            report = self.evidence.read(receipt["stdout"])
            budget = validate_report(report, locked, prepared["run_id"], prepared["contract"]["sha256"])
            outcome.update(status="report_produced", cost_status="measured", cost=budget,
                           report=receipt["stdout"], snapshot=snapshot_after)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
            outcome["reason"] = str(exc)
            outcome["retained"] = {path.name: self.evidence.reference(path) for path in folder.glob("*")
                                   if path.is_file() and path.name.startswith(("first-pass.", "bootstrap.", "install.", "root."))
                                   and path.stat().st_size <= MAX_EVIDENCE_BYTES}
        location = folder / "outcome.json"
        seal(location, outcome)
        return {"status": outcome["status"], "receipt": self.evidence.reference(location)}

    def publish(self):
        with self.lock(".pair.lock"), self.lock(".baseline.lock"), self.lock(".candidate.lock"):
            locked = self.read("case.json")
            location = self.path / "published.json"
            if location.exists():
                current = self.read("published.json")
                measurable = current.get("status") == "published"
                return {"status": "published" if measurable else "blocked", "archive_status": "sealed",
                        "measurable": measurable, "receipt": self.evidence.reference(location)}
            release_path = self.path / "released.json"
            if not release_path.exists():
                states = {arm: self.describe_pre_release_failure(locked, arm) for arm in ARMS}
                blocks = self.path / "release-blocks"
                reasons = [self.evidence.reference(path) for path in sorted(blocks.glob("*.json"))[-8:]]
                require(bool(reasons) or any(row["stage"] != "prepared" for row in states.values()),
                        "record the pair release decision before publishing a failure")
                seal(location, {"status": "blocked_before_release", "case": self.evidence.reference(self.path / "case.json"),
                                "arm_states": states, "release_blocks": reasons, "published_at": now()})
                return {"status": "blocked", "archive_status": "sealed", "measurable": False,
                        "receipt": self.evidence.reference(location)}
            release = self.evidence.reference(release_path)
            verify_release(self.evidence, release, locked)
            outcomes = {arm: self.evidence.reference(self.path / arm / "first" / "outcome.json") for arm in ARMS}
            measurable = all(self.evidence.read(ref)["status"] == "report_produced" for ref in outcomes.values())
            status = "published" if measurable else "blocked_after_release"
            seal(location, {"status": status, "release": release, "outcomes": outcomes, "published_at": now()})
            return {"status": "published" if measurable else "blocked", "archive_status": "sealed",
                    "measurable": measurable, "receipt": self.evidence.reference(location)}

    def describe_pre_release_failure(self, locked, arm):
        folder = self.path / arm / "first"
        captured = {}
        for path in sorted(folder.glob("*")):
            if path.is_file() and (path.name in {"registration.json", "prepared.json", "contract.original.json", "outcome.json"}
                                   or path.name.startswith(("install.", "root.", "bootstrap.", "first-pass."))):
                captured[path.name] = self.evidence.reference(path)
        records_started = any(name.startswith("first-pass.") for name in captured)
        registered = captured.get("registration.json")
        if registered:
            registration = self.evidence.read(registered)
            run = registration["run_id"]
            raw = folder / "workspace" / "inputs" / run / ("issue" + locked["input_suffix"])
            if raw.exists():
                captured["staged_input"] = self.evidence.reference(raw)
        stage = "not_registered" if not registered else "incomplete_preparation"
        if prepared := captured.get("prepared.json"):
            try:
                verify_prepared(self.evidence, prepared, locked, arm,
                                case_ref=self.evidence.reference(self.path / "case.json"))
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                return self.failure_state(stage, captured, records_started, str(exc))
            stage = "prepared"
        detail = "no first registration" if not registered else "pair blocked before first-pass release"
        return self.failure_state(stage, captured, records_started, detail)

    @staticmethod
    def failure_state(stage, captured, started, detail):
        return {"stage": stage, "originals": captured, "reason": detail,
                "cost_status": "unknown" if started else "known_not_started",
                "source_bytes": None if started else 0}

    def command(self, folder, stage, argv, lock, *, install=None, release=None):
        env = execution_env(install)
        intent = folder / f"{stage}.intent.json"
        seal(intent, {"argv": argv, "cwd": str(folder), "started_at": now(), "release": release,
                      "environment": env, "timeout_seconds": 300})
        stdout, stderr = folder / f"{stage}.stdout", folder / f"{stage}.stderr"
        start = time.monotonic()
        with stdout.open("xb") as out, stderr.open("xb") as err:
            sync_directory(folder)
            try:
                result = subprocess.run(argv, cwd=folder, env=env, stdout=out, stderr=err,
                                        timeout=300, check=False, pass_fds=(lock,))
                status, termination = result.returncode, "process_exit"
            except subprocess.TimeoutExpired:
                status, termination = 124, "timeout"
            except OSError as exc:
                err.write(f"{exc}\n".encode())
                status, termination = 125, "launch_error"
            for stream in (out, err):
                stream.flush()
                os.fsync(stream.fileno())
        receipt = {"intent": self.evidence.reference(intent), "stdout": self.evidence.reference(stdout),
                   "stderr": self.evidence.reference(stderr), "exit_status": status, "termination": termination,
                   "wall_seconds": round(time.monotonic() - start, 6), "finished_at": now()}
        seal(folder / f"{stage}.exit.json", receipt)
        return receipt


def installation_digest(install):
    files = {path.relative_to(install).as_posix(): sha256_file(path)
             for path in sorted(install.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}
    require(bool(files) and not any(path.is_symlink() for path in install.rglob("*")),
            "installed payload files are missing or linked")
    return sha256_object(files)


def wheel_payload_digest(wheel, installed=None):
    from io import BytesIO

    archive_source = BytesIO(wheel) if isinstance(wheel, bytes) else wheel
    files = {}
    with ZipFile(archive_source) as archive:
        for name in archive.namelist():
            if name.startswith("cirrodata_skills/"):
                dest = name
            elif ".data/data/share/cirrodata-skills/" in name:
                dest = name.split(".data/data/", 1)[1]
            else:
                continue
            if dest.endswith("/"):
                continue
            relative_path(dest)
            require(dest not in files, "duplicate wheel member")
            files[dest] = digest(archive.read(name)) if installed is None else sha256_file(installed / dest)
    require("cirrodata_skills/cli.py" in files and "share/cirrodata-skills/VERSION" in files,
            "wheel misses control entry or bundled resources")
    return sha256_object(files)


def cli_args(*args):
    return [sys.executable, "-c",
            "import sys; sys.path.pop(0); from cirrodata_skills.cli import main; raise SystemExit(main())", *args]


def execution_env(install=None):
    env = {"PATH": os.environ.get("PATH", os.defpath), "TZ": "UTC", "LC_ALL": "C",
           "PYTHONUTF8": "1", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1", "PIP_CONFIG_FILE": os.devnull}
    if install is not None:
        env["PYTHONPATH"] = str(install)
    return env


def environment_identity():
    return {"python": sys.version, "executable": sys.executable, "executable_sha256": sha256_file(Path(sys.executable)),
            "platform": platform.platform(), "variables": execution_env(),
            "distributions": {key: importlib.metadata.version(key) for key in
                              ("PyYAML", "jsonschema", "referencing", "attrs", "rpds-py", "jsonschema-specifications")}}


def verify_command(evidence, ref):
    receipt = evidence.read(ref)
    intent = evidence.read(receipt["intent"])
    for key in ("stdout", "stderr"):
        evidence.read(receipt[key], raw=True)
    require(type(receipt["exit_status"]) is int and timestamp(receipt["finished_at"]) >= timestamp(intent["started_at"]),
            "invalid command exit receipt")
    return receipt


def verify_prepared(evidence, ref, locked, arm, *, case_ref=None):
    require(ref["path"].endswith(f"{arm}/first/prepared.json"), "expected first sealed attempt")
    prepared = evidence.read(ref)
    prefix = ref["path"].removesuffix("prepared.json")
    require(prepared["registration"]["path"] == prefix + "registration.json"
            and prepared["contract"]["path"] == prefix + "contract.original.json"
            and prepared["input"]["path"] == prefix + f"workspace/inputs/{prepared['run_id']}/issue{locked['input_suffix']}",
            "prepared originals differ from registered arm path")
    registration = evidence.read(prepared["registration"])
    require(registration["arm"] == arm and registration["attempt"] == "first" and registration["parent"] is None
            and registration["run_id"] == prepared["run_id"]
            and (case_ref is None or registration["case"] == case_ref), "first registration drift")
    raw = evidence.read(prepared["input"], raw=True)
    require(digest(raw) == locked["input_sha256"], "prepared input hash mismatch")
    contract = evidence.read(prepared["contract"])
    require(prepared["original_workspace_contract_sha256"] == prepared["contract"]["sha256"],
            "original and sealed contract differ")
    validate_contract(contract, locked, raw, prepared["run_id"])
    require(set(prepared["commands"]) == {"install", "root", "bootstrap"}, "missing bootstrap receipts")
    require(is_hash(prepared["installation_sha256"]) and is_hash(prepared["wheel_payload_sha256"]),
            "installation payload hash missing")
    identity = locked["arms"][arm]
    folder = str(Path(contract["workspace"]).parent)
    install = str(Path(folder) / "installed")
    original_input = contract["evidence"][0]["path"]
    require(original_input == str(Path(contract["input_root"]) / ("issue" + locked["input_suffix"])),
            "bootstrap input suffix or location changed")
    executable = locked["environment"]["executable"]
    common = ["--workspace", contract["workspace"], "--run-id", prepared["run_id"]]
    expected = {
        "install": [executable, "-m", "pip", "install", "--no-index", "--no-deps", "--disable-pip-version-check",
                    "--target", install, identity["wheel"]],
        "root": [executable, *cli_args("root", "--json")[1:]],
        "bootstrap": [executable, *cli_args("bootstrap", *common, "--repo", locked["repo"],
                       "--base-ref", locked["doris_commit"], "--query", locked["query"],
                       "--evidence", original_input)[1:]],
    }
    for stage, command in prepared["commands"].items():
        require(command["path"] == prefix + f"{stage}.exit.json", "wrong arm command receipt")
        receipt = verify_command(evidence, command)
        intent = evidence.read(receipt["intent"])
        require(all(receipt[key]["path"] == prefix + f"{stage}.{name}" for key, name in
                    (("intent", "intent.json"), ("stdout", "stdout"), ("stderr", "stderr")))
                and intent["argv"] == expected[stage] and intent["cwd"] == folder and intent["release"] is None,
                "prepared command does not match the frozen arm invocation")
        env = dict(locked["environment"]["variables"])
        if stage != "install":
            env["PYTHONPATH"] = install
        require(intent["environment"] == env, "prepared command environment drift")
        if stage == "root":
            observed = evidence.read(receipt["stdout"])
            require(observed == {"root": str(Path(install) / "share/cirrodata-skills"), "version": identity["version"]},
                    "installed root or product version differs")
        if stage == "bootstrap":
            stdout = evidence.read(receipt["stdout"], raw=True).decode().splitlines()
            named = str(Path(contract["run_dir"]) / "repair-cycle-input.json")
            require(stdout[-1] == "Repair-cycle input ready: " + named and
                    any(row["path"] == named and row["status"] == "pass" and not row["errors"]
                        for row in read_json("\n".join(stdout[:-1]))["results"]),
                    "bootstrap stdout does not bind the original contract")
        require(receipt["exit_status"] == 0 and timestamp(registration["registered_at"]) <=
                timestamp(intent["started_at"]) <= timestamp(receipt["finished_at"]) <=
                timestamp(prepared["sealed_at"]), "prepare timeline or command failure")
    for field in ("doris_commit", "doris_tree", "index_sha256", "index_config_sha256", "git_index_sha256"):
        require(prepared["snapshot"][field] == registration["snapshot"][field] == locked[field],
                "prepare snapshot differs")
    return prepared


def verify_release(evidence, ref, locked):
    release = evidence.read(ref)
    require(set(release["arms"]) == set(ARMS) and evidence.read(release["case"]) == locked,
            "invalid pair release")
    for arm in ARMS:
        prepared = verify_prepared(evidence, release["arms"][arm], locked, arm, case_ref=release["case"])
        require(timestamp(prepared["sealed_at"]) <= timestamp(release["released_at"]), "arm was sealed after release")
    return release
