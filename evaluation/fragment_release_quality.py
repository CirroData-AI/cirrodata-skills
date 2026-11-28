"""Capture and cold replay the version-specific fragment release quality evidence."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

import yaml

from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.release_binding import binding_digest, candidate_binding, git
from cirrodata_skills.scope_runtime_evidence import ci_run, require
from cirrodata_skills.investigation_domain_coverage import unique_json
from scripts.release_archive import sha256, validate_archive
from scripts.validate_release_bundle import validate_manifest, validate_wheel


PROFILE = "0.19.1-fragment-replay/v1"
LOCK = "evaluation/fragment-release-0.19.1.json"
LOCK_SHA = "93975b75521c0810eeef8c609bf06f6dfc0956169787d3bf71e55db99c4612ae"
HANDOFF_PROFILE = "0.19.2-agent-handoff/v1"
TRIAL = "release/team-trial-plan.yaml"
ARTIFACTS = ("wheel", "manifest", "archive", "checksums")
COUNTERS = ("inspected_bytes", "inspected_files", "total_search_probes", "selected_files")
BOOTSTRAP = (
    "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
    "runpy.run_module('cirrodata_skills.cli',run_name='__main__')"
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return unique_json(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def release_profile(root):
    version = (root / "VERSION").read_text().strip()
    return {"0.19.1": PROFILE, "0.19.2": HANDOFF_PROFILE}[version]


def locked_cases(root):
    raw = (root / LOCK).read_bytes()
    require(digest(raw) == LOCK_SHA and git(root, "show", f"HEAD:{LOCK}") == raw,
            "0.19.1 frozen case and budget policy differs")
    policy = unique_json(raw)
    policy["profile"] = release_profile(root)
    return policy


def check_wheel_source(root, wheel, prefix, commit, version):
    tracked = {}
    for entry in git(root, "ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if entry:
            meta, path = entry.split(b"\t", 1)
            tracked[path.decode()] = meta.decode().split()
    with zipfile.ZipFile(wheel) as bundle:
        names = bundle.namelist()
        require(len(names) == len(set(names)), "wheel has duplicate members")
        seen = set()
        for name in names:
            if name.startswith(prefix):
                path = name[len(prefix):]
            elif name.startswith("cirrodata_skills/"):
                path = name
                seen.add(path)
            else:
                directory, _, metadata = name.partition("/")
                require(directory == f"cirrodata_skills-{version}.dist-info" and metadata in {
                    "METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt",
                }, "unexpected wheel entry: " + name)
                continue
            raw = bundle.read(name)
            blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            info = tracked.get(path, [])
            require(info in (["100644", "blob", blob], ["100755", "blob", blob]),
                    "wheel bytes differ from candidate Git source: " + path)
        require(seen == {p for p in tracked if p.startswith("cirrodata_skills/") and p.endswith(".py")},
                "wheel missing candidate Python modules")


def candidate(root, paths, run, jobs):
    binding = candidate_binding(root, root / TRIAL)
    commit = binding["candidate_commit"]
    manifest = load(paths["manifest"])
    version = (root / "VERSION").read_text().strip()
    errors, info = validate_wheel(paths["wheel"])
    errors.extend(validate_manifest(paths["manifest"], paths["wheel"], version))
    require(not errors, "; ".join(errors))
    require(info["product_version"] == version and manifest["source_commit"] == commit
            and manifest["source_dirty"] is False and manifest["approval_candidate"] == binding,
            f"quality replay requires the exact clean {version} candidate")
    ci_run(run, jobs, commit)
    check_wheel_source(root, paths["wheel"], info["bundle_prefix"], commit, version)
    return {
        "candidate_binding": binding,
        "candidate_tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip(),
        "artifacts": {kind: sha256(path) for kind, path in paths.items()},
        "ci": {"run_id": run["id"], "attempt": run["run_attempt"]},
    }


def source_material(case, paths):
    require(isinstance(paths, dict) and set(paths) == {"repo", "index", "input"},
            "each source needs repo, index and input locators")
    repo, index, issue = (Path(paths[k]).resolve(strict=True) for k in ("repo", "index", "input"))
    raw = issue.read_bytes()
    require(digest(raw) == case["input_sha256"], "frozen input bytes differ")
    index_binding = validate_index(repo, index, case["commit"])
    require(index_binding["tree_sha"] == case["tree"] and
            {k: v for k, v in index_binding.items() if k != "repo_dir"} == case["index_binding"],
            "frozen source tree or index payload differs")
    return repo, index, raw


def read_only(report):
    require(report["allowed_files"] == report["required_tests"] == []
            and report.get("allowed_test_files", []) == []
            and report["automatic_mutation_authorized"] is False,
            "a read-only investigation granted authority")


def observe(case_id, case, policy, source, call):
    repo, index, raw = source
    contract, contract_sha = call("bootstrap", ["--repo", str(repo), "--base-ref", case["commit"],
                                                "--query", case["query"]], raw)
    evidence, = contract["evidence"]
    require(contract["run_id"] == case_id and contract["status"] == "ready"
            and contract["query"] == case["query"] and contract["repository"]["base_sha"] == case["commit"]
            and evidence["sha256"] == case["input_sha256"] and evidence["size"] == len(raw)
            and all(value is False for value in contract["source_policy"].values()),
            "bootstrap binding differs from the frozen input")

    first, first_path = call("investigate-v2", ["--index-dir", str(index)])
    if policy["profile"] == HANDOFF_PROFILE:
        saved = first_path.with_name("first-pass.json")
        receipt = first_path.with_name("first-pass.sha256")
        require(not saved.is_symlink() and not receipt.is_symlink() and saved.read_bytes() == first_path.read_bytes()
                and receipt.read_bytes() == f"{sha256(saved)}  first-pass.json\n".encode(),
                "automatic handoff does not match the original output")
        first_path = saved
    read_only(first)
    require(first["baseline_commit"] == case["commit"] and first["input_sha256"] == contract_sha
            and all(row["editable"] is False for row in first["files"]), "first pass lost source or authority binding")
    budget = first["budget"]
    require(all(budget[key] == value for key, value in policy["limits"].items()),
            "first-pass limits differ from the locked defaults")
    activity = {key: budget[key] for key in COUNTERS}
    require(activity == case["budget"], "first-pass read cost differs")
    if case["kind"] == "nine":
        require(binding_digest(first["files"]) == case["files_sha256"],
                "ordered retrieval or bound test evidence differs from the independently scored reference")
        return {"activity": activity, "complete_hit": case["complete_hit"],
                "unrelated": case["unrelated"], "files": len(first["files"]),
                "files_sha256": case["files_sha256"]}

    first_sha = sha256(first_path)
    summary = call("investigation-status", ["--source-report", str(first_path),
                                            "--source-sha256", first_sha, "--summary-only"])
    read_only(summary)
    require(summary["source_report_sha256"] == first_sha and summary["read_only"] is True
            and summary["root_cause_confirmed"] is False, "summary lost its source or read-only binding")
    options = summary["next_requests"]
    require(len(options) <= policy["max_options"]
            and [o["fragment_request"]["fragments"][0]["path"] for o in options] == case["returned_options"]
            and len(case["reads"]) == policy["max_reads"], "the default offered investigation changed")
    if case["fallback"]:
        queue = first["budget"]["hypothesis_schedule"]["query_proposals"]
        require(all(not row.get("native_branch") for row in queue if row["path"] == case["reads"][1]["path"]),
                "an unbound private helper was presented as a runtime branch")
    reads = []
    parent = None
    cumulative = 0
    for expected, option in zip(case["reads"], options):
        request = option["fragment_request"]
        target, = request["fragments"]
        require(option["selection_evidence"] == expected["selection_evidence"]
                and option["automatic_execution"] is False
                and (target["path"], target["offset"], target["length"])
                == (expected["path"], expected["offset"], expected["length"])
                and 0 < target["length"] <= expected["request_bytes_limit"],
                "default fragment anchor, selection provenance or byte limit differs")
        leaf = call("inspect-" + expected["role"], [], request, parent)
        record = leaf["report"]
        read_only(record)
        require(record["baseline_commit"] == case["commit"] and record["parent_sha256"] == parent
                and record["sequence"] == len(reads) + 1 and record["input_sha256"] == contract_sha, "fragment is not bound to the preceding actual read")
        fragment, = record["fragments"]
        body = fragment["text"].encode()
        full = git(repo, "show", case["commit"] + ":" + target["path"])
        require((fragment["path"], fragment["offset"], fragment["blob_id"])
                == (target["path"], target["offset"], expected["blob"])
                and 0 < len(body) <= target["length"]
                and body == full[target["offset"]:target["offset"] + len(body)]
                and digest(body) == fragment["excerpt_sha256"], "fragment is not the frozen source slice")
        visible = fragment["text"][:policy["display_chars"]]
        require(all(marker in visible for marker in expected["markers"]), "default displayed fragment misses behavior")
        if case["fallback"] and expected["role"] == "be":
            require("if (ordinal < 0)" not in visible and "rfind" not in visible,
                    "default fragment selected the private diagnostic branch")
        cost = record["round_read_bytes"]
        cumulative += cost
        require(type(cost) is int and len(body) <= cost <= expected["round_read_limit"]
                and record["cumulative_read_bytes"] == cumulative, "fragment physical byte budget differs")
        parent = leaf["sha256"]
        reads.append({"role": expected["role"], "request": target, "blob": fragment["blob_id"],
                      "slice_sha256": digest(body), "returned_bytes": len(body), "displayed_chars": len(visible),
                      "physical_bytes": cost})
    if policy["profile"] == HANDOFF_PROFILE and case_id == "68716":
        resumed = call("resume", [])
        require(f"Verified first-pass SHA-256: {first_sha}" in resumed
                and "--source-sha256 " + first_sha in resumed, "resume lost the first-pass binding")
        restored = call("restored-status", ["--source-report", str(first_path), "--source-sha256", first_sha, "--summary-only"])
        require(restored["source_report_sha256"] == first_sha and restored["read_only"] is True
                and restored["cost"]["completed_rounds"] == len(reads),
                "reopened investigation differs from the sealed handoff")
        chain = call("fragment-status", [])
        require(chain["parent_sha256"] == parent and chain["completed_rounds"] == len(reads),
                "reopened fragment chain does not end at the last read")
    require(len(reads) == policy["max_reads"], "two actual default reads required")
    return {"activity": activity, "reads": reads, "physical_bytes": cumulative, "helper_fallback": case["fallback"]}


class Calls:
    """Run normal installed CLI actions or read their retained streams in the same order."""

    def __init__(self, case_id, case, directory, installed=None, refs=None):
        self.case = case
        self.case_id = case_id
        self.directory = directory / case_id
        self.installed = installed
        self.expected = refs
        self.refs = {}
        self.workspace = self.directory / "workspace"
        if installed:
            self.directory.mkdir()
            self.inputs = self.workspace / "inputs" / case_id
            self.inputs.mkdir(parents=True)

    def __call__(self, label, tail, material=None, parent=None):
        path = self.directory / (label + ".json")
        stderr = self.directory / (label + ".stderr")
        command = self.directory / (label + "-command.json")
        if self.installed:
            argv = [sys.executable, "-IB", "-c", BOOTSTRAP, str(self.installed)]
            if label == "bootstrap":
                question = self.inputs / self.case["input_name"]
                question.write_bytes(material)
                args = [label, *tail, "--evidence", str(question)]
            elif label == "resume":
                args = ["tasks", "resume"]
            elif label == "restored-status":
                args = ["replay", "investigation-status", *tail]
            elif label.startswith("inspect-"):
                request = self.inputs / (label + "-request.json")
                write(request, material)
                args = ["replay", "inspect-fragments", "--request", str(request)]
                if parent:
                    args.extend(["--parent-sha256", parent])
            else:
                args = ["replay", label, *tail]
            if label == "investigate-v2":
                path = self.inputs / "investigate-v2.json"
            argv.extend([*args, "--workspace", str(self.workspace), "--run-id", self.case_id])
            env = {key: value for key, value in os.environ.items()
                   if not key.startswith(("CIRRODATA_", "PYTHON", "GIT_"))}
            env["CIRRODATA_SKILLS_ROOT"] = str(self.installed / "share/cirrodata-skills")
            proc = subprocess.run(argv, cwd=self.directory, env=env, capture_output=True, timeout=240)
            path.write_bytes(proc.stdout)
            stderr.write_bytes(proc.stderr)
            write(command, {"argv": argv, "exit": proc.returncode})
            require(proc.returncode == 0, f"{self.case_id} {label} failed (see {stderr})")
        elif label == "investigate-v2":
            path = self.workspace / "inputs" / self.case_id / "investigate-v2.json"
        require(not any(p.is_symlink() for p in (path, stderr, command)),
                "release replay streams and commands must be regular files")
        require(load(command)["exit"] == 0, "retained CLI command did not succeed")
        recorded = {"stdout_sha256": sha256(path), "stderr_sha256": sha256(stderr),
                    "command_sha256": sha256(command)}
        if label == "bootstrap":
            contract = self.workspace / "runs" / self.case_id / "repair-cycle-input.json"
            require(not contract.is_symlink(), "bootstrap contract must be a regular file")
            recorded["contract_sha256"] = sha256(contract)
        if not self.installed:
            require(recorded == self.expected[label], f"retained {self.case_id} {label} stream digest mismatch")
        self.refs[label] = recorded
        if label == "bootstrap":
            # This command prints a validation receipt followed by a human-readable path.
            require(b"\nRepair-cycle input ready: " in path.read_bytes(), "bootstrap did not publish its input")
            return load(contract), recorded["contract_sha256"]
        if label == "resume":
            return path.read_text()
        value = load(path)
        return (value, path) if label == "investigate-v2" else value


def collect(policy, sources, output, *, installed=None, archived=None):
    cases = policy["cases"]
    require(isinstance(sources, dict) and set(sources) == set(cases), "the same thirteen replay inputs are required")

    def run(cid):
        case = cases[cid]
        try:
            source = source_material(case, sources[cid])
            calls = Calls(cid, case, output, installed, None if archived is None else archived[cid])
            measured = observe(cid, case, policy, source, calls)
            if archived is not None:
                require(calls.refs == archived[cid], "unexpected retained CLI stages")
            return cid, measured, calls.refs
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            raise ValueError(f"{cid}: {exc}") from exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(run, cases))
    return {cid: value for cid, value, _ in rows}, {cid: refs for cid, _, refs in rows}


def replay(policy, sources, output, wheel, expected_sha):
    with TemporaryDirectory(prefix="cirro-fragment-wheel-") as temp:
        tmp = Path(temp)
        copied = tmp / wheel.name
        shutil.copyfile(wheel, copied)
        require(sha256(copied) == expected_sha, "wheel changed before isolated install")
        installed = tmp / "installed"
        proc = subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                               "install", "--no-index", "--no-deps", "--target", str(installed), str(copied)],
                              capture_output=True, timeout=120)
        (output / "install.stdout").write_bytes(proc.stdout)
        (output / "install.stderr").write_bytes(proc.stderr)
        require(proc.returncode == 0, "exact wheel offline installation failed")
        if policy["profile"] == HANDOFF_PROFILE:
            from evaluation.agent_installation_quality import check
            check(installed, output)
        return collect(policy, sources, output, installed=installed)


def source_locators(sources, base):
    return {cid: {key: str((base / path).resolve()) for key, path in paths.items()} for cid, paths in sources.items()}


def capture(root, paths, sources_path, run_path, jobs_path, output):
    failures = validate_archive(*(paths[key] for key in ARTIFACTS), root)
    require(not failures, "; ".join(failures))
    run, jobs = load(run_path), load(jobs_path)
    subject = candidate(root, paths, run, jobs)
    policy = locked_cases(root)
    output.mkdir(parents=True)
    sources = source_locators(load(sources_path), sources_path.parent)
    observed, streams = replay(policy, sources, output, paths["wheel"], subject["artifacts"]["wheel"])
    proof = {"profile": policy["profile"], "policy_sha256": LOCK_SHA, "subject": subject, "sources": sources,
             "ci_run": run, "ci_jobs": jobs, "observations": observed, "streams": streams}
    if policy["profile"] == HANDOFF_PROFILE:
        proof["agent_installation_sha256"] = sha256(output / "agent-installation.json")
    write(output / "proof.json", proof)
    return output / "proof.json"


def verify(root, plan_path, paths):
    def verify_bound(profile):
        plan = yaml.safe_load(plan_path.read_bytes())
        require(plan.get("product_version") == (root / "VERSION").read_text().strip() and plan.get("fragment_quality_policy") == profile,
                "release requires its frozen fragment quality policy")
        ref = plan.get("fragment_quality")
        require(isinstance(ref, dict) and set(ref) == {"path", "sha256"},
                "release requires a hash-bound fragment_quality proof")
        require(paths is not None, "fragment quality needs the four actual release assets")
        proof_path = plan_path.parent / ref["path"]
        raw = proof_path.read_bytes()
        require(digest(raw) == ref["sha256"], "fragment quality proof hash differs")
        proof = unique_json(raw)
        require(proof["profile"] == profile and proof["policy_sha256"] == LOCK_SHA,
                "fragment quality proof selected a different policy")
        subject = candidate(root, paths, proof["ci_run"], proof["ci_jobs"])
        require(plan.get("candidate_binding") == subject["candidate_binding"]
                and proof["subject"] == subject, "old or different candidate/asset quality receipt")
        policy = locked_cases(root)
        if profile == HANDOFF_PROFILE:
            from evaluation.agent_installation_quality import validate as validate_agent_matrix
            validate_agent_matrix(load(proof_path.parent / "agent-installation.json"))
            require(proof["agent_installation_sha256"] == sha256(proof_path.parent / "agent-installation.json"),
                    "archived Agent installation matrix differs")
        sources = source_locators(proof["sources"], proof_path.parent)
        kept, streams = collect(policy, sources, proof_path.parent, archived=proof["streams"])
        require(kept == proof["observations"] and streams == proof["streams"], "retained raw receipts differ")
        with TemporaryDirectory(prefix="cirro-fragment-cold-") as temp:
            fresh, _ = replay(policy, sources, Path(temp), paths["wheel"], subject["artifacts"]["wheel"])
        require(fresh == kept, "fragment quality differs from cold replay of the actual candidate wheel")
        nine = [fresh[cid] for cid, case in policy["cases"].items() if case["kind"] == "nine"]
        return {"subject": subject, "proof_sha256": ref["sha256"], "cold_replayed": True,
                "case_count": len(fresh), "fragment_cases": len(fresh) - len(nine),
                "nine_case_regression": {"cases": len(nine), "complete": sum(r["complete_hit"] for r in nine),
                                         "unrelated": sum(r["unrelated"] for r in nine),
                                         "files": sum(r["files"] for r in nine)}}

    profile = None
    try:
        profile = release_profile(root)
        return {**verify_bound(profile), "status": "passed", "profile": profile, "errors": []}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, zipfile.BadZipFile,
            yaml.YAMLError, subprocess.SubprocessError) as exc:
        return {"status": "blocked", "profile": profile, "errors": [str(exc)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("capture", "verify"):
        sub = commands.add_parser(command)
        sub.add_argument("--root", type=Path, default=Path.cwd())
        for key in ARTIFACTS:
            sub.add_argument("--" + key, type=Path, required=True)
        if command == "capture":
            for key in ("sources", "ci-run", "ci-jobs", "output"):
                sub.add_argument("--" + key, type=Path, required=True)
        else:
            sub.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args()
    paths = {key: getattr(args, key).resolve() for key in ARTIFACTS}
    if args.command == "capture":
        proof = capture(args.root.resolve(), paths, args.sources, args.ci_run, args.ci_jobs, args.output.resolve())
        print(json.dumps({"path": str(proof), "sha256": sha256(proof)}, indent=2))
        return 0
    errors = validate_archive(*(paths[key] for key in ARTIFACTS), args.root)
    result = {"status": "blocked", "errors": errors} if errors else verify(args.root, args.plan, paths)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
