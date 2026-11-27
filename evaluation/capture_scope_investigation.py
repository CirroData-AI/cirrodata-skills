"""Capture one public CLI observation from the installed release wheel."""

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def capture(wheel, manifest, workspace, run_id, index, output):
    wheel_sha = digest(wheel.read_bytes())
    product = json.loads(manifest.read_bytes())
    if (
        product["product_version"] != "0.19.0"
        or product["source_dirty"] is not False
        or not any(a["sha256"] == wheel_sha for a in product["artifacts"])
    ):
        raise ValueError("wheel does not match exact clean release manifest")
    dist = importlib.metadata.distribution("cirrodata-skills")
    if dist.version != product["product_version"]:
        raise ValueError("wrong installed product version")
    data_root = Path(sys.prefix) / "share/cirrodata-skills"
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.endswith("/"):
                continue
            if name.startswith("cirrodata_skills/"):
                installed = Path(dist.locate_file(name))
            elif ".data/data/share/cirrodata-skills/" in name:
                installed = (
                    data_root / name.split(".data/data/share/cirrodata-skills/", 1)[1]
                )
            else:
                continue
            if not installed.is_file() or digest(installed.read_bytes()) != digest(
                archive.read(name)
            ):
                raise ValueError("installed wheel payload differs: " + name)
    output.mkdir(parents=True, exist_ok=False)
    args = [
        sys.executable,
        "-I",
        "-m",
        "cirrodata_skills.cli",
        "replay",
        "investigate-v2",
        "--workspace",
        str(workspace.resolve()),
        "--run-id",
        run_id,
        "--index-dir",
        str(index.resolve()),
    ]
    started = datetime.now(timezone.utc).isoformat()
    env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(data_root))
    result = subprocess.run(args, cwd=output, env=env, capture_output=True)
    (output / "stdout.json").write_bytes(result.stdout)
    (output / "stderr.log").write_bytes(result.stderr)
    record = {
        "candidate_commit": product["source_commit"],
        "wheel_sha256": wheel_sha,
        "started": started,
        "finished": datetime.now(timezone.utc).isoformat(),
        "argv": args,
        "run_id": run_id,
        "exit": result.returncode,
        "contract_sha256": digest(
            (workspace / "runs" / run_id / "repair-cycle-input.json").read_bytes()
        ),
        "stdout_sha256": digest(result.stdout),
        "stderr_sha256": digest(result.stderr),
    }
    (output / "launch.json").write_text(json.dumps(record, indent=2) + "\n")
    return result.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("wheel", "manifest", "workspace", "index", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    raise SystemExit(capture(**vars(parser.parse_args())))
