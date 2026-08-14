"""Locate and operate an installed CirroData control-plane bundle."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from . import __version__


ROOT_MARKERS = ("Makefile", "scripts/candidate_cycle.py", "skills/skill-product.yaml")
INSTALL_PROFILES = {
    "codex": (Path.home() / ".codex" / "skills", "symlink"),
    "hermes": (Path.home() / ".hermes" / "skills", "copy"),
}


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
    command = [
        "make",
        "-C",
        str(root),
        f"PYTHON={sys.executable}",
        f"RUNS_ROOT={runs_root}",
        f"INDEX_DIR={index_dir}",
        *args.make_args,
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
    default_target, default_mode = INSTALL_PROFILES[args.runtime]
    target = Path(args.target or default_target).expanduser().resolve()
    mode = default_mode if args.mode == "auto" else args.mode
    target.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    for name in published_skill_names(root):
        source = (root / "skills" / name).resolve()
        destination = target / name
        if not source.is_dir():
            raise CliError(f"published skill directory is missing: {source}")
        if mode == "symlink" and destination.is_symlink() and destination.resolve() == source:
            installed.append(name)
            continue
        if destination.exists() or destination.is_symlink():
            if not args.force:
                raise CliError(f"skill destination already exists: {destination}; use --force to replace it")
            if destination.is_dir() and not destination.is_symlink():
                shutil.rmtree(destination)
            else:
                destination.unlink()
        if mode == "symlink":
            destination.symlink_to(source, target_is_directory=True)
        else:
            shutil.copytree(source, destination)
        installed.append(name)
    print(
        f"Installed {len(installed)} CirroData Skills into {target} "
        f"(runtime={args.runtime}, mode={mode})"
    )
    for name in installed:
        print(f"- {name}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cirrodata-skills", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    root = subparsers.add_parser("root", help="Print the installed control-plane root")
    root.add_argument("--json", action="store_true")
    root.set_defaults(handler=command_root)

    validate = subparsers.add_parser("validate", help="Validate the installed Skill product")
    validate.set_defaults(handler=command_validate)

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
        choices=sorted(INSTALL_PROFILES),
        default="codex",
        help="Agent runtime profile (default: codex)",
    )
    install.add_argument("--target", help="Override the runtime profile's Skill directory")
    install.add_argument(
        "--mode",
        choices=("auto", "symlink", "copy"),
        default="auto",
        help="Installation mode (default: profile-specific)",
    )
    install.add_argument("--force", action="store_true")
    install.set_defaults(handler=command_install_skills)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        return int(args.handler(args))
    except CliError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
