"""Controlled regression benchmark for the unchanged repo-index ranking path."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path, PurePosixPath

import yaml


def evaluate(root: Path, dataset: Path) -> dict:
    payload = yaml.safe_load(dataset.read_text())
    if payload.get("purpose") != "controlled_index_ranking" or not payload.get("cases"):
        raise ValueError("index benchmark requires explicit controlled cases")
    spec = importlib.util.spec_from_file_location("cirrodata_index_ranker", root / "scripts/context_pack.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    results = []
    for case in payload["cases"]:
        with tempfile.TemporaryDirectory(prefix="cirrodata-index-eval-") as temporary:
            repo = Path(temporary)
            records = []
            for item in case["files"]:
                relative = PurePosixPath(item["path"])
                if relative.is_absolute() or ".." in relative.parts or "\\" in item["path"]:
                    raise ValueError("unsafe fixture path")
                path = repo / item["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(item["content"])
                records.append({"path": item["path"], "tokens": sorted(module.tokenize(item["content"]))})
            plan = {"task": {"query": case["query"], "task_type": "bugfix"}, "candidate_root_causes": []}
            selected = module.select_candidate_files(repo, records, [], module.tokenize(case["query"]), [], {}, plan, 10, 16384)
            rankings = [{"path": item[0], "score": item[2][0], "reason": item[2][4]} for item in selected]
            ambiguous = len(rankings) > 1 and rankings[0]["score"] - rankings[1]["score"] <= 10
            decision = "missing" if not rankings else "ambiguous" if ambiguous else "ranked"
            passed = decision == case["expected_decision"] and (decision != "ranked" or rankings[0]["path"] == case["expected_top"])
            results.append({"id": case["id"], "decision": decision, "passed": passed, "rankings": rankings})
    return {"purpose": "controlled_index_ranking", "dataset_sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
            "cases": results, "status": "passed" if all(item["passed"] for item in results) else "failed",
            "authorization_changed": False, "claim": "Controlled ranking regression only; no held-out or Manifest authorization claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from .cli import control_plane_root
    report = evaluate(control_plane_root(), args.dataset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Index ranking benchmark: {report['status']} ({len(report['cases'])} controlled cases)")
    return 0 if report["status"] == "passed" else 1


if __name__ == '__main__':
    raise SystemExit(main())
