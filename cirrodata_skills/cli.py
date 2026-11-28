"""Locate and operate an installed CirroData control-plane bundle."""

from __future__ import annotations

import argparse
import json
import os
import site
import shlex
import subprocess
import sys
import time
from pathlib import Path
from typing import Sequence

from . import __version__
from .doctor import PROFILE_HOME_VARIABLES, build_report as build_doctor_report
from .issue_intake import (
    EVIDENCE_KINDS, PROBLEM_TYPES, VALIDATION_PURPOSES, IntakeError, check_draft,
    configure_project, draft_root, list_tasks, require_run_id, read_draft,
    read_explicit_text, read_project, save_draft, task_diagnostic,
)
from .repair_cycle_bootstrap import BootstrapError, create_contract, read_contract, sha256_file, verify_contract
from .run_status import StatusError, build_status
from .qualification import QualificationError, inspect_branch, assess_run, prepare_scenario, export_evidence, verify_archive
from .replay_workflow import replay_status, advance_arguments, record_advance, explain_run, diagnose_run, qualification_summary, configure_runtime
from . import evaluation_registry, first_pass_handoff
from .localization_investigation import investigate_run


ROOT_MARKERS = ("Makefile", "scripts/candidate_cycle.py", "skills/skill-product.yaml")
INSTALL_RUNTIMES = ("codex", "hermes", "claude-code", "generic")


def install_profiles() -> dict[str, tuple[Path, str]]:
    home = Path.home()
    defaults = {"codex": home / ".codex", "hermes": home / ".hermes", "claude-code": home / ".claude"}
    if sys.platform == "win32":
        appdata = os.environ.get("LOCALAPPDATA", "").strip()
        defaults["hermes"] = (Path(appdata) if appdata else home / "AppData" / "Local") / "hermes"
    profiles = {}
    for runtime, default in defaults.items():
        configured = os.environ.get(PROFILE_HOME_VARIABLES[runtime], "").strip()
        root = Path(configured).expanduser() if configured else default
        profiles[runtime] = (root / "skills", "symlink" if runtime == "codex" else "copy")
    return profiles


class CliError(RuntimeError):
    pass


def is_bundle_root(path: Path) -> bool:
    return path.is_dir() and all((path / marker).exists() for marker in ROOT_MARKERS)


def candidate_roots() -> list[Path]:
    candidates: list[Path] = []
    configured = os.environ.get("CIRRODATA_SKILLS_ROOT")
    if configured:
        candidates.append(Path(configured).expanduser())
    source_root = Path(__file__).resolve().parent.parent
    candidates.append(source_root)
    candidates.append(source_root / "share" / "cirrodata-skills")
    user_base = site.getuserbase()
    if user_base:
        candidates.append(Path(user_base) / "share" / "cirrodata-skills")
    candidates.append(Path(sys.prefix) / "share" / "cirrodata-skills")
    candidates.append(Path(sys.base_prefix) / "share" / "cirrodata-skills")
    return candidates


def control_plane_root() -> Path:
    checked: list[str] = []
    for candidate in candidate_roots():
        resolved = candidate.resolve()
        if str(resolved) in checked:
            continue
        checked.append(str(resolved))
        if is_bundle_root(resolved):
            return resolved
    raise CliError("CirroData control-plane bundle was not found; checked: " + ", ".join(checked))


def workspace_paths(workspace: Path) -> tuple[Path, Path]:
    workspace = workspace.expanduser().resolve()
    return workspace / "runs", workspace / "repo-index"


def run_command(command: Sequence[str]) -> int:
    return subprocess.run(list(command), check=False).returncode


def validate_control_contract(path: Path, label: str) -> None:
    root = control_plane_root()
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "validate_artifact_contract.py"),
         "--schema-dir", str(root / "schemas"), str(path)],
        text=True, capture_output=True, check=False,
    )
    if result.returncode:
        raise CliError(f"{label} failed schema validation: {path}")


def command_root(args: argparse.Namespace) -> int:
    root = control_plane_root()
    if args.json:
        print(json.dumps({"root": str(root), "version": __version__}, indent=2))
    else:
        print(root)
    return 0


def command_validate(_: argparse.Namespace) -> int:
    root = control_plane_root()
    return run_command([sys.executable, str(root / "scripts" / "validate_skill_product.py"), "--root", str(root)])


def command_make(args: argparse.Namespace) -> int:
    root = control_plane_root()
    workspace = Path(args.workspace)
    runs_root, index_dir = workspace_paths(workspace)
    runs_root.mkdir(parents=True, exist_ok=True)
    index_dir.mkdir(parents=True, exist_ok=True)
    make_args = list(args.make_args)
    run_id = next((value.split("=", 1)[1] for value in make_args if value.startswith("RUN_ID=")), "")
    if run_id and (runs_root / run_id / "repair-cycle-input.json").is_file():
        if {
            "cirrodata-patch-ready-flow",
            "cirrodata-patch-plan",
            "cirrodata-reviewed-patch-ready",
        }.intersection(make_args):
            from .bound_issue_source import declared_task_type

            contract = json.loads(
                (runs_root / run_id / "repair-cycle-input.json").read_bytes()
            )
            original_type = declared_task_type(workspace.resolve(), contract)
            if original_type:
                supplied = [
                    arg.partition("=")[2]
                    for arg in make_args
                    if arg.startswith("TASK_TYPE=")
                ]
                if supplied and supplied != [original_type]:
                    raise CliError(
                        "TASK_TYPE differs from the original versioned issue input"
                    )
                if not supplied:
                    make_args.append("TASK_TYPE="+original_type)
        make_args.extend([
            "REQUIRE_REPAIR_BOOTSTRAP=1",
            f"CIRRODATA_WORKSPACE={workspace.expanduser().resolve()}",
        ])
    command = [
        "make",
        "-C",
        str(root),
        f"PYTHON={sys.executable}",
        f"RUNS_ROOT={runs_root}",
        f"INDEX_DIR={index_dir}",
        *make_args,
    ]
    return run_command(command)


def published_skill_names(root: Path) -> list[str]:
    import yaml

    product = yaml.safe_load((root / "skills" / "skill-product.yaml").read_text(encoding="utf-8"))
    names = list(product.get("public_entries") or []) + list(product.get("compatibility_entries") or [])
    if not names or not all(isinstance(name, str) for name in names):
        raise CliError("installed skill-product.yaml does not contain a valid skill inventory")
    return names


