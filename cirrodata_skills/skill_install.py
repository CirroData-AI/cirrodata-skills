"""Batch skill installation with on-disk rollback for interrupted updates."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import tempfile


def present(path):
    return os.path.lexists(path)


def finish(transaction):
    # Detach the completed journal before deleting any of its recovery information.
    with tempfile.TemporaryDirectory(dir=transaction.parent, prefix=".cirrodata-clean-") as scratch:
        transaction.rename(Path(scratch) / "done")


def rollback(transaction, names):
    journal = transaction / "active.json"
    if journal.exists():
        changes = json.loads(journal.read_text())
        if not isinstance(changes, list) or len(changes) != len(set(changes)) or set(changes) - set(names):
            raise ValueError("invalid interrupted skill installation journal")
        for name in reversed(changes):
            dest = transaction.parent / name
            staged = transaction / "new" / name
            backup = transaction / "old" / name
            if not present(staged):
                dest.rename(staged)
            if present(backup):
                backup.rename(dest)
    finish(transaction)


def install(target, sources, *, mode, force, prepare_copy):
    names = list(sources)
    if any(Path(n).name != n or n.startswith(".") or not n for n in names):
        raise ValueError("invalid skill name")
    target.mkdir(parents=True, exist_ok=True)
    lock = os.open(target, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        journal = target / ".cirrodata-install-v1"
        if present(journal):
            if journal.is_symlink() or not (journal / "owner").is_file():
                raise ValueError(f"unexpected transaction directory: {journal}")
            rollback(journal, names)
        changes = []
        for name, source in sources.items():
            dest = target / name
            if not source.is_dir() or dest.resolve() == source and not dest.is_symlink():
                raise ValueError(f"invalid skill source or overlapping destination: {source}")
            if mode == "symlink" and dest.is_symlink() and dest.resolve() == source:
                continue
            if target.is_relative_to(source):
                raise ValueError(f"installation target lies inside skill source: {source}")
            if present(dest) and not force:
                raise ValueError(f"skill destination already exists: {dest}; use --force to replace it")
            changes.append(name)
        if not changes:
            return
        with tempfile.TemporaryDirectory(dir=target, prefix=".cirrodata-stage-") as scratch:
            stage = Path(scratch) / "transaction"
            stage.mkdir()
            (stage / "owner").touch()
            (stage / "old").mkdir()
            (stage / "new").mkdir()
            for name in changes:
                dest = stage / "new" / name
                if mode == "symlink":
                    dest.symlink_to(sources[name], target_is_directory=True)
                else:
                    shutil.copytree(sources[name], dest)
                    prepare_copy(dest)
            (stage / "active.json").write_text(json.dumps(changes))
            stage.rename(journal)
        try:
            for name in changes:
                dest = target / name
                if present(dest):
                    dest.rename(journal / "old" / name)
                (journal / "new" / name).rename(dest)
            (journal / "active.json").unlink()
        except BaseException:
            rollback(journal, names)
            raise
        finish(journal)
    finally:
        os.close(lock)
