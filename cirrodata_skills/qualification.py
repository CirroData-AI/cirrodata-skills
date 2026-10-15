"""Read-only branch inspection, replay preparation, and portable evidence exports."""
from __future__ import annotations

import hashlib
import io
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

import jsonschema
import yaml

from .repair_cycle_bootstrap import atomic_write, now_iso, run_git, sha256_file


class QualificationError(RuntimeError):
    pass


def selected_overlay(root: Path, overlays: dict, branch: str, commit: str) -> dict:
    """Use the bundled selector without depending on a top-level scripts package."""
    spec = importlib.util.spec_from_file_location("cirrodata_branch_rules", root / "scripts/localization_rules.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.branch_overlay(overlays, branch, commit) or {"mappings": []}
    except ValueError as exc:
        raise QualificationError(str(exc)) from exc


def document(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise QualificationError(f"cannot read structured evidence: {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise QualificationError(f"expected an object: {path}")
    return value


def validate_document(root: Path, path: Path, schema: str) -> dict[str, Any]:
    value = document(path)
    try:
        jsonschema.Draft202012Validator(document(root / "schemas" / schema)).validate(value)
    except jsonschema.ValidationError as exc:
        raise QualificationError(f"invalid {path.name}: {exc.message}") from exc
    return value


def safe_file(root: Path, relative: str) -> Path:
    value = PurePosixPath(relative)
    if value.is_absolute() or ".." in value.parts or not value.parts or "\\" in relative or value.as_posix() != relative:
        raise QualificationError(f"unsafe relative path: {relative}")
    path = root / relative
    if any(parent.is_symlink() for parent in (path, *path.parents) if parent != root.parent):
        raise QualificationError(f"symlink is not allowed: {relative}")
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise QualificationError(f"file is missing or outside root: {relative}")
    return path


def inspect_branch(root: Path, repo: Path, branch: str, base_ref: str, deployment: str,
                   baseline_policy: str = "release") -> dict[str, Any]:
    if baseline_policy not in {"release", "selected-ref"}:
        raise QualificationError("unknown baseline policy")
    catalog = validate_document(root, root / "knowledge-map/branch-capabilities.yaml", "branch-capabilities.schema.json")
    overlays = validate_document(root, root / "knowledge-map/branch-overlays.yaml", "branch-overlays.schema.json")
    profile = catalog["branches"].get(branch)
    if profile is None:
        raise QualificationError(f"BRANCH_UNREGISTERED: {branch}; select a registered branch")
    head = run_git(repo, "rev-parse", "HEAD")
    base = run_git(repo, "rev-parse", "--verify", f"{base_ref}^{{commit}}")
    dirty = run_git(repo, "status", "--porcelain=v1")
    blockers = []
    release_match = base == profile["source_commit"]
    if head != base or (baseline_policy == "release" and not release_match):
        blockers.append({"code": "BRANCH_BASELINE_MISMATCH", "action": f"use an isolated checkout at {profile['source_commit']}"})
    if dirty:
        blockers.append({"code": "REPOSITORY_DIRTY", "action": "use a clean isolated Doris worktree"})
    current_platform = platform.system().lower()
    if current_platform == "darwin":
        current_platform = "macos"
    if current_platform not in profile["platforms"]:
        blockers.append({"code": "PLATFORM_UNDECLARED", "action": "review this platform's toolchain and declare inspection support; qualification requires separate evidence"})
    if deployment not in profile["deployment_modes"]:
        blockers.append({"code": "DEPLOYMENT_UNQUALIFIED", "action": "select a declared deployment mode"})
    java = Path(os.environ["JAVA_HOME"]) / "bin/java" if os.environ.get("JAVA_HOME") else None
    result = subprocess.run([str(java), "-version"], capture_output=True, text=True, check=False) if java and java.is_file() else None
    match = re.search(r'version "(\d+)', (result.stderr + result.stdout) if result else "")
    java_major = int(match[1]) if match and result.returncode == 0 else None
    if java_major != profile["toolchain"]["java_major"]:
        blockers.append({"code": "JAVA_TOOLCHAIN_MISMATCH", "action": f"set JAVA_HOME to JDK {profile['toolchain']['java_major']}"})
    rules = document(root / "knowledge-map/localization-rules.yaml")["rules"]
    rule_map = {item["id"]: item for item in rules}
    release_overlay = overlays["branches"].get(branch, {"mappings": []})
    if release_overlay.get("source_commit", base) != profile["source_commit"]:
        raise QualificationError("overlay and capability baseline differ")
    overlay = selected_overlay(root, overlays, branch, base)
    seen = set()
    domains = {domain: {"repository_checked": "pending", "manifest_validated": "pending",
                        "tests_executed": "pending", "repair_closed": "pending", "mappings": []}
               for domain in profile["domains"]}
    for mapping in overlay["mappings"]:
        rule_id = mapping["rule_id"]
        if rule_id in seen:
            raise QualificationError(f"BRANCH_MAPPING_AMBIGUOUS: {rule_id}")
        seen.add(rule_id)
        if rule_id not in rule_map or mapping["domain"] not in domains:
            raise QualificationError(f"BRANCH_RULE_UNKNOWN: {rule_id}")
        shared_rule = rule_map[rule_id]
        rule = {**shared_rule, **mapping}
        paths = [item["path"] for field in ("production_candidates", "test_candidates") for item in rule[field]]
        missing = []
        for relative in paths:
            try:
                safe_file(repo, relative)
            except QualificationError:
                missing.append(relative)
        domains[mapping["domain"]]["mappings"].append({"rule_id": rule_id, "paths": paths, "missing_paths": missing,
            "mapping_commit": overlay.get("source_commit", profile["source_commit"]),
            "overrides": {field: {"shared": shared_rule.get(field, []), "selected": mapping[field]}
                          for field in ("production_candidates", "test_candidates", "review_context") if field in mapping},
            "qualification_gap": "Manifest, runtime tests and repair closure require separate bound run evidence."})
        if missing:
            blockers.append({"code": "BRANCH_PATH_MISSING", "rule_id": rule_id, "paths": missing,
                             "action": "review the branch overlay; do not expand editable scope"})
    for value in domains.values():
        if value["mappings"] and not any(item["missing_paths"] for item in value["mappings"]) and head == base and not dirty and (baseline_policy == "selected-ref" or release_match):
            value["repository_checked"] = "passed"
    if not overlay["mappings"]:
        blockers.append({"code": "BRANCH_MAPPING_PENDING", "action": "review and declare this branch's domain mappings"})
    return {"schema_version": "cirrodata.branch-inspection/v1", "generated_at": now_iso(),
            "status": "blocked" if blockers else "checked", "branch": branch, "profile": profile,
            "repository": {"head": head, "base_commit": base, "clean": not bool(dirty),
                           "baseline_policy": baseline_policy, "release_baseline_match": release_match,
                           "mapping_commit": overlay.get("source_commit", profile["source_commit"]),
                           "mapping_purpose": overlay.get("purpose", "release_mapping")},
            "environment": {"platform": current_platform, "deployment_mode": deployment, "java_major": java_major},
            "domains": domains, "blockers": blockers, "qualification_promoted": False}


def prepare_scenario(root: Path, pack: Path, repo: Path, workspace: Path, run_id: str) -> Path:
    """Freeze reviewed scenario files and instructions; no commands are executed."""
    from .repair_cycle_bootstrap import RUN_ID_PATTERN
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise QualificationError("invalid RUN_ID")
    scenario = validate_document(root, pack, "replay-scenario.schema.json")
    profile = validate_document(root, root / "knowledge-map/branch-capabilities.yaml", "branch-capabilities.schema.json")["branches"].get(scenario["branch"])
    if profile is None or scenario["domain"] not in profile["domains"]:
        raise QualificationError("scenario branch/domain is unregistered")
    if run_git(repo, "rev-parse", "HEAD") != scenario["baseline_commit"] or run_git(repo, "status", "--porcelain=v1"):
        raise QualificationError("scenario requires its exact clean baseline checkout")
    workspace = workspace.resolve()
    repo = repo.resolve()
    if workspace.is_relative_to(root.resolve()) or workspace.is_relative_to(repo) or repo.is_relative_to(workspace):
        raise QualificationError("scenario workspace must be separate from control plane and Doris")
    destination = workspace / "inputs" / run_id
    if destination.exists():
        raise QualificationError("scenario input already exists; choose a new RUN_ID")
    files = {item["path"]: safe_file(pack.parent.resolve(), item["path"]) for item in scenario["files"]}
    if "scenario.json" in files:
        raise QualificationError("scenario.json is reserved for the frozen scenario contract")
    if len(files) != len(scenario["files"]):
        raise QualificationError("duplicate scenario file")
    for item in scenario["files"]:
        if sha256_file(files[item["path"]]) != item["sha256"]:
            raise QualificationError(f"scenario checksum mismatch: {item['path']}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "input"
        stage.mkdir()
        for relative, source in files.items():
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        atomic_write(stage / "scenario.json", scenario)
        stage.rename(destination)
    return destination / "scenario.json"


def assess_run(root: Path, workspace: Path, run_id: str, branch: str, domain: str) -> dict[str, Any]:
    """Derive observed qualification from existing strict run gates, never from declarations."""
    from .repair_cycle_bootstrap import RUN_ID_PATTERN, verify_contract
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise QualificationError("invalid RUN_ID")
    run_dir = workspace.resolve() / "runs" / run_id
    contract = document(safe_file(run_dir, "repair-cycle-input.json"))
    bootstrap_gate = subprocess.run([sys.executable, str(root / "scripts/validate_artifact_contract.py"),
        "--schema-dir", str(root / "schemas"), "--run-dir", str(run_dir), "--strict", "--profile", "bootstrap"],
        capture_output=True, text=True)
    if bootstrap_gate.returncode:
        raise QualificationError("qualification requires a valid bound bootstrap contract")
    plan = document(safe_file(run_dir, "patch-plan.json"))
    profile = validate_document(root, root / "knowledge-map/branch-capabilities.yaml", "branch-capabilities.schema.json")["branches"].get(branch)
    if not profile or domain not in profile["domains"] or plan.get("task", {}).get("target_branch") != branch:
        raise QualificationError("run branch/domain does not match a registered qualification scope")
    repo = Path(contract["repository"]["path"])
    base = contract["repository"]["base_sha"]
    # A historical base must belong to the declared release ancestry.
    result = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", base, profile["source_commit"]], capture_output=True)
    if result.returncode:
        raise QualificationError("run baseline is not an ancestor of the declared release commit")
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=str(repo),
                    base_ref=contract["repository"]["base_ref"], allow_post_execution=True,
                    allow_descendant_head=True)
    overlays = document(root / "knowledge-map/branch-overlays.yaml")
    selected = selected_overlay(root, overlays, branch, base)
    mappings = selected.get("mappings", [])
    allowed_ids = {item["rule_id"] for item in mappings if item["domain"] == domain}
    selected_ids = {item["id"] for item in plan.get("candidate_root_causes", [])}
    if not selected_ids or not selected_ids.issubset(allowed_ids):
        raise QualificationError("selected rules are outside the branch/domain mapping")
    def gate(name: str) -> bool:
        checked = subprocess.run([sys.executable, str(root / "scripts/validate_artifact_contract.py"),
            "--schema-dir", str(root / "schemas"), "--run-dir", str(run_dir), "--strict", "--profile", name],
            capture_output=True, text=True)
        return checked.returncode == 0
    manifest = gate("patch-ready")
    tests_passed = False
    test_path = run_dir / "test-runs/test-execution-report.json"
    if manifest and test_path.is_file() and gate("test-runtime-ready"):
        checked = subprocess.run([sys.executable, str(root / "scripts/validate_artifact_contract.py"),
            "--schema-dir", str(root / "schemas"), str(test_path)], capture_output=True, text=True)
        if checked.returncode == 0:
            report = document(test_path)
            edit_manifest = document(run_dir / "patch-apply/patch-edit-manifest.json")
            metadata = report.get("artifact_metadata", {})
            tests_passed = metadata.get("lineage_status") == "bound" and metadata.get("run_id") == run_id and executed_tests_passed(report, edit_manifest, run_dir, repo)
            if tests_passed and branch == "branch-4.1":
                from .runtime_diagnostics import verified_topology_report
                runtime = document(run_dir / "test-runtime/test-runtime-preflight.json")
                tests_passed = verified_topology_report(runtime, base)
    verified = manifest and gate("patch-verified")
    closed = tests_passed and verified and gate("run-closed")
    return {"schema_version": "cirrodata.branch-assessment/v1", "generated_at": now_iso(),
            "branch": branch, "domain": domain, "baseline_commit": base,
            "baseline_purpose": selected.get("purpose", "release_baseline" if base == profile["source_commit"] else "selected_ref"),
            "run_fingerprint": hashlib.sha256(run_id.encode()).hexdigest(),
            "levels": {"repository_checked": "passed", "manifest_validated": "passed" if manifest else "pending",
                       "tests_executed": "passed" if tests_passed else "pending", "repair_closed": "passed" if closed else "pending"},
            "claim": "observed run qualification only; no whole-branch or held-out claim"}


def executed_tests_passed(report: dict, manifest: dict, run_dir: Path, repo: Path) -> bool:
    required = set(manifest.get("required_tests") or [])
    results = report.get("results") or []
    if not required or report.get("dry_run") is not False or report.get("preflight_only") is not False:
        return False
    if Path(report.get("repo_dir", "")).resolve() != repo.resolve() or report.get("summary", {}).get("status") != "passed":
        return False
    if {item.get("path") for item in results} != required or len(results) != len(required):
        return False
    for item in results:
        if item.get("status") != "passed" or item.get("returncode") != 0 or not item.get("command"):
            return False
        log = Path(item.get("log_file", ""))
        if not log.is_file() or log.is_symlink() or not log.resolve().is_relative_to(run_dir.resolve()):
            return False
    return True


def export_evidence(run_dir: Path, output: Path, selected: list[str], redactions: list[str]) -> dict[str, Any]:
    """Export explicitly selected UTF-8 files as non-authoritative redacted copies."""
    original_run_dir = str(run_dir)
    run_dir = run_dir.resolve()
    output = output.resolve()
    if output.exists() or output.is_relative_to(run_dir):
        raise QualificationError("evidence output must be new and outside the run")
    if not selected or len(selected) > 1000 or len(set(selected)) != len(selected):
        raise QualificationError("select unique report/log paths explicitly")
    files = []
    payloads = {}
    terms = sorted(set([original_run_dir, str(run_dir), str(Path.home()), *redactions]), key=len, reverse=True)
    for relative in selected:
        source = safe_file(run_dir, relative)
        if source.stat().st_size > 16 * 1024 * 1024:
            raise QualificationError("evidence file exceeds 16 MiB")
        raw = source.read_bytes()
        text = raw.decode("utf-8")
        for term in terms:
            if term:
                text = text.replace(term, "<redacted>")
        text = re.sub(r'''(?i)((?:password|passwd|authorization|access_token|secret)["']?\s*[:=]\s*)(["'])(.*?)\2''', r'\1\2<redacted>\2', text)
        text = re.sub(r'(?im)(authorization\s*:\s*)[^\r\n]+', r'\1<redacted>', text)
        text = re.sub(r'(?i)(password|passwd|authorization|access_token|secret)([\s"\x27:=]+)([^\s,;"\x27]+)', r'\1\2<redacted>', text)
        data = text.encode("utf-8")
        name = f"evidence/{len(files):03d}.txt"
        payloads[name] = data
        files.append({"path": name, "source_sha256": hashlib.sha256(raw).hexdigest(),
                      "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)})
    manifest = {"schema_version": "cirrodata.evidence-archive/v1", "generated_at": now_iso(),
                "authoritative": False, "redaction_review_required": True, "files": files}
    payloads["archive-manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=output.parent)
    os.close(fd)
    try:
        with tarfile.open(temporary, "w:gz") as archive:
            for name, data in payloads.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = 0o600
                archive.addfile(info, io.BytesIO(data))
        os.link(temporary, output)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return {"archive": str(output), "sha256": sha256_file(output), "file_count": len(files),
            "authoritative": False, "redaction_review_required": True}


def verify_archive(path: Path) -> dict[str, Any]:
    try:
        return _verify_archive(path)
    except (OSError, tarfile.TarError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise QualificationError(f"invalid evidence archive: {exc}") from exc


def _verify_archive(path: Path) -> dict[str, Any]:
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        names = [item.name for item in members]
        if len(members) > 1001 or len(set(names)) != len(names) or any(not item.isfile() or item.size > 16 * 1024 * 1024 for item in members):
            raise QualificationError("invalid evidence archive members")
        if "archive-manifest.json" not in names:
            raise QualificationError("evidence archive has no manifest")
        manifest = json.loads(archive.extractfile("archive-manifest.json").read())
        if manifest.get("schema_version") != "cirrodata.evidence-archive/v1" or manifest.get("authoritative") is not False or manifest.get("redaction_review_required") is not True:
            raise QualificationError("unsupported or authoritative evidence archive")
        expected = {item["path"] for item in manifest["files"]}
        if len(expected) != len(manifest["files"]) or set(names) != expected | {"archive-manifest.json"}:
            raise QualificationError("evidence inventory differs from archive members")
        for item in manifest["files"]:
            if not re.fullmatch(r"[a-f0-9]{64}", str(item.get("source_sha256", ""))) or not re.fullmatch(r"[a-f0-9]{64}", str(item.get("sha256", ""))):
                raise QualificationError("invalid evidence source/copy hash")
            if not re.fullmatch(r"evidence/\d{3}\.txt", item["path"]):
                raise QualificationError("unsafe evidence archive path")
            data = archive.extractfile(item["path"]).read()
            if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise QualificationError("evidence checksum mismatch")
    return {"status": "passed", "file_count": len(expected), "sha256": sha256_file(path), "authoritative": False}