def command_install_skills(args: argparse.Namespace) -> int:
    root = control_plane_root()
    if args.runtime == "generic":
        if not args.target:
            raise CliError("--target is required when --runtime generic is selected")
        default_target, default_mode = Path(args.target), "copy"
    else:
        default_target, default_mode = install_profiles()[args.runtime]
    target = Path(args.target or default_target).expanduser().resolve()
    mode = default_mode if args.mode == "auto" else args.mode
    from .skill_install import install

    installed = published_skill_names(root)
    sources = {name: (root / "skills" / name).resolve() for name in installed}

    def prepare_copy(destination):
        prepare_agent_entry(destination / "SKILL.md", args.runtime)
        (destination / ".cirrodata-install.json").write_text(
            json.dumps({"product_version": __version__, "runtime": args.runtime, "mode": mode}, indent=2) + "\n",
            encoding="utf-8",
        )

    try:
        recover = getattr(args, "recover", False)
        install(target, sources, mode=mode, force=args.force, prepare_copy=prepare_copy, recover_only=recover)
        if recover:
            print(f"Skill installation recovery complete: {target}")
            return 0
    except (OSError, ValueError) as exc:
        raise CliError(str(exc)) from exc
    print(
        f"Installed {len(installed)} CirroData Skills into {target} "
        f"(runtime={args.runtime}, mode={mode})"
    )
    for name in installed:
        print(f"- {name}")
    return 0


def prepare_agent_entry(skill_md: Path, runtime: str) -> None:
    import yaml

    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise CliError(f"Skill has invalid frontmatter: {skill_md}")
    frontmatter_text, body = text[4:].split("\n---\n", 1)
    if runtime == "hermes":
        frontmatter = yaml.safe_load(frontmatter_text)
        if not isinstance(frontmatter, dict):
            raise CliError(f"Skill frontmatter must be an object: {skill_md}")
        metadata = frontmatter.setdefault("metadata", {})
        hermes = metadata.setdefault("hermes", {})
        hermes["requires_toolsets"] = ["terminal", "file", "skills"]
        frontmatter_text = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).rstrip()
    preflight = (
        "Before starting a task, run `cirrodata-skills --version` in the current Agent terminal. "
        f"The output must be exactly `cirrodata-skills {__version__}` for this installation. "
        "If the command is missing, fails, or reports another version, stop and put the "
        "matching installation's executable directory first on the current Agent terminal PATH. "
        "Repeat the check there before continuing. When running doctor, pass "
        f"`--agent-runtime {runtime}`. For generic installations or an install target outside the active profile, "
        f"also pass `--{runtime}-skills-root` with the directory where the entries were installed."
    )
    body = f"\n{preflight}\n\n{body.lstrip()}"
    skill_md.write_text(f"---\n{frontmatter_text}\n---\n{body}", encoding="utf-8")


def command_bootstrap(args: argparse.Namespace) -> int:
    path = create_contract(
        workspace_value=args.workspace,
        run_id=args.run_id,
        repo_value=args.repo,
        base_ref=args.base_ref,
        query=args.query,
        evidence_values=args.evidence,
        control_root_value=str(control_plane_root()),
    )
    root = control_plane_root()
    if run_command([sys.executable, str(root / "scripts" / "validate_artifact_contract.py"), "--schema-dir", str(root / "schemas"), str(path)]):
        raise CliError(f"generated repair-cycle input failed schema validation: {path}")
    print(f"Repair-cycle input ready: {path}")
    return 0


def command_bootstrap_check(args: argparse.Namespace) -> int:
    root = control_plane_root()
    path = Path(args.workspace).expanduser().resolve() / "runs" / args.run_id / "repair-cycle-input.json"
    if run_command([sys.executable, str(root / "scripts" / "validate_artifact_contract.py"), "--schema-dir", str(root / "schemas"), str(path)]):
        raise CliError(f"repair-cycle input failed schema validation: {path}")
    path = verify_contract(
        workspace_value=args.workspace,
        run_id=args.run_id,
        repo_value=args.repo,
        base_ref=args.base_ref,
    )
    print(f"Repair-cycle input valid: {path}")
    return 0


def print_summary(report: dict, *, json_output: bool) -> None:
    if json_output:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    print(f"Status: {report['status']}")
    if report.get("binding_check"):
        print(f"Binding check: {report['binding_check']}")
    if report.get("authoritative_stage"):
        print(f"Authoritative stage: {report['authoritative_stage']}")
    if report.get("completed_gates") is not None:
        gates = ", ".join(report.get("completed_gates") or []) or "none"
        print(f"Completed gates: {gates}")
    blockers = report.get("blockers")
    if isinstance(blockers, dict):
        flat = [f"{kind}: {item}" for kind, items in blockers.items() for item in items]
    else:
        flat = [str(item) for item in blockers or []]
    for blocker in flat:
        print(f"Blocker: {blocker}")
    for name, label in (("missing_fields", "Missing field"),
                        ("missing_classification", "Missing classification"),
                        ("missing_evidence", "Missing evidence")):
        for item in report.get(name) or []:
            print(f"{label}: {item}")
    if report.get("claim_boundary"):
        print(f"Claim boundary: {report['claim_boundary']}")
    if report.get("next_action"):
        print(f"Next action: {report['next_action']}")
    if report.get("next_command"):
        print(f"Next command: {report['next_command']}")
    if report.get("human_token") is not None:
        token = report["human_token"]
        print(f"Human token required: {str(bool(token.get('required'))).lower()} ({token.get('kind', 'none')})")
    if report.get("worktree_mutation_allowed") is not None:
        print(f"Doris worktree mutation allowed: {str(bool(report['worktree_mutation_allowed'])).lower()}")


