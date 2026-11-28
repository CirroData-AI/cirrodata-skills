"""Persist and verify a run's exact first-pass JSON and checksum."""
import fcntl
import hashlib
import json
import os
import secrets
import stat
from contextlib import contextmanager
from pathlib import Path

REPORT = "first-pass.json"
RECEIPT = "first-pass.sha256"
REPORT_LIMIT = 4 * 1024 * 1024


@contextmanager
def locked_directory(workspace, run_id, contract, *, exclusive):
    directory = workspace / "inputs" / run_id
    if Path(contract["input_root"]) != directory or directory.resolve() != directory:
        raise ValueError("unexpected task input directory")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent = os.open(workspace / "inputs", flags)
    try:
        fd = os.open(run_id, flags, dir_fd=parent)
    finally:
        os.close(parent)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        yield fd
    finally:
        os.close(fd)


def read_member(fd, name, limit):
    try:
        member = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    except FileNotFoundError:
        return None
    try:
        info = os.fstat(member)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("expected a bounded regular file: " + name)
        with os.fdopen(member, "rb", closefd=False) as stream:
            raw = stream.read(limit + 1)
        if len(raw) != info.st_size:
            raise ValueError("handoff file changed during read: " + name)
        return raw
    finally:
        os.close(member)


def validate_binding(data, run_id, contract, contract_digest):
    if (not isinstance(data, dict) or data.get("schema_version") != "cirrodata.localization-investigation/v2"
            or data.get("run_id") != run_id or data.get("baseline_commit") != contract["repository"]["base_sha"]
            or data.get("input_sha256") != contract_digest):
        raise ValueError("report belongs to another task, contract or source tree")


def checksum(raw):
    digest = hashlib.sha256(raw).hexdigest()
    return f"{digest}  {REPORT}".encode("ascii")


def load(workspace, run_id, contract, contract_digest):
    try:
        with locked_directory(workspace, run_id, contract, exclusive=False) as fd:
            raw = read_member(fd, REPORT, REPORT_LIMIT)
            receipt = read_member(fd, RECEIPT, 256)
    except FileNotFoundError:
        return None
    if raw is None and receipt is None:
        return None
    if raw is None or receipt is None:
        raise ValueError("report or checksum missing")
    line = checksum(raw)
    if receipt.rstrip(b"\r\n") != line:
        raise ValueError("first-pass.sha256 does not match this report")
    validate_binding(json.loads(raw), run_id, contract, contract_digest)
    return line[:64].decode("ascii")


def publish(fd, name, data, *, replace_redirect=False):
    # Stage complete bytes on the same filesystem. Link prevents clobbering
    # an unexpected destination; replace only our verified stdout placeholder.
    temp = ".first-pass-" + secrets.token_hex(12)
    member = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=fd)
    try:
        with os.fdopen(member, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if replace_redirect:
            os.replace(temp, name, src_dir_fd=fd, dst_dir_fd=fd)
        else:
            os.link(temp, name, src_dir_fd=fd, dst_dir_fd=fd)
    finally:
        try:
            os.unlink(temp, dir_fd=fd)
        except FileNotFoundError:
            pass


def same_stream_file(fd, name, stream):
    try:
        return os.path.samestat(os.fstat(stream.fileno()), os.stat(name, dir_fd=fd, follow_symlinks=False))
    except (FileNotFoundError, OSError, ValueError, AttributeError):
        return False


def save(workspace, run_id, report, raw, stdout):
    if len(raw) > REPORT_LIMIT:
        raise ValueError("first-pass report exceeds the 4 MiB handoff limit")
    contract_raw = (workspace / "runs" / run_id / "repair-cycle-input.json").read_bytes()
    contract = json.loads(contract_raw)
    validate_binding(report, run_id, contract, hashlib.sha256(contract_raw).hexdigest())
    line = checksum(raw)
    with locked_directory(workspace, run_id, contract, exclusive=True) as fd:
        previous = read_member(fd, REPORT, REPORT_LIMIT)
        receipt = read_member(fd, RECEIPT, 256)
        redirected = same_stream_file(fd, REPORT, stdout)
        if same_stream_file(fd, RECEIPT, stdout):
            raise ValueError("stdout targets the checksum; redirect to a separate export file")
        if receipt is not None and receipt.rstrip(b"\r\n") != line:
            raise ValueError("existing checksum differs from this investigation; preserve the original handoff")
        empty_redirect = redirected and previous == b""
        if previous is not None and previous != raw and not empty_redirect:
            raise ValueError("existing first-pass report differs; preserve it and use a new run for a different investigation")
        if previous is None or empty_redirect:
            publish(fd, REPORT, raw, replace_redirect=empty_redirect)
        if receipt is None:
            publish(fd, RECEIPT, line + b"\n")
        return line[:64].decode("ascii"), redirected
