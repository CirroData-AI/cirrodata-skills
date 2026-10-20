"""Source-only controlled comparison; unchanged ranker, no Manifest authorization."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

import yaml

VARIANTS = ("exact_diagnostic", "sql_function", "generic_terms", "include_expansion", "generic_include_counterexample")
EXPECTED_BUDGET = {"max_files": 11, "max_file_bytes": 65536, "max_total_bytes": 262144, "max_fixture_files": 64}


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def relative_path(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("unsafe controlled fixture path")
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value or path.as_posix() != value:
        raise ValueError("unsafe controlled fixture path")
    return value


def load_ranker(root: Path):
    sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location("cirrodata_clue_impact_ranker", root / "scripts/context_pack.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def predict_family(module, family: dict, budget: dict) -> list[dict]:
    if set(family) - {"id", "queries", "background_prefix", "background_terms", "files"}:
        raise ValueError("unknown controlled family field; no scope overrides")
    if set(family["queries"]) != {"exact_diagnostic", "sql_function", "generic_terms"}:
        raise ValueError("comparison requires all three queries and the include counterfactual")
    if not all(isinstance(query, str) and query.strip() for query in family["queries"].values()):
        raise ValueError("comparison queries cannot be empty")
    fixtures = [dict(item) for item in family["files"]]
    # Same twelve background files in every variant; never selected from labels.
    prefix = relative_path(family["background_prefix"])
    background_terms = " ".join(family.get("background_terms", []))
    fixtures += [{"path": f"{prefix}/worker_{index:02d}/worker.cpp", "content":
                  f"int worker_{index}() {{ return 1; }} // wrong result function state {background_terms}\n"} for index in range(12)]
    if len(fixtures) > budget["max_fixture_files"]:
        raise ValueError("controlled fixture file budget exceeded")
    seen = set()
    total = 0
    results = []
    with tempfile.TemporaryDirectory(prefix="cirrodata-clue-impact-") as temporary:
        repo = Path(temporary)
        records = []
        for item in fixtures:
            if set(item) - {"path", "content", "indexed"}:
                raise ValueError("unknown controlled file field")
            path = relative_path(item["path"])
            if path in seen or not isinstance(item["content"], str) or type(item.get("indexed", True)) is not bool:
                raise ValueError("duplicate or invalid controlled fixture")
            seen.add(path)
            raw = item["content"].encode()
            total += len(raw)
            if len(raw) > budget["max_file_bytes"] or total > budget["max_total_bytes"]:
                raise ValueError("controlled fixture byte budget exceeded")
            target = repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            if item.get("indexed", True):
                records.append({"path": path, "tokens": sorted(module.tokenize(item["content"]))})
        frozen = {path: digest((repo / path).read_bytes()) for path in sorted(seen)}
        for variant in VARIANTS:
            query_key = "sql_function" if variant == "include_expansion" else "generic_terms" if variant == "generic_include_counterexample" else variant
            query = family["queries"][query_key]
            plan = {"task": {"query": query, "task_type": "bugfix"}, "candidate_root_causes": [],
                    "patch_permission": {"status": "investigation_only"}}
            selected = module.select_candidate_files(repo, records, [], module.tokenize(query), [], {}, plan,
                                                     budget["max_files"], budget["max_file_bytes"])
            ranking_decision = "missing" if not selected else "ambiguous" if len(selected) > 1 and selected[0][2][0] - selected[1][2][0] <= 10 else "ranked"
            companions = []
            if variant in {"include_expansion", "generic_include_counterexample"}:
                selected, companions = module.expand_direct_cpp_include_companions(
                    repo, selected, {item["path"]: item for item in records}, budget["max_files"], budget["max_file_bytes"])
            rankings = [{"path": path, "score": score[0], "source": score[3], "reason": score[4]} for path, _, score in selected]
            paths = {item["path"] for item in rankings}
            context_bytes = sum((repo / path).stat().st_size for path in paths)
            assert len(rankings) <= budget["max_files"] and context_bytes <= budget["max_total_bytes"]
            results.append({"family": family["id"], "variant": variant, "query_sha256": digest(query.encode()),
                            "rankings": rankings, "context_files": len(rankings), "context_bytes": context_bytes,
                            "fixture_bytes": total, "fixture_sha256": frozen,
                            "include_companions": [item for item in companions if item["path"] in paths],
                            "ranking_decision": ranking_decision})
        assert all(digest((repo / path).read_bytes()) == value for path, value in frozen.items())
    return results


def evaluate(root: Path, dataset_path: Path, labels_path: Path) -> dict:
    raw = dataset_path.read_bytes()
    dataset = yaml.safe_load(raw)
    if set(dataset) != {"purpose", "budget", "families"} or dataset.get("purpose") != "controlled_clue_impact" or dataset.get("budget") != EXPECTED_BUDGET:
        raise ValueError("comparison requires the fixed existing context budget")
    families = dataset["families"]
    if len(families) < 2 or len({item["id"] for item in families}) != len(families):
        raise ValueError("comparison requires at least two distinct controlled families")
    source = root / "scripts/context_pack.py"
    source_hash = digest(source.read_bytes())
    producer_paths = ("scripts/context_pack.py", "scripts/routing_identifiers.py", "scripts/localization_rules.py", "knowledge-map/localization-rules.yaml")
    producer_hashes = {name: digest((root / name).read_bytes()) for name in producer_paths}
    module = load_ranker(root)
    predictions = [row for family in families for row in predict_family(module, family, dataset["budget"])]
    prediction_hash = digest(json.dumps(predictions, sort_keys=True).encode())
    # No expected path, role or label is passed to the production ranker.
    labels_raw = labels_path.read_bytes()
    labels = yaml.safe_load(labels_raw)
    if labels.get("purpose") != "controlled_context_expectations_not_held_out" or set(labels["families"]) != {item["id"] for item in families}:
        raise ValueError("controlled label family mismatch")
    checks = []
    metrics = []
    for row in predictions:
        label = labels["families"][row["family"]]
        rankings = row["rankings"]
        owner = label["owner"]
        relevant = {owner, *label["include_companions"]}
        paths = [item["path"] for item in rankings]
        variant = row["variant"]
        check = {"family": row["family"], "variant": variant}
        check["specific_owner_first"] = variant in {"generic_terms", "generic_include_counterexample"} or bool(paths and paths[0] == owner)
        actual = {item["path"] for item in row["include_companions"]}
        baseline = next(item for item in predictions if item["family"] == row["family"] and item["variant"] == "sql_function")
        existing = {item["path"] for item in baseline["rankings"]}
        check["include_exact"] = actual == (set(label["include_companions"]) - existing if variant == "include_expansion" else set())
        check["include_context_present"] = variant != "include_expansion" or set(label["include_companions"]).issubset(paths)
        decoy = next((item for item in rankings if item["path"] == label["comment_decoy"]), None)
        check["comment_not_active_content"] = decoy is None or ("Exact diagnostic phrase overlap:" not in decoy["reason"] and "(file content)" not in decoy["reason"])
        check["generic_ambiguity_preserved"] = variant not in {"generic_terms", "generic_include_counterexample"} or row["ranking_decision"] == "ambiguous"
        check["passed"] = all(value for key, value in check.items() if key not in {"family", "variant"})
        checks.append(check)
        metrics.append({"family": row["family"], "variant": variant,
                        "owner_rank": paths.index(owner) + 1 if owner in paths else None,
                        "irrelevant_context_files": len(set(paths) - relevant),
                        "context_files": row["context_files"], "context_bytes": row["context_bytes"],
                        "include_added": sorted(actual), "ranking_decision": row["ranking_decision"]})
    for family in families:
        rows = {row["variant"]: row for row in predictions if row["family"] == family["id"]}
        assert rows["sql_function"]["query_sha256"] == rows["include_expansion"]["query_sha256"]
    assert source_hash == digest(source.read_bytes()) and raw == dataset_path.read_bytes()
    assert all(digest((root / name).read_bytes()) == value for name, value in producer_hashes.items())
    assert labels_raw == labels_path.read_bytes()
    state = subprocess.run(["git", "-C", str(root), "status", "--porcelain=v1"], capture_output=True, text=True, check=True).stdout
    commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    driver = Path(__file__).resolve()
    driver_bound = False
    if driver.is_relative_to(root.resolve()):
        committed = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{driver.relative_to(root.resolve()).as_posix()}"], capture_output=True)
        driver_bound = not state and committed.returncode == 0 and committed.stdout == driver.read_bytes()
    return {"purpose": "controlled_clue_impact", "status": "passed" if all(item["passed"] for item in checks) else "failed",
            "control_commit": commit, "control_source_dirty": bool(state), "ranker_sha256": source_hash,
            "producer_files_sha256": producer_hashes, "evaluator_commit_bound": driver_bound,
            "evaluator_sha256": digest(Path(__file__).read_bytes()), "dataset_sha256": digest(raw),
            "labels_sha256": digest(labels_raw), "label_loading_order": "after_all_predictions_frozen",
            "predictions_sha256": prediction_hash, "budget": dataset["budget"], "families": len(families),
            "primary_observations": 4 * len(families), "counterexamples": len(families),
            "predictions": predictions, "checks": checks, "metrics": metrics,
            "allowed_files": [], "required_tests": [], "automatic_mutation_authorized": False,
            "independent_held_out": False, "authorization_evaluated": False,
            "ranking_decision_phase": "before_include_expansion_not_manifest_decision",
            "claim": "Controlled clue projection and include counterfactual on the unchanged ranker, not full scorer ablation, Manifest authorization or real-issue/held-out accuracy."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-root", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.control_root, args.dataset, args.labels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"Controlled clue comparison: {result['status']} ({result['families']} families, {result['primary_observations']} primary observations)")
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