def command_doctor(args: argparse.Namespace) -> int:
    root = control_plane_root()
    repo = Path(args.repo).expanduser().resolve() if args.repo else None
    runtime_root = Path(args.runtime_root).expanduser().resolve() if args.runtime_root else None
    regression_jar = Path(args.regression_jar).expanduser().resolve() if args.regression_jar else None
    profiles = install_profiles()
    if args.codex_skills_root:
        profiles["codex"] = (Path(args.codex_skills_root), "symlink")
    if args.hermes_skills_root:
        profiles["hermes"] = (Path(args.hermes_skills_root), "copy")
    if getattr(args, "claude_code_skills_root", None):
        profiles["claude-code"] = (Path(args.claude_code_skills_root), "copy")
    if args.generic_skills_root:
        profiles["generic"] = (Path(args.generic_skills_root), "copy")
    if args.agent_runtime == "generic" and "generic" not in profiles:
        raise CliError("--generic-skills-root is required when --agent-runtime generic is selected")
    report = build_doctor_report(
        root=root,
        version=__version__,
        skill_names=published_skill_names(root),
        install_profiles=profiles,
        agent_runtime=args.agent_runtime,
        repo=repo,
        base_ref=args.base_ref,
        runtime_root=runtime_root,
        regression_jar=regression_jar,
    )
    print_summary(report, json_output=args.json)
    return 0 if report["status"] == "ready" else 2


def command_status(args: argparse.Namespace) -> int:
    report = build_status(Path(args.workspace), args.run_id)
    print_summary(report, json_output=args.json)
    return 0


