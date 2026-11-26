"""Read one running FE/BE PID's opened or mapped artifact without contacting a service."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess


def capture(pid, artifact, role, run_id, phase, point):
    artifact = artifact.resolve(strict=True)

    def command(*argv):
        return subprocess.check_output(argv, text=True, timeout=30).strip()

    before = command("ps", "-ww", "-p", str(pid), "-o", "lstart=,command=")
    stat = artifact.stat()
    if platform.system() == "Linux":
        proc = Path("/proc") / str(pid)
        raw = (proc / "maps").read_text()
        fd_refs = []
        for entry in (proc / "fd").iterdir():
            try:
                link = os.readlink(entry)
                if link != str(artifact):
                    continue
                fd = entry.stat()
                fd_refs.append(
                    {"fd": entry.name, "name": link, "dev": fd.st_dev, "ino": fd.st_ino}
                )
            except FileNotFoundError:
                continue
        exe = (proc / "exe").resolve(strict=True)
        record = {
            "backend": "proc",
            "maps": raw,
            "fds": fd_refs,
            "exe": str(exe),
            "exe_inode": (proc / "exe").stat().st_ino,
            "exe_dev": (proc / "exe").stat().st_dev,
        }
    else:
        record = {
            "backend": "lsof",
            "fields": command("lsof", "-nP", "-a", "-p", str(pid), "-FpcfDin"),
        }
    sha = hashlib.sha256()
    with artifact.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    after = command("ps", "-ww", "-p", str(pid), "-o", "lstart=,command=")
    final = artifact.stat()
    if before != after or (
        stat.st_dev,
        stat.st_ino,
        stat.st_mtime_ns,
        stat.st_size,
    ) != (final.st_dev, final.st_ino, final.st_mtime_ns, final.st_size):
        raise ValueError("process or deployed file changed during sampling")
    return {
        **record,
        "pid": pid,
        "ps": before,
        "role": role,
        "run_id": run_id,
        "phase": phase,
        "point": point,
        "artifact": str(artifact),
        "dev": stat.st_dev,
        "device_pair": [os.major(stat.st_dev), os.minor(stat.st_dev)],
        "inode": stat.st_ino,
        "sha256": sha.hexdigest(),
        "captured": datetime.now(timezone.utc).isoformat(),
        "host": platform.node(),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-id", required=True)
    p.add_argument("--phase", required=True, choices=["before", "after"])
    p.add_argument("--point", required=True, choices=["start", "end"])
    p.add_argument("--role", required=True, choices=["fe", "be"])
    p.add_argument("--pid", required=True, type=int)
    p.add_argument("--artifact", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = vars(p.parse_args())
    out = args.pop("output")
    record = capture(**args)
    with out.open("x") as f:
        json.dump(record, f, indent=2)