def command_project_configure(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    path = configure_project(args.workspace, args.repo, args.base_ref, replace=args.replace)
    validate_control_contract(path, "project config")
    print(f"Project config ready: {path}")
    return 0


def command_project_show(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = read_project(args.workspace)
    validate_control_contract(Path(args.workspace).expanduser().resolve() / "project.json", "project config")
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else
          f"Doris repository: {report['repository']}\nGit baseline: {report['base_ref']}")
    return 0


def command_issue_save(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    if args.description is not None and args.description_file is not None:
        raise IntakeError("choose --description or --description-file, not both")
    if args.reproduction is not None and args.reproduction_file is not None:
        raise IntakeError("choose --reproduction or --reproduction-file, not both")
    description = read_explicit_text(args.description_file) if args.description_file else args.description
    reproduction = read_explicit_text(args.reproduction_file) if args.reproduction_file else args.reproduction
    report = save_draft(
        args.workspace, args.run_id,
        fields={"description": description, "reproduction": reproduction,
                "actual": args.actual, "expected": args.expected, "version": args.doris_version},
        issue_ref=args.issue_ref, attachment_values=args.attachment,
        problem_type=args.problem_type, validation_purpose=args.validation_purpose,
        evidence_kinds=args.evidence_kind, replace_evidence_kinds=args.replace_evidence_kinds,
        update=args.issue_command == "update",
    )
    validate_control_contract(Path(report["draft"]), "issue draft")
    if args.bind:
        args.allow_incomplete = False
        return command_issue_bind(args)
    print_summary(report, json_output=args.json)
    return 0


def command_issue_check(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = check_draft(args.workspace, args.run_id)
    validate_control_contract(Path(report["draft"]), "issue draft")
    print_summary(report, json_output=args.json)
    return 0 if report["status"] == "ready_to_bind" else 2


def command_issue_bind(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = check_draft(args.workspace, args.run_id)
    validate_control_contract(Path(report["draft"]), "issue draft")
    if report["status"] == "input_drift":
        raise IntakeError("issue draft evidence drifted; do not bind it")
    draft = read_draft(args.workspace, args.run_id)
    if not draft["fields"]["description"].strip():
        raise IntakeError("problem description is required before binding")
    gaps = [
        *(f"field:{item}" for item in report["missing_fields"]),
        *(f"classification:{item}" for item in report["missing_classification"]),
        *(f"evidence:{item}" for item in report["missing_evidence"]),
    ]
    if gaps and not args.allow_incomplete:
        raise IntakeError("missing issue fields or evidence: " + ", ".join(gaps) +
                          "; complete it or explicitly use --allow-incomplete")
    project_file = Path(args.workspace).expanduser().resolve() / "project.json"
    project = read_project(args.workspace)
    validate_control_contract(project_file, "project config")
    input_root = draft_root(Path(args.workspace).expanduser().resolve(), args.run_id)
    evidence = [str(input_root / "issue.md")]
    evidence.extend(str(input_root / item["name"]) for item in draft["attachments"])
    path = create_contract(
        workspace_value=args.workspace, run_id=args.run_id,
        repo_value=project["repository"], base_ref=project["base_ref"],
        query=draft["fields"]["description"], evidence_values=evidence,
        control_root_value=str(control_plane_root()),
    )
    validate_control_contract(path, "generated repair-cycle input")
    print(f"Repair-cycle input ready: {path}")
    return 0


def command_tasks_list(args: argparse.Namespace) -> int:
    tasks = list_tasks(args.workspace)
    if getattr(args, "handoff", False):
        for task in tasks:
            command = shlex.join(["cirrodata-skills", "tasks", "resume", "--workspace",
                                  str(Path(args.workspace).expanduser().resolve()), "--run-id", task["run_id"]])
            print(f"{task['run_id']}  {task.get('summary') or ''}\n  {command}")
        if not tasks:
            print("No tasks in this workspace.")
        return 0
    if args.json:
        print(json.dumps(tasks, indent=2, ensure_ascii=False))
    else:
        for task in tasks:
            identity = task.get("issue_ref") or "-"
            summary = str(task.get("summary") or "").replace("\n", " ")
            print(
                f"{task['run_id']}\t{task['status']}\t{task['stage']}\t{identity}\t"
                f"{task.get('problem_type', 'legacy_unclassified')}\t"
                f"{task.get('validation_purpose', 'legacy_unclassified')}\t{summary}"
            )
        if not tasks:
            print("No tasks in this workspace.")
    return 0


def show_first_pass(workspace, run_id, contract_path, contract, stage):
    directory = workspace / "inputs" / run_id
    source = directory / "first-pass.json"
    receipt = directory / "first-pass.sha256"
    selection = ["--workspace", str(workspace), "--run-id", run_id]
    try:
        digest = first_pass_handoff.load(workspace, run_id, contract, sha256_file(contract_path))
        if digest is None:
            if stage == "inputs_bound":
                print(f"No saved first-pass report at {source}. If another operator ran it, request their report and checksum.")
                print("For a new read-only investigation, set INDEX_DIR to the bound source tree's index:")
                print(shlex.join(["cirrodata-skills", "replay", "investigate-v2", *selection])
                      + ' --index-dir "${INDEX_DIR:?set the exact-tree index path}"')
            return True
    except (OSError, ValueError, RecursionError) as exc:
        print(f"First-pass handoff verification blocked: {exc}")
        print(f"Preserve {source} and {receipt}. Compare both with the handing operator's originals.")
        return False
    print(f"已有首轮报告 / Saved first-pass report: {source}")
    print(f"Verified first-pass SHA-256: {digest}")
    print("Use this digest for --source-sha256. The fragment parent SHA identifies a follow-up in the fragment history.")
    print(shlex.join(["cirrodata-skills", "replay", "investigation-status", *selection,
                      "--source-report", str(source), "--source-sha256", digest, "--summary-only"]))
    return True


def command_tasks_resume(args: argparse.Namespace) -> int:
    require_run_id(args.run_id)
    workspace = Path(args.workspace).expanduser().resolve()
    if (workspace / "runs").is_symlink():
        raise IntakeError("workspace runs directory must not be a symlink")
    path = workspace / "runs" / args.run_id / "repair-cycle-input.json"
    if not path.is_file():
        report = check_draft(args.workspace, args.run_id)
        validate_control_contract(Path(report["draft"]), "issue draft")
        print_summary(report, json_output=args.json)
        return 0 if report["status"] == "ready_to_bind" else 2
    validate_control_contract(path, "repair-cycle input")
    payload = read_contract(path)
    repo = payload.get("repository") if isinstance(payload.get("repository"), dict) else {}
    report = build_status(workspace, args.run_id)
    post_execution = "patch_executed" in report.get("completed_gates", [])
    verify_contract(
        workspace_value=args.workspace, run_id=args.run_id,
        repo_value=str(repo.get("path") or ""), base_ref=str(repo.get("base_ref") or ""),
        allow_post_execution=post_execution,
        allow_descendant_head=report.get("authoritative_stage") in {"commit_complete", "delivery"},
    )
    report["binding_check"] = "post_execution_read_only" if post_execution else "strict_clean_baseline"
    if args.json:
        print_summary(report, json_output=True)
    else:
        if not show_first_pass(workspace, args.run_id, path, payload, report.get("authoritative_stage")):
            return 2
        print_summary(report, json_output=False)
        if report.get("authoritative_stage") == "inputs_bound":
            print("Repair workflow (inspect prerequisites before choosing execution):")
            print(shlex.join(["cirrodata-skills", "replay", "status", "--workspace", str(workspace), "--run-id", args.run_id]))
    return 0


def command_tasks_diagnose(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = task_diagnostic(args.workspace, args.run_id, __version__)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def require_caller_workspace(workspace_value: str) -> None:
    workspace = Path(workspace_value).expanduser().resolve()
    root = control_plane_root()
    if workspace == root or workspace.is_relative_to(root):
        raise IntakeError("workspace must not be inside the read-only control-plane root")


def command_branch_inspect(args: argparse.Namespace) -> int:
    report = inspect_branch(control_plane_root(), Path(args.repo).resolve(), args.branch, args.base_ref,
                            args.deployment_mode, args.baseline_policy)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if report["status"] == "blocked" else 0


def command_replay_prepare(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    path = prepare_scenario(control_plane_root(), Path(args.pack).resolve(), Path(args.repo).resolve(),
                            Path(args.workspace), args.run_id)
    print(json.dumps({"scenario": str(path), "commands_executed": False}, indent=2))
    return 0


def command_branch_assess(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = assess_run(control_plane_root(), Path(args.workspace), args.run_id, args.branch, args.domain)
    print(json.dumps(report, indent=2))
    return 0


def command_branch_summary(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    print(json.dumps(qualification_summary(control_plane_root(), Path(args.workspace), args.run_id), indent=2))
    return 0


def command_replay_status(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    report = replay_status(control_plane_root(), Path(args.workspace), args.run_id)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def command_evaluation(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    root, workspace = control_plane_root(), Path(args.workspace)
    try:
        if args.evaluation_command == "freeze-input":
            result = evaluation_registry.freeze_input(root, workspace, Path(args.admission), Path(args.input), Path(args.baseline))
        elif args.evaluation_command == "freeze-prediction":
            result = evaluation_registry.freeze_prediction(root, workspace, args.case_id, Path(args.prediction), Path(args.source_workspace), Path(args.producer_repo))
        elif args.evaluation_command == "freeze-blocker":
            result = evaluation_registry.freeze_blocker(root, workspace, args.case_id, Path(args.source_workspace), Path(args.producer_repo))
        elif args.evaluation_command == "mark-development":
            result = evaluation_registry.mark_development(root, workspace, args.case_id, args.reason)
        elif args.evaluation_command == "review-admission":
            result = evaluation_registry.review_admission(root, workspace, args.case_id, Path(args.review))
        else:
            result = evaluation_registry.summarize(root, workspace)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise CliError(f"invalid evaluation evidence: {exc}") from exc
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_prospective_spec(args: argparse.Namespace) -> int:
    from .prospective_journal import engineering_spec

    try:
        result = engineering_spec(batch_id=args.batch_id, case_id=args.case_id, scope=args.scope,
                                  repo=args.repo, index=args.index_dir, problem=args.input, query=args.query,
                                  products=[args.baseline, args.candidate])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        raise CliError(f"prospective engineering specification: {exc}") from exc
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_prospective_journal(args: argparse.Namespace) -> int:
    from .prospective_journal import PairJournal, bounded_file, read_json

    try:
        journal = PairJournal(args.journal, args.evidence_root)
        if args.operation == "register":
            result = journal.initialize(read_json(bounded_file(Path(args.spec))))
        elif args.operation == "prepare":
            result = journal.prepare(args.arm, args.attempt, args.reason)
        elif args.operation == "run":
            result = journal.run(args.arm, args.attempt)
        elif args.operation == "recover":
            result = journal.recover(args.arm, args.attempt)
        elif args.operation == "release":
            result = journal.release()
        else:
            result = journal.publish()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        raise CliError(f"prospective journal: {exc}") from exc
    print(json.dumps(result, indent=2))
    return 1 if result["status"] == "blocked" else 0


def command_replay_explain(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    print(json.dumps(explain_run(control_plane_root(), Path(args.workspace), args.run_id), indent=2, ensure_ascii=False))
    return 0


def command_replay_diagnose(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    print(json.dumps(diagnose_run(control_plane_root(), Path(args.workspace), args.run_id), indent=2, ensure_ascii=False))
    return 0


def command_replay_investigate(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    workspace = Path(args.workspace).expanduser().resolve()
    index_dir = getattr(args, "index_dir", None)
    report = investigate_run(workspace, args.run_id, max_files=args.max_files, max_terms=args.max_terms,
                             control_root=control_plane_root(), relation_index=Path(index_dir) if index_dir else None)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if not index_dir:
        print(text)
        return 0
    raw = (text + "\n").encode("utf-8")
    try:
        digest, redirected = first_pass_handoff.save(workspace, args.run_id, report, raw, sys.stdout)
    except (OSError, ValueError) as exc:
        raise CliError(f"First-pass handoff blocked: {exc}") from exc
    if not redirected:
        if hasattr(sys.stdout, "buffer"):
            sys.stdout.buffer.write(raw)
        else:
            print(text)
    # Some callers capture both streams in one file or pipe and parse the JSON.
    try:
        combined = not sys.stdout.isatty() and os.path.samestat(os.fstat(sys.stdout.fileno()),
                                                               os.fstat(sys.stderr.fileno()))
    except (OSError, AttributeError, ValueError):
        combined = sys.stdout is sys.stderr
    if not combined:
        print(f"Saved first-pass report: {workspace / 'inputs' / args.run_id / first_pass_handoff.REPORT}"
              f" (SHA-256 {digest})", file=sys.stderr)
        print(shlex.join(["cirrodata-skills", "tasks", "resume", "--workspace", str(workspace),
                          "--run-id", args.run_id]), file=sys.stderr)
    return 0


def _run_fragment_command(args: argparse.Namespace, handler, *, action: bool = False) -> int:
    require_caller_workspace(args.workspace)
    workspace, request = Path(args.workspace), Path(args.request)
    try:
        result = handler(workspace, args.run_id, request, parent_sha256=args.parent_sha256,
                         control_root=control_plane_root())
    except QualificationError as exc:
        if str(exc) == "invalid fragment fields":
            from .fragment_cli_diagnostics import field_error_hint
            hint = field_error_hint(workspace, args.run_id, request, action=action)
            if hint:
                raise QualificationError(f"{exc}: {hint}") from exc
        raise
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_replay_fragments(args: argparse.Namespace) -> int:
    from .investigation_session import inspect_next
    return _run_fragment_command(args, inspect_next)


def command_replay_fragment_status(args: argparse.Namespace) -> int:
    from .investigation_session import fragment_status
    require_caller_workspace(args.workspace)
    print(json.dumps(fragment_status(Path(args.workspace), args.run_id,
                                    control_root=control_plane_root()), indent=2, ensure_ascii=False))
    return 0


def command_replay_investigation_action(args: argparse.Namespace) -> int:
    from .investigation_cycle import append_action
    return _run_fragment_command(args, append_action, action=True)


def command_replay_investigation_proposal(args: argparse.Namespace) -> int:
    from .investigation_proposals import prepare_proposal
    require_caller_workspace(args.workspace)
    print(json.dumps(prepare_proposal(Path(args.workspace),args.run_id,Path(args.source_report),
        args.source_sha256,args.proposal_id,control_root=control_plane_root()),indent=2,ensure_ascii=False))
    return 0


def command_replay_action_status(args: argparse.Namespace) -> int:
    from .investigation_guidance import investigation_guidance
    require_caller_workspace(args.workspace)
    if getattr(args,'summary_only',False) and not (args.source_report and args.source_sha256):
        raise CliError('--summary-only requires --source-report and --source-sha256')
    value=investigation_guidance(Path(args.workspace), args.run_id, control_root=control_plane_root(),
        source_path=Path(args.source_report) if args.source_report else None,
        source_sha256=args.source_sha256)
    print(json.dumps(value['investigation_summary'] if getattr(args,'summary_only',False) else value,
                     indent=2, ensure_ascii=False))
    return 0


def command_replay_review(args: argparse.Namespace) -> int:
    from .localization_review import prepare_review, approve_review
    require_caller_workspace(args.workspace)
    try:
        if args.replay_command.startswith('scope-'):
            from . import scope_proposal as scope
            common = (control_plane_root(), Path(args.workspace), args.run_id)
            if args.replay_command == 'scope-intake':
                result = scope.intake(*common, Path(args.investigation), args.selection, args.source_sha256, preview=args.preview)
            elif args.replay_command == 'scope-prepare':
                if args.intake_token:
                    from . import scope_resume

                    result = scope_resume.prepare(
                        *common,
                        args.intake_token,
                        Path(args.investigation),
                        Path(args.selection),
                        preview=args.preview,
                    )
                else:
                    scope.require(
                        not args.preview, "--preview needs a sealed --intake-token"
                    )
                    result = scope.prepare(*common, Path(args.investigation), Path(args.selection))
            elif args.replay_command == 'scope-check':
                proposal = scope.verify(*common, args.approval_token)
                result = {'status':'evidence_checked','allowed_files':[]}
                if proposal.get("origin"):
                    result.update(
                        origin=proposal["origin"],
                        reviewed_evidence=proposal["bindings"],
                        counterevidence=proposal["selection"]["counterevidence"],
                        execution_authorized=False,
                    )
            else:
                result = {'approved_review':str(scope.approve(*common, args.approval_token, args.reviewer,args.resolution)), 'execution_authorized':False}
        elif args.replay_command == 'review-prepare':
            result = prepare_review(control_plane_root(), Path(args.workspace), args.run_id,
                                    Path(args.investigation), Path(args.selection))
        else:
            result = {'approved_review': str(approve_review(control_plane_root(), Path(args.workspace), args.run_id,
                                                           args.approval_token, args.reviewer)), 'execution_authorized': False}
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise CliError(f'invalid localization review evidence: {exc}') from exc
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def command_replay_advance(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    options = advance_arguments(control_plane_root(), Path(args.workspace), args.run_id, args.make_option)
    if not args.execute:
        print(json.dumps({"make_args": options, "commands_executed": 0}, indent=2))
        return 0
    started = time.monotonic()
    code = command_make(argparse.Namespace(workspace=args.workspace, make_args=options))
    record_advance(Path(args.workspace), args.run_id, options[0], code, started, len(args.make_option))
    return code


def command_replay_configure(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    path = configure_runtime(control_plane_root(), Path(args.workspace), args.run_id, args.make_option, args.replace)
    print(json.dumps({"runtime_profile": str(path), "commands_executed": 0}, indent=2))
    return 0


def command_evidence_export(args: argparse.Namespace) -> int:
    require_caller_workspace(args.workspace)
    require_run_id(args.run_id)
    report = export_evidence(Path(args.workspace) / "runs" / args.run_id, Path(args.output), args.include, args.redact)
    print(json.dumps(report, indent=2))
    return 0


def command_evidence_verify(args: argparse.Namespace) -> int:
    print(json.dumps(verify_archive(Path(args.archive)), indent=2))
    return 0


def add_environment_argument(parser: argparse.ArgumentParser, flag: str, environment: str, **kwargs: object) -> None:
    default = os.environ.get(environment) or None
    help_text = str(kwargs.pop("help", ""))
    suffix = f"; defaults to ${environment} when set"
    parser.add_argument(flag, default=default, required=default is None, help=help_text + suffix, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cirrodata-skills", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    root = subparsers.add_parser("root", help="Print the installed control-plane root")
    root.add_argument("--json", action="store_true")
    root.set_defaults(handler=command_root)

    evaluation = subparsers.add_parser("evaluation", help="Freeze local evaluation receipts without granting execution authority")
    evaluation_commands = evaluation.add_subparsers(dest="evaluation_command", required=True)
    for name, fields in (
        ("freeze-input", ("admission", "input", "baseline")),
        ("freeze-prediction", ("case-id", "prediction", "source-workspace", "producer-repo")),
        ("freeze-blocker", ("case-id", "source-workspace", "producer-repo")),
        ("mark-development", ("case-id", "reason")),
        ("review-admission", ("case-id", "review")),
        ("summary", ()),
    ):
        entry = evaluation_commands.add_parser(name)
        add_environment_argument(entry, "--workspace", "CIRRODATA_WORKSPACE")
        for field in fields:
            entry.add_argument(f"--{field}", required=True)
        entry.set_defaults(handler=command_evaluation)

    spec = evaluation_commands.add_parser(
        "prospective-spec", help="Prepare a registration spec for an already sealed engineering or synthetic fixture",
        epilog="See docs/prospective-investigation-operator.md in the installed root.")
    for argument in ("batch-id", "case-id", "repo", "index-dir", "input", "query"):
        spec.add_argument(f"--{argument}", required=True)
    spec.add_argument("--scope", choices=("synthetic", "engineering"), required=True)
    for arm in ("baseline", "candidate"):
        spec.add_argument(f"--{arm}", nargs=3, metavar=("WHEEL", "MANIFEST", "TREE"), required=True)
    spec.set_defaults(handler=command_prospective_spec)

    journal = evaluation_commands.add_parser(
        "prospective-journal", help="Seal paired first-pass read-only evidence",
        epilog="Create a synthetic or engineering spec with evaluation prospective-spec. "
               "See docs/prospective-investigation-operator.md in the installed root.")
    journal.add_argument("--journal", required=True, type=Path)
    journal.add_argument("--evidence-root", type=Path, help="Common root for relative references in a multi-case export")
    operations = journal.add_subparsers(dest="operation", required=True)
    operations.add_parser("register").add_argument("--spec", required=True, help="JSON from prospective-spec or an approved case specification")
    for name in ("prepare", "run", "recover"):
        entry = operations.add_parser(name)
        entry.add_argument("--arm", choices=("baseline", "candidate"), required=True)
        entry.add_argument("--attempt", default="first")
        if name == "prepare":
            entry.add_argument("--reason")
    operations.add_parser("release")
    operations.add_parser("publish")
    journal.set_defaults(handler=command_prospective_journal)

    validate = subparsers.add_parser("validate", help="Validate the installed Skill product")
    validate.set_defaults(handler=command_validate)

    branch = subparsers.add_parser("branch", help="Inspect domain-scoped Doris branch capabilities")
    branch_commands = branch.add_subparsers(dest="branch_command", required=True)
    inspect = branch_commands.add_parser("inspect", help="Check an exact checkout and declared branch mappings")
    inspect.add_argument("--repo", required=True)
    inspect.add_argument("--branch", required=True)
    inspect.add_argument("--base-ref", required=True)
    inspect.add_argument("--deployment-mode", choices=("coupled", "cloud"), required=True)
    inspect.add_argument("--baseline-policy", choices=("release", "selected-ref"), default="release",
                         help="release validates the qualification baseline; selected-ref inspects another explicit checkout without promoting release qualification")
    inspect.set_defaults(handler=command_branch_inspect)
    assess = branch_commands.add_parser("assess", help="Derive domain qualification from existing strict run gates")
    add_environment_argument(assess, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(assess, "--run-id", "RUN_ID")
    assess.add_argument("--branch", required=True)
    assess.add_argument("--domain", choices=("fe_analysis", "be_scalar", "basic_load"), required=True)
    assess.set_defaults(handler=command_branch_assess)
    summary = branch_commands.add_parser("summary", help="Summarize strict qualification for explicitly selected runs")
    add_environment_argument(summary, "--workspace", "CIRRODATA_WORKSPACE")
    summary.add_argument("--run-id", action="append", required=True)
    summary.set_defaults(handler=command_branch_summary)

    replay = subparsers.add_parser("replay", help="Prepare checksum-bound repeatable scenario inputs")
    replay_commands = replay.add_subparsers(dest="replay_command", required=True)
    prepare = replay_commands.add_parser("prepare", help="Freeze inputs and instructions without running commands")
    prepare.add_argument("--pack", required=True)
    prepare.add_argument("--repo", required=True)
    add_environment_argument(prepare, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(prepare, "--run-id", "RUN_ID")
    prepare.set_defaults(handler=command_replay_prepare)
    configure = replay_commands.add_parser("configure", help="Save reviewed runtime options for one bound run")
    add_environment_argument(configure, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(configure, "--run-id", "RUN_ID")
    configure.add_argument("--make-option", action="append", required=True)
    configure.add_argument("--replace", action="store_true")
    configure.set_defaults(handler=command_replay_configure)
    fragments = replay_commands.add_parser('inspect-fragments', help='Experimental append-only source fragments; never edit authority')
    add_environment_argument(fragments, '--workspace', 'CIRRODATA_WORKSPACE')
    add_environment_argument(fragments, '--run-id', 'RUN_ID')
    fragments.add_argument('--request', required=True, help='Explicit fragment request inside this run input root')
    fragments.add_argument('--parent-sha256', help='Exact previous report hash; omit for first round')
    fragments.set_defaults(handler=command_replay_fragments)
    fragment_state = replay_commands.add_parser('fragment-status', help='Verify fragment resume chain without mutation or source reads')
    add_environment_argument(fragment_state, '--workspace', 'CIRRODATA_WORKSPACE')
    add_environment_argument(fragment_state, '--run-id', 'RUN_ID')
    fragment_state.set_defaults(handler=command_replay_fragment_status)
    action = replay_commands.add_parser('investigation-action', help='Append a caller-reviewed investigation action or evidence assessment; no edit authority')
    add_environment_argument(action, '--workspace', 'CIRRODATA_WORKSPACE')
    add_environment_argument(action, '--run-id', 'RUN_ID')
    action.add_argument('--request', required=True)
    action.add_argument('--parent-sha256')
    action.set_defaults(handler=command_replay_investigation_action)
    proposal = replay_commands.add_parser('investigation-proposal', help='Prepare a selected generated question for the existing read-only action cycle')
    add_environment_argument(proposal, '--workspace', 'CIRRODATA_WORKSPACE')
    add_environment_argument(proposal, '--run-id', 'RUN_ID')
    proposal.add_argument('--source-report', required=True)
    proposal.add_argument('--source-sha256', required=True)
    proposal.add_argument('--proposal-id', required=True)
    proposal.set_defaults(handler=command_replay_investigation_proposal)
    action_state = replay_commands.add_parser('investigation-status', help='Read pending investigation actions and exact resume hashes')
    add_environment_argument(action_state, '--workspace', 'CIRRODATA_WORKSPACE')
    add_environment_argument(action_state, '--run-id', 'RUN_ID')
    action_state.add_argument('--source-report', help='Optional hash-bound v2 report inside this run input root for feedback summary')
    action_state.add_argument('--source-sha256', help='Explicit SHA-256; required together with --source-report')
    action_state.add_argument('--summary-only', action='store_true', help='Show bound read facts, caller interpretations, gaps and explicit next requests')
    action_state.set_defaults(handler=command_replay_action_status)
    for name in ('review-prepare', 'review-approve', 'scope-intake', 'scope-prepare', 'scope-check', 'scope-approve'):
        review = replay_commands.add_parser(name, help=('Propose or independently check and approve newly discovered run-bound scope' if name.startswith('scope-') else 'Review declared candidates or narrow an existing Manifest'))
        add_environment_argument(review, '--workspace', 'CIRRODATA_WORKSPACE')
        add_environment_argument(review, '--run-id', 'RUN_ID')
        if name == "scope-approve":
            review.add_argument(
                "--resolution",
                help="Run-bound independent decision for an unmapped planning attempt",
            )
        if name == "scope-prepare":
            review.add_argument(
                "--intake-token",
                help="Submit a sealed intake from an unmapped native planning attempt",
            )
        if name in ('scope-intake','scope-prepare'):
            review.add_argument('--preview', action='store_true', help='Check selection without writing a receipt')
        if name == 'scope-intake':
            review.add_argument('--source-sha256', help='Verify an archived first-round report at an absolute path')
        if name in ('review-prepare','scope-prepare','scope-intake'):
            review.add_argument('--investigation', required=True)
            review.add_argument('--selection', required=name != 'scope-intake', help='Caller-owned source/test citations and semantic review')
        else:
            review.add_argument('--approval-token', required=True)
            if name != 'scope-check':
                review.add_argument('--reviewer', required=True)
        review.set_defaults(handler=command_replay_review)
    for name, handler in (("status", command_replay_status), ("explain", command_replay_explain), ("diagnose", command_replay_diagnose),
                          ("investigate", command_replay_investigate),
                          ("investigate-v2", command_replay_investigate),
                          ("advance", command_replay_advance)):
        entry = replay_commands.add_parser(name, help="Resume or explain one bound run using existing gates")
        add_environment_argument(entry, "--workspace", "CIRRODATA_WORKSPACE")
        add_environment_argument(entry, "--run-id", "RUN_ID")
        if name in ("investigate", "investigate-v2"):
            entry.add_argument("--max-files", type=int, default=11, help="Read-only clue budget (1..32)")
            entry.add_argument("--max-terms", type=int, default=12, help="Frozen-query identifier budget (1..12)")
        if name == 'investigate-v2':
            entry.add_argument('--index-dir', required=True, help='Shared exact-tree repository index with bound relations')
        if name == "advance":
            entry.add_argument("--execute", action="store_true", help="Execute only the next permitted control-plane step")
            entry.add_argument("--make-option", action="append", default=[], help="Explicit runtime option KEY=VALUE; scope and approval overrides are rejected")
        entry.set_defaults(handler=handler)

    evidence = subparsers.add_parser("evidence", help="Export and independently verify redacted evidence copies")
    evidence_commands = evidence.add_subparsers(dest="evidence_command", required=True)
    export = evidence_commands.add_parser("export")
    add_environment_argument(export, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(export, "--run-id", "RUN_ID")
    export.add_argument("--include", action="append", required=True, help="Explicit report/log relative path within the run")
    export.add_argument("--redact", action="append", default=[], help="Additional exact sensitive text to redact")
    export.add_argument("--output", required=True)
    export.set_defaults(handler=command_evidence_export)
    verify = evidence_commands.add_parser("verify")
    verify.add_argument("--archive", required=True)
    verify.set_defaults(handler=command_evidence_verify)

    bootstrap = subparsers.add_parser("bootstrap", help="Bind explicit clean repair-cycle inputs")
    bootstrap.add_argument("--workspace", required=True)
    bootstrap.add_argument("--run-id", required=True)
    bootstrap.add_argument("--repo", required=True)
    bootstrap.add_argument("--base-ref", required=True, help="Exact Git baseline; branch/domain execution qualification requires recorded evidence, separate from path inspection")
    bootstrap.add_argument("--query", required=True)
    bootstrap.add_argument("--evidence", action="append", required=True, help="Explicit file under workspace/inputs/run-id; repeat for each SQL, log, or data attachment")
    bootstrap.set_defaults(handler=command_bootstrap)

    bootstrap_check = subparsers.add_parser("bootstrap-check", help="Rebind and verify repair-cycle inputs")
    bootstrap_check.add_argument("--workspace", required=True)
    bootstrap_check.add_argument("--run-id", required=True)
    bootstrap_check.add_argument("--repo", required=True)
    bootstrap_check.add_argument("--base-ref", required=True)
    bootstrap_check.set_defaults(handler=command_bootstrap_check)

    doctor = subparsers.add_parser("doctor", help="Diagnose installation, Doris inputs, and optional runtime")
    doctor.add_argument("--repo", help="Doris worktree to inspect")
    doctor.add_argument("--base-ref", default="origin/branch-3.1", help="Git baseline (default: origin/branch-3.1); use branch inspect/assess for domain-scoped compatibility")
    doctor.add_argument("--agent-runtime", choices=("auto", "codex", "hermes", "claude-code", "generic", "all"), default="auto")
    doctor.add_argument("--runtime-root", help="Optional deployed Doris runtime root")
    doctor.add_argument("--regression-jar", help="Optional regression-test framework jar")
    doctor.add_argument("--codex-skills-root", help="Override the Codex Skill installation directory")
    doctor.add_argument("--hermes-skills-root", help="Override the Hermes Skill installation directory")
    doctor.add_argument("--claude-code-skills-root", help="Override the Claude Code Skill installation directory")
    doctor.add_argument("--generic-skills-root", help="Inspect an explicit generic Agent Skill directory")
    doctor.add_argument("--json", action="store_true")
    doctor.set_defaults(handler=command_doctor)

    status = subparsers.add_parser("status", help="Read a run and print its authoritative next action")
    status.add_argument("--workspace", required=True)
    status.add_argument("--run-id", required=True)
    status.add_argument("--json", action="store_true")
    status.set_defaults(handler=command_status)

    project = subparsers.add_parser("project", help="Manage caller-owned Doris project defaults")
    project_commands = project.add_subparsers(dest="project_command", required=True)
    configure = project_commands.add_parser("configure", help="Save repository and baseline for future runs")
    add_environment_argument(configure, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(configure, "--repo", "CIRRODATA_REPO")
    add_environment_argument(configure, "--base-ref", "BASE_REF")
    configure.add_argument("--replace", action="store_true")
    configure.set_defaults(handler=command_project_configure)
    show = project_commands.add_parser("show", help="Show configured repository and baseline")
    add_environment_argument(show, "--workspace", "CIRRODATA_WORKSPACE")
    show.add_argument("--json", action="store_true")
    show.set_defaults(handler=command_project_show)

    issue = subparsers.add_parser("issue", help="Create and review explicit issue input")
    issue_commands = issue.add_subparsers(dest="issue_command", required=True)
    for name in ("draft", "update"):
        edit = issue_commands.add_parser(name, help=f"{name.title()} a caller-owned issue input")
        add_environment_argument(edit, "--workspace", "CIRRODATA_WORKSPACE")
        add_environment_argument(edit, "--run-id", "RUN_ID")
        edit.add_argument("--description")
        edit.add_argument("--description-file")
        edit.add_argument("--reproduction")
        edit.add_argument("--reproduction-file")
        edit.add_argument("--actual")
        edit.add_argument("--expected")
        edit.add_argument("--doris-version")
        edit.add_argument("--issue-ref")
        edit.add_argument("--problem-type", choices=PROBLEM_TYPES)
        edit.add_argument("--validation-purpose", choices=VALIDATION_PURPOSES)
        edit.add_argument("--evidence-kind", choices=EVIDENCE_KINDS, action="append", default=[])
        edit.add_argument("--replace-evidence-kinds", action="store_true",
                          help="Replace, or clear when no --evidence-kind is supplied, the draft evidence kinds")
        edit.add_argument("--attachment", action="append", default=[])
        edit.add_argument("--bind", action="store_true", help="Bind immediately if all required facts are present")
        edit.add_argument("--json", action="store_true")
        edit.set_defaults(handler=command_issue_save)
    check = issue_commands.add_parser("check", help="Check missing fields and input integrity")
    add_environment_argument(check, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(check, "--run-id", "RUN_ID")
    check.add_argument("--json", action="store_true")
    check.set_defaults(handler=command_issue_check)
    bind = issue_commands.add_parser("bind", help="Bind the reviewed draft to the existing repair contract")
    add_environment_argument(bind, "--workspace", "CIRRODATA_WORKSPACE")
    add_environment_argument(bind, "--run-id", "RUN_ID")
    bind.add_argument("--allow-incomplete", action="store_true", help="Explicitly confirm missing information; existing downstream gates still apply")
    bind.set_defaults(handler=command_issue_bind)

    tasks = subparsers.add_parser("tasks", help="List and resume tasks in one caller-owned workspace")
    task_commands = tasks.add_subparsers(dest="tasks_command", required=True)
    for name, handler in (("list", command_tasks_list), ("resume", command_tasks_resume),
                          ("diagnose", command_tasks_diagnose)):
        task = task_commands.add_parser(name)
        add_environment_argument(task, "--workspace", "CIRRODATA_WORKSPACE")
        if name in {"resume", "diagnose"}:
            add_environment_argument(task, "--run-id", "RUN_ID")
        if name == "list":
            view = task.add_mutually_exclusive_group()
            view.add_argument("--handoff", action="store_true", help="Show task names and copyable resume commands")
            view.add_argument("--json", action="store_true")
        elif name != "diagnose":
            task.add_argument("--json", action="store_true")
        task.set_defaults(handler=handler)

    make = subparsers.add_parser("make", help="Run a bundled Make target with caller-owned runtime state")
    make.add_argument(
        "--workspace",
        default=os.environ.get("CIRRODATA_WORKSPACE", str(Path.cwd() / ".cirrodata")),
        help="Writable runtime workspace (default: $CIRRODATA_WORKSPACE or ./.cirrodata)",
    )
    make.add_argument("make_args", nargs=argparse.REMAINDER, help="Make target and variable assignments")
    make.set_defaults(handler=command_make)

    install = subparsers.add_parser("install-skills", help="Install published Skills for a supported agent runtime")
    install.add_argument(
        "--runtime",
        choices=INSTALL_RUNTIMES,
        default="codex",
        help="Agent runtime profile; generic requires --target (default: codex)",
    )
    install.add_argument("--target", help="Override the runtime profile's Skill directory")
    install.add_argument(
        "--mode",
        choices=("auto", "symlink", "copy"),
        default="auto",
        help="Installation mode (default: profile-specific)",
    )
    action = install.add_mutually_exclusive_group()
    action.add_argument("--force", action="store_true")
    action.add_argument("--recover", action="store_true", help="Finish recovery without starting an installation")
    install.set_defaults(handler=command_install_skills)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        return int(args.handler(args))
    except (CliError, BootstrapError, IntakeError, StatusError, QualificationError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
