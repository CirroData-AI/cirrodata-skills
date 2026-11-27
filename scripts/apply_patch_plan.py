#!/usr/bin/env python3
"""
Create a controlled patch application manifest from patch plan, context pack, spec change, and evidence.

v1.1 is intentionally conservative:
- it does not edit repository files;
- it filters non-path labels such as query/issue, evidence-file, repo-index, issue_or_ci;
- it separates editable production/test files from review-only context files;
- it limits allowed_files to a small ranked set so a coding agent cannot edit every related file.

Outputs:
- patch-apply-plan.md
- patch-edit-manifest.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json
    from scripts.routing_identifiers import (
        is_numeric_boundary_identifier,
        is_typed_date_conversion_query,
        semantic_identifier_aliases,
    )
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json  # type: ignore
    from routing_identifiers import (  # type: ignore
        is_numeric_boundary_identifier,
        is_typed_date_conversion_query,
        semantic_identifier_aliases,
    )

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

SCRIPT_VERSION = "2026-10-27-v2.6-reviewed-mapped-scope"
SCHEMA_VERSION = "cirrodata.patch-edit-manifest/v2"
DEFAULT_AMBIGUITY_SCORE_GAP = 10
GENERIC_DIAGNOSTIC_IDENTIFIERS = {
    "invalid_argument", "internal_error", "runtime_error", "not_found",
    "not_supported", "unknown_error",
}
CALLABLE_IDENTIFIER_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
CALLABLE_STOPWORDS = {"cast", "if", "for", "while", "select", "where", "from", "values"}
REGRESSION_TREE = "regression" + "-test"
REGRESSION_SUITE_PREFIX = REGRESSION_TREE + "/suites/"
REGRESSION_DATA_PREFIX = REGRESSION_TREE + "/data/"

FORBIDDEN_PATH_PREFIXES = (
    ".git/",
    ".skill-runs/",
    ".generated/",
    "thirdparty/",
    "build/",
    "output/",
    "docs/",
)

KNOWN_REPO_PREFIXES = (
    "fe/",
    "be/",
    "cloud/",
    "regression-test/",
    "gensrc/",
    "bin/",
    "conf/",
    "tools/",
    "build-support/",
    "samples/",
    "pytest/",
    "docker/",
    ".github/",
)

CODE_EXTENSIONS = (
    ".java",
    ".cpp",
    ".cc",
    ".cxx",
    ".c",
    ".h",
    ".hpp",
    ".hh",
    ".proto",
    ".thrift",
    ".groovy",
    ".py",
    ".sh",
    ".yaml",
    ".yml",
    ".xml",
    ".cmake",
    ".json",
    ".md",
    ".out",
)

PRODUCTION_EXTENSIONS = (
    ".java",
    ".cpp",
    ".cc",
    ".cxx",
    ".c",
    ".h",
    ".hpp",
    ".hh",
    ".proto",
    ".thrift",
    ".py",
    ".sh",
    ".yaml",
    ".yml",
    ".xml",
    ".cmake",
)

TEST_PATH_MARKERS = (
    "regression-test/",
    "/src/test/",
    "/test/",
    "test/",
    "tests/",
)

# Keys that are allowed to contribute file paths.  Do not include generic
# fields such as "source" or "target" because patch plans often use those
# for provenance labels like "query/issue" or "issue_or_ci".
PATH_KEYS = {
    "path",
    "file",
    "file_path",
    "filepath",
    "repo_path",
    "relative_path",
    "relative_file",
    "suite_path",
    "test_path",
}

PATH_LIST_KEYS = {
    "paths",
    "files",
    "candidate_files",
    "selected_files",
    "production_files",
    "selected_production_files",
    "candidate_production_files",
    "allowed_files",
    "test_files",
    "selected_tests",
    "candidate_tests",
    "required_tests",
    "regression_tests",
    "related_tests",
}

HIGH_CONFIDENCE_LOCATION_MARKERS = (
    "allowed_files",
    "selected_production_files",
    "candidate_production_files",
    "production_files",
    "implementation_candidates",
    "candidate_root_cause_paths",
    "root_cause",
    "primary_files",
    "reading_order",
    "patch_targets",
)

LOW_CONFIDENCE_LOCATION_MARKERS = (
    "evidence",
    "available",
    "missing",
    "source_refs",
    "inputs",
    "metadata",
    "similar_existing_implementations",
)

REJECT_EXACT_VALUES = {
    "query/issue",
    "evidence-file",
    "repo-index",
    "repo-index+diff",
    "issue_or_ci",
    "manual",
    "unknown",
    "not_provided",
    "none",
}


@dataclass
class PathHit:
    path: str
    origin: str
    key: str
    score: int = 0
    reasons: List[str] = field(default_factory=list)
    upstream_score: float = 0.0
    upstream_priority: str = ""
    upstream_exact: bool = False
    upstream_diagnostic: bool = False
    upstream_companion: bool = False
    upstream_source: str = ""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    p = Path(path).expanduser()
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def read_yaml(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    p = Path(path).expanduser()
    if not p.exists():
        return {}
    if yaml is None:
        raise RuntimeError("PyYAML is required. Install with: pip install pyyaml")
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def normalize_path(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip().strip("`'\"")
    if not text:
        return None
    text = text[2:] if text.startswith("./") else text
    text = text.split("#", 1)[0].strip()
    if text in REJECT_EXACT_VALUES or text.lower() in REJECT_EXACT_VALUES:
        return None
    if text.startswith(("/", "http://", "https://", "git@", "mailto:")):
        return None
    if ".." in Path(text).parts:
        return None
    if any(ch in text for ch in ["\n", "\r", "\t"]):
        return None
    if " " in text and "/" not in text:
        return None
    return text.strip("/")


def looks_like_repo_file(path: str) -> bool:
    if not path or "/" not in path:
        return False
    if not path.startswith(KNOWN_REPO_PREFIXES):
        return False
    lower = path.lower()
    return lower.endswith(CODE_EXTENSIONS)


def is_forbidden_path(path: str) -> bool:
    return path.startswith(FORBIDDEN_PATH_PREFIXES)


def is_test_path(path: str) -> bool:
    lower = path.lower()
    return any(marker in lower for marker in TEST_PATH_MARKERS) or lower.endswith("test.java") or lower.endswith("_test.cpp") or lower.endswith("_test.cc")


def is_test_artifact_path(path: str) -> bool:
    """Return true for editable tests and their checked-in expected results."""
    lower = path.lower()
    return is_test_path(path) or lower.startswith("regression-test/data/")


def is_executable_test_path(path: str) -> bool:
    lower = path.lower()
    if lower.startswith("regression-test/suites/") and lower.endswith(".groovy"):
        return True
    if lower.endswith(".java") and ("/src/test/" in lower or lower.endswith("test.java")):
        return True
    if lower.endswith(("_test.cpp", "_test.cc", "_test.cxx")):
        return True
    if lower.endswith(".py") and ("/test/" in lower or "/tests/" in lower or Path(lower).name.startswith("test_")):
        return True
    return False


def minimum_required_tests(
    allowed_test_files: Sequence[str],
    *,
    exact_identifiers: Sequence[str] = (),
) -> List[str]:
    executable = [path for path in allowed_test_files if is_executable_test_path(path)]
    regressions = [
        path for path in executable
        if path.startswith("regression-test/suites/") and path.endswith(".groovy")
    ]
    if exact_identifiers:
        # For a named SQL scalar function, prefer the focused SQL-function
        # regression over generated scalar matrices or legacy Python suites.
        # When query_p0 and nereids_p0 mirror the same test, the Nereids suite
        # is the current end-to-end contract and one execution is sufficient.
        sql_function_regressions = [
            path for path in regressions if "/sql_functions/" in path
        ]
        if sql_function_regressions:
            regressions = sql_function_regressions
            by_suffix: Dict[str, List[str]] = {}
            for path in regressions:
                suffix = path.split("/sql_functions/", 1)[1]
                by_suffix.setdefault(suffix, []).append(path)
            regressions = [
                next(
                    (path for path in paths if "/nereids_p0/" in path),
                    paths[0],
                )
                for paths in by_suffix.values()
            ]
    # Same-directory suites are useful review context, but only suites whose
    # path names the issue's exact semantic identifier are automatically part
    # of the executable contract. This prevents a feature peer from becoming
    # required merely because it lives beside the focused regression.
    named_regressions = [
        path for path in regressions
        if exact_identifiers and test_path_names_identifier(path, exact_identifiers)
    ]
    if named_regressions:
        return unique_preserve(named_regressions)
    return unique_preserve(regressions or executable)


def declarative_test_candidates(context_pack: Dict[str, Any]) -> List[str]:
    return unique_preserve(
        normalize_path(str(item.get("path") or ""))
        for item in ((context_pack.get("localization_rules") or {}).get("test_candidates") or [])
        if isinstance(item, dict) and item.get("executable") is True
    )


def required_tests_from_contract(
    allowed_tests: List[str],
    context_pack: Dict[str, Any],
    *,
    exact_identifiers: Sequence[str] = (),
) -> List[str]:
    """Constrain executable required tests to the selected declarative rule."""
    rule_candidates = declarative_test_candidates(context_pack)
    if rule_candidates:
        context_paths = {
            normalize_path(str(item.get("path") or ""))
            for item in context_pack.get("context_files") or []
            if isinstance(item, dict)
        }
        missing_rule_tests = sorted(set(rule_candidates) - context_paths)
        if missing_rule_tests:
            raise ValueError(
                "declarative required tests are missing from Context Pack: "
                + ", ".join(missing_rule_tests)
            )
        return rule_candidates
    return minimum_required_tests(
        allowed_tests,
        exact_identifiers=exact_identifiers,
    )


def parse_candidate_patch_paths(path: Optional[str]) -> List[str]:
    """Read canonical paths from git-style diff headers in first-seen order."""
    if not path:
        return []
    patch = Path(path).expanduser()
    if not patch.is_file():
        raise ValueError(f"candidate patch not found: {patch}")
    result: List[str] = []
    for line in patch.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^diff --git a/(.+) b/(.+)$", line)
        if not match:
            continue
        old_path, new_path = match.groups()
        if old_path != new_path:
            raise ValueError(f"candidate patch rename is not supported: {old_path} -> {new_path}")
        normalized = normalize_path(new_path)
        if not normalized or not normalized.startswith(KNOWN_REPO_PREFIXES) or is_forbidden_path(normalized):
            raise ValueError(f"invalid or forbidden candidate patch path: {new_path}")
        result.append(normalized)
    result = unique_preserve(result)
    if not result:
        raise ValueError(f"candidate patch contains no git diff paths: {patch}")
    return result


def is_production_path(path: str) -> bool:
    lower = path.lower()
    return looks_like_repo_file(path) and not is_test_path(path) and lower.endswith(PRODUCTION_EXTENSIONS)


def unique_preserve(items: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def iter_paths_from_obj(obj: Any, origin: str, location: str = "") -> Iterable[PathHit]:
    if isinstance(obj, dict):
        for key, value in obj.items():
            key_s = str(key)
            key_l = key_s.lower()
            next_location = f"{location}.{key_s}" if location else key_s
            if key_l in PATH_KEYS:
                p = normalize_path(value)
                if p and looks_like_repo_file(p):
                    try:
                        upstream_score = float(obj.get("score") or 0)
                    except (TypeError, ValueError):
                        upstream_score = 0.0
                    yield PathHit(
                        path=p,
                        origin=origin,
                        key=next_location,
                        upstream_score=upstream_score,
                        upstream_priority=str(obj.get("priority") or ""),
                        upstream_exact="exact identifier overlap:" in str(obj.get("reason") or "").lower(),
                        upstream_diagnostic=(
                            "exact diagnostic phrase overlap:"
                            in str(obj.get("reason") or "").lower()
                        ),
                        upstream_companion=(
                            "direct-include-companion"
                            in str(obj.get("source") or "").lower().split("+")
                        ),
                        upstream_source=str(obj.get("source") or ""),
                    )
            elif key_l in PATH_LIST_KEYS and isinstance(value, list):
                for index, item in enumerate(value):
                    item_location = f"{next_location}[{index}]"
                    if isinstance(item, str):
                        p = normalize_path(item)
                        if p and looks_like_repo_file(p):
                            yield PathHit(path=p, origin=origin, key=item_location)
                    elif isinstance(item, dict):
                        yield from iter_paths_from_obj(item, origin, item_location)
            elif isinstance(value, (dict, list)):
                yield from iter_paths_from_obj(value, origin, next_location)
    elif isinstance(obj, list):
        for index, item in enumerate(obj):
            yield from iter_paths_from_obj(item, origin, f"{location}[{index}]")


def score_hit(hit: PathHit, query_hint: str = "") -> PathHit:
    loc = hit.key.lower()
    path = hit.path.lower()
    score = 0
    reasons: List[str] = []

    if hit.origin == "patch_plan":
        score += 35
        reasons.append("from patch_plan")
    elif hit.origin == "context_pack":
        score += 25
        reasons.append("from context_pack")
        if hit.upstream_score > 0:
            score += min(100, int(hit.upstream_score / 2))
            reasons.append(f"context relevance score={hit.upstream_score:g}")
        if hit.upstream_priority == "high":
            score += 10
            reasons.append("high-priority context candidate")
        if hit.upstream_exact:
            score += 100
            reasons.append("exact identifier context match")
        if hit.upstream_diagnostic:
            score += 140
            reasons.append("exact diagnostic producer match")
        if hit.upstream_companion:
            score += 90
            reasons.append("direct include companion of high-confidence context candidate")
    elif hit.origin == "spec_change":
        score += 15
        reasons.append("from spec_change")

    if any(marker in loc for marker in HIGH_CONFIDENCE_LOCATION_MARKERS):
        score += 25
        reasons.append("high-confidence location")
    if any(marker in loc for marker in LOW_CONFIDENCE_LOCATION_MARKERS):
        score -= 25
        reasons.append("low-confidence metadata/evidence location")

    if is_test_path(hit.path):
        score += 10
        reasons.append("test path")
    elif is_production_path(hit.path):
        score += 15
        reasons.append("production path")

    if "nereids" in query_hint.lower() and "/nereids/" in path:
        score += 20
        reasons.append("query mentions Nereids")
    if "be" in query_hint.lower() and path.startswith("be/"):
        score += 10
        reasons.append("query mentions BE")
    if "count distinct" in query_hint.lower() and ("aggregate" in path or "agg" in path):
        score += 10
        reasons.append("aggregate/count-distinct hint")

    hit.score = score
    hit.reasons = reasons
    return hit


def merge_hits(hits: Iterable[PathHit]) -> Dict[str, PathHit]:
    merged: Dict[str, PathHit] = {}
    for hit in hits:
        cur = merged.get(hit.path)
        if cur is None or hit.score > cur.score:
            merged[hit.path] = hit
        elif cur is not None and hit.score == cur.score:
            cur.reasons = unique_preserve(cur.reasons + hit.reasons)
    return merged


def evidence_state(evidence: Dict[str, Any]) -> Dict[str, Any]:
    ev = evidence.get("evidence") if isinstance(evidence.get("evidence"), dict) else evidence
    rep = ev.get("reproduction") if isinstance(ev, dict) and isinstance(ev.get("reproduction"), dict) else {}
    return {
        "status": rep.get("status") or "unknown",
        "source": rep.get("source") or "unknown",
        "confidence": rep.get("confidence") or "unknown",
        "human_review_required": rep.get("human_review_required", True),
    }


def patch_permission_state(patch_plan: Dict[str, Any]) -> Dict[str, Any]:
    pp = patch_plan.get("patch_permission")
    return pp if isinstance(pp, dict) else {"status": "unknown", "reason": "patch_permission missing"}


def read_query_hint(patch_plan: Dict[str, Any], spec_change: Dict[str, Any]) -> str:
    task = patch_plan.get("task") if isinstance(patch_plan.get("task"), dict) else {}
    candidates = [
        task.get("query"),
        patch_plan.get("query"),
        patch_plan.get("task_description"),
        spec_change.get("query"),
        spec_change.get("title"),
        spec_change.get("summary"),
    ]
    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def query_exact_identifiers(patch_plan: Dict[str, Any], spec_change: Dict[str, Any]) -> List[str]:
    """Return compound identifiers explicitly named by the issue or change request."""
    query = read_query_hint(patch_plan, spec_change)
    identifiers: List[str] = []
    for chunk in re.split(r"[^A-Za-z0-9_]+", query):
        # Preserve class/type identifiers copied from diagnostics. For example,
        # WindowExpression must become window_expression just as LOGICAL_SORT
        # becomes logical_sort; otherwise the manifest trusts only the plan
        # node and loses the more specific expression surface.
        normalized = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", chunk)
        normalized = re.sub(r"[^A-Za-z0-9_]+", "_", normalized)
        normalized = re.sub(r"_+", "_", normalized.strip("_")).lower()
        if (
            "_" in normalized
            and len(normalized) >= 8
            and normalized not in GENERIC_DIAGNOSTIC_IDENTIFIERS
            and not is_numeric_boundary_identifier(normalized)
        ):
            identifiers.append(normalized)
            for prefix in ("function_", "test_"):
                if normalized.startswith(prefix):
                    identifiers.append(normalized[len(prefix):])
    for match in CALLABLE_IDENTIFIER_RE.finditer(query):
        normalized = match.group(1).lower()
        if len(normalized) >= 2 and normalized not in CALLABLE_STOPWORDS:
            identifiers.append(normalized)
    identifiers.extend(sorted(semantic_identifier_aliases(query)))
    return unique_preserve(item for item in identifiers if item)


def repo_dir_from_plan(patch_plan: Dict[str, Any]) -> Optional[Path]:
    inputs = patch_plan.get("inputs") if isinstance(patch_plan.get("inputs"), dict) else {}
    raw = str(inputs.get("repo_dir") or "").strip()
    if not raw:
        return None
    repo_dir = Path(raw).expanduser().resolve()
    if not repo_dir.is_dir():
        raise ValueError(f"MANIFEST_REPOSITORY_MISSING: {raw}; provide the bound checkout")
    return repo_dir


def active_identifier_occurrence_count(path: Path, identifiers: Sequence[str]) -> int:
    """Count snake_case/camelCase identifier occurrences outside comment lines."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0
    patterns = []
    for identifier in identifiers:
        parts = [part for part in identifier.split("_") if part]
        if not parts:
            continue
        body = r"[_-]?".join(re.escape(part) for part in parts)
        patterns.append(re.compile(rf"\b{body}\b", re.IGNORECASE))
    count = 0
    in_block_comment = False
    for raw_line in lines:
        stripped = raw_line.lstrip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            in_block_comment = "*/" not in stripped[2:]
            continue
        if not stripped or stripped.startswith(("//", "#")):
            continue
        code = raw_line.split("//", 1)[0]
        count += sum(len(pattern.findall(code)) for pattern in patterns)
    return count


def paired_regression_output(repo_dir: Optional[Path], test_path: str) -> Optional[str]:
    """Map a selected Groovy suite to its checked-in expected output when present."""
    prefix = "regression-test/suites/"
    if repo_dir is None or not test_path.startswith(prefix) or not test_path.endswith(".groovy"):
        return None
    relative = test_path[len(prefix):-len(".groovy")]
    output_path = f"regression-test/data/{relative}.out"
    return output_path if (repo_dir / output_path).is_file() else None


def add_paired_regression_outputs(tests: Sequence[str], repo_dir: Optional[Path]) -> List[str]:
    outputs = [output for test in tests if (output := paired_regression_output(repo_dir, test))]
    return unique_preserve([*tests, *outputs])


def regression_output_path(test_path: str) -> str:
    prefix = REGRESSION_SUITE_PREFIX
    if not test_path.startswith(prefix) or not test_path.endswith(".groovy"):
        raise ValueError(f"regression test path must be {REGRESSION_SUITE_PREFIX}**/*.groovy")
    return f"{REGRESSION_DATA_PREFIX}{test_path[len(prefix):-len('.groovy')]}.out"


def build_regression_test_policy(
    args: argparse.Namespace,
    required_tests: Sequence[str],
    allowed_tests: List[str],
    repo_dir: Optional[Path],
    context_pack: Dict[str, Any],
) -> tuple[Dict[str, Any], List[str], List[str]]:
    """Resolve only declarative or explicitly reviewed regression authoring policy."""
    action = str(getattr(args, "regression_test_action", "auto") or "auto")
    explicit_paths = unique_preserve(
        normalize_path(path) for path in getattr(args, "regression_test_path", []) if path
    )
    existing_regressions = [
        path for path in required_tests
        if path.startswith(REGRESSION_SUITE_PREFIX) and path.endswith(".groovy")
    ]
    blockers: List[str] = []
    declarations = [
        item for item in ((context_pack.get("localization_rules") or {}).get("regression_authoring") or [])
        if isinstance(item, dict)
    ]
    rule_ids = unique_preserve(str(item.get("rule_id") or "") for item in declarations if item.get("rule_id"))
    declared_actions = unique_preserve(str(item.get("default_action") or "") for item in declarations)
    declared_golden = unique_preserve(str(item.get("golden_output") or "") for item in declarations)
    if action == "auto":
        if declarations and declared_actions == ["modify_existing"] and existing_regressions:
            action = "modify_existing"
            paths = existing_regressions
            decision_source = "declarative_rule"
        else:
            action = "required"
            paths = []
            decision_source = "missing_declarative_policy"
            blockers.append(
                "regression_test_authoring_required: declarative policy is missing or requires human selection"
            )
    else:
        paths = explicit_paths or existing_regressions
        decision_source = "operator_declared"

    reason = str(getattr(args, "regression_not_required_reason", "") or "").strip()
    reviewer = str(getattr(args, "regression_waiver_reviewer", "") or "").strip()
    reviewed_at = str(getattr(args, "regression_waiver_reviewed_at", "") or "").strip()
    golden_output = str(getattr(args, "regression_golden_output", "") or "").strip()
    if not golden_output:
        golden_output = declared_golden[0] if len(declared_golden) == 1 else "auto"
    if action in {"modify_existing", "create_new"}:
        if not paths:
            blockers.append(f"regression_test_{action}_path_missing")
        for path in paths:
            try:
                output = regression_output_path(path)
            except ValueError as exc:
                blockers.append(str(exc))
                continue
            exists = bool(repo_dir and (repo_dir / path).is_file())
            if action == "modify_existing" and not exists:
                blockers.append(f"regression_test_modify_target_missing: {path}")
            if action == "create_new" and exists:
                blockers.append(f"regression_test_create_target_exists: {path}")
            allowed_tests = unique_preserve(
                [*allowed_tests, path] + ([] if golden_output == "none" else [output])
            )
    elif action == "not_required":
        if len(reason) < 20:
            blockers.append("regression_test_not_required_reason must contain at least 20 characters")
        if not reviewer:
            blockers.append("regression_test_not_required_reviewer is required")
        try:
            parsed = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("timezone required")
        except ValueError:
            blockers.append("regression_test_not_required_reviewed_at must be an ISO-8601 timestamp with timezone")
    elif action != "required":
        blockers.append(f"unsupported regression_test_action: {action}")

    policy = {
        "action": action,
        "decision_source": decision_source,
        "rule_ids": rule_ids,
        "test_files": paths,
        "expected_output_files": [] if golden_output == "none" else [
            regression_output_path(path)
            for path in paths
            if path.startswith(REGRESSION_SUITE_PREFIX) and path.endswith(".groovy")
        ],
        "golden_output": golden_output,
        "waiver": {"reason": reason, "reviewer": reviewer, "reviewed_at": reviewed_at},
        "validation": "same_test_fail_before_pass_after" if action in {"modify_existing", "create_new"} else "not_applicable",
    }
    return policy, allowed_tests, blockers


def collect_ranked_paths(patch_plan: Dict[str, Any], context_pack: Dict[str, Any], spec_change: Dict[str, Any]) -> Dict[str, PathHit]:
    query_hint = read_query_hint(patch_plan, spec_change)
    raw_hits: List[PathHit] = []
    for origin, obj in (("patch_plan", patch_plan), ("context_pack", context_pack), ("spec_change", spec_change)):
        raw_hits.extend(score_hit(hit, query_hint) for hit in iter_paths_from_obj(obj, origin))
    return merge_hits(raw_hits)


def normalized_test_subject(path: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", "", Path(path).stem.lower())
    if stem.startswith("test"):
        stem = stem[4:]
    if stem.endswith("test"):
        stem = stem[:-4]
    return stem


def directly_related_unit_test(test_path: str, production_paths: Sequence[str]) -> bool:
    if "/src/test/" not in test_path.lower() and not test_path.lower().startswith("be/test/"):
        return False
    subject = normalized_test_subject(test_path)
    if bool(subject) and any(subject == normalized_test_subject(path) for path in production_paths):
        return True
    return (
        test_path.lower().startswith("be/test/vec/function/")
        and any(path.lower().startswith("be/src/vec/functions/") for path in production_paths)
    )


def test_path_names_identifier(path: str, identifiers: Sequence[str]) -> bool:
    stem = re.sub(r"[^a-z0-9]+", "_", Path(path).stem.lower()).strip("_")
    parts = {part for part in stem.split("_") if part}
    collapsed = re.sub(r"[^a-z0-9]+", "", stem)
    return any(
        identifier in parts
        or re.sub(r"[^a-z0-9]+", "", identifier.lower()) in collapsed
        for identifier in identifiers
    )


def longest_named_identifier_hits(
    hits: Sequence[PathHit], identifiers: Sequence[str]
) -> List[PathHit]:
    """Return paths naming the most specific identifier in a compound diagnostic.

    A diagnostic such as ``LOGICAL_SORT ... WindowExpression`` contains both a
    plan-node type and an expression type. Files/tests whose basenames name the
    longer compound identifier are a stronger localization signal than files
    that merely import both types. Requiring at least two compound identifiers
    keeps single SQL-function routing on its existing feature-peer contract.
    """
    compound = [
        identifier for identifier in identifiers
        if "_" in identifier and len(re.sub(r"[^a-z0-9]+", "", identifier.lower())) > 3
    ]
    if len(compound) < 2:
        return []
    matches: List[Tuple[PathHit, int]] = []
    for hit in hits:
        collapsed = re.sub(r"[^a-z0-9]+", "", Path(hit.path).stem.lower())
        lengths = [
            len(normalized)
            for identifier in compound
            if (normalized := re.sub(r"[^a-z0-9]+", "", identifier.lower()))
            and normalized in collapsed
        ]
        if lengths:
            matches.append((hit, max(lengths)))
    if not matches:
        return []
    longest = max(length for _hit, length in matches)
    return [hit for hit, length in matches if length == longest]


def production_path_names_short_identifier(path: str, identifiers: Sequence[str]) -> bool:
    """Require a strong basename signal before a short callable may authorize source edits."""
    stem = re.sub(r"[^a-z0-9]+", "_", Path(path).stem.lower()).strip("_")
    parts = [part for part in stem.split("_") if part]
    for identifier in identifiers:
        normalized = re.sub(r"[^a-z0-9]+", "", identifier.lower())
        if normalized and any(part == normalized or part.startswith(normalized) for part in parts):
            return True
    return False


def test_path_identifier_specificity(path: str, identifiers: Sequence[str]) -> int:
    subject = normalized_test_subject(path)
    normalized = [re.sub(r"[^a-z0-9]+", "", value.lower()) for value in identifiers]
    return 0 if subject in normalized else 1


def unique_hits(hits: Iterable[PathHit]) -> List[PathHit]:
    selected: List[PathHit] = []
    seen = set()
    for hit in hits:
        if hit.path in seen:
            continue
        seen.add(hit.path)
        selected.append(hit)
    return selected


def collect_tests_from_ranked(
    ranked: Dict[str, PathHit],
    max_items: int,
    *,
    repo_dir: Optional[Path] = None,
    exact_identifiers: Sequence[str] = (),
) -> List[str]:
    tests = [hit for hit in ranked.values() if is_test_path(hit.path) and not is_forbidden_path(hit.path)]
    diagnostic_production_paths = [
        hit.path for hit in ranked.values()
        if hit.upstream_diagnostic and is_production_path(hit.path)
    ]
    diagnostic_related = [
        hit for hit in tests if directly_related_unit_test(hit.path, diagnostic_production_paths)
    ]
    compound_named_tests = longest_named_identifier_hits(tests, exact_identifiers)
    root_cause_tests = [
        hit for hit in tests
        if "root-cause" in hit.upstream_source.split("+")
    ]
    if root_cause_tests:
        # Root-cause context is authoritative for production localization, but
        # it must not discard issue-level regressions that name the exact SQL
        # function/operator. Keep both contracts available for prioritization.
        exact_issue_tests = [hit for hit in tests if hit.upstream_exact]
        tests = unique_hits([*root_cause_tests, *exact_issue_tests])
    exact_production_paths = [
        hit.path for hit in ranked.values()
        if (hit.upstream_exact or hit.upstream_diagnostic)
        and is_production_path(hit.path) and not is_test_path(hit.path)
    ]
    related = [hit for hit in tests if directly_related_unit_test(hit.path, exact_production_paths)]
    related_paths = {hit.path for hit in related}
    if diagnostic_related:
        diagnostic_related.sort(key=lambda hit: (-hit.score, hit.path))
        issue_regressions = [hit for hit in compound_named_tests if hit not in diagnostic_related]
        issue_regressions.sort(key=lambda hit: (-hit.score, hit.path))
        return [
            hit.path for hit in unique_hits([*diagnostic_related, *issue_regressions])[:max_items]
        ]
    if compound_named_tests:
        compound_named_tests.sort(key=lambda hit: (-hit.score, hit.path))
        return [hit.path for hit in compound_named_tests[:max_items]]
    exact = [hit for hit in tests if hit.upstream_exact]
    if exact:
        tests = unique_hits([*related, *root_cause_tests, *exact])
    short_identifiers = [identifier for identifier in exact_identifiers if len(identifier) <= 3]
    if short_identifiers:
        named = sorted(
            [hit for hit in tests if test_path_names_identifier(hit.path, short_identifiers)],
            key=lambda hit: (
                test_path_identifier_specificity(hit.path, short_identifiers),
                -hit.score,
                hit.path,
            ),
        )
        focused = unique_hits([*related, *named[:1]])
        if focused:
            focused.sort(key=lambda hit: (hit.path not in related_paths, -hit.score, hit.path))
            return [hit.path for hit in focused[:max_items]]
    named_exact = [
        hit for hit in tests
        if hit.upstream_exact and test_path_names_identifier(hit.path, exact_identifiers)
    ]
    if named_exact:
        feature_dirs = {str(Path(hit.path).parent) for hit in named_exact}
        feature_peers = [
            hit for hit in tests
            if hit.upstream_exact and str(Path(hit.path).parent) in feature_dirs
        ]
        focused = unique_hits([*related, *root_cause_tests, *named_exact, *feature_peers])
        focused.sort(key=lambda hit: (
            hit.path not in related_paths,
            hit not in root_cause_tests,
            hit not in named_exact,
            -hit.score,
            hit.path,
        ))
        return [hit.path for hit in focused[:max_items]]
    if repo_dir is not None and exact_identifiers:
        counts = {
            hit.path: active_identifier_occurrence_count(repo_dir / hit.path, exact_identifiers)
            for hit in tests
        }
        max_count = max(counts.values(), default=0)
        if max_count:
            threshold = max(1, (max_count + 1) // 2)
            focused = [
                hit for hit in tests
                if hit.path in related_paths or counts[hit.path] >= threshold
            ]
            if focused:
                tests = focused
                for hit in tests:
                    hit.reasons = unique_preserve(
                        hit.reasons + [f"active exact identifier occurrences={counts[hit.path]}"]
                    )
                tests.sort(key=lambda h: (h.path not in related_paths, -counts[h.path], -h.score, h.path))
                return [hit.path for hit in tests[:max_items]]
    tests.sort(key=lambda h: (-h.score, h.path))
    return [h.path for h in tests[:max_items]]


def collect_prod_from_ranked(
    ranked: Dict[str, PathHit],
    max_items: int,
    min_score: int,
    *,
    exact_identifiers: Sequence[str] = (),
    query_hint: str = "",
    truncate: bool = True,
) -> Tuple[List[str], List[str], List[Dict[str, Any]]]:
    prod: List[PathHit] = []
    review: List[PathHit] = []
    rejected: List[Dict[str, Any]] = []
    for hit in ranked.values():
        if is_forbidden_path(hit.path):
            rejected.append({"path": hit.path, "reason": "forbidden prefix", "origin": hit.origin, "score": hit.score})
            continue
        if is_test_path(hit.path):
            continue
        if not is_production_path(hit.path):
            rejected.append({"path": hit.path, "reason": "not a production source path", "origin": hit.origin, "score": hit.score})
            continue
        if hit.score >= min_score:
            prod.append(hit)
        else:
            review.append(hit)
    root_cause_prod = [
        hit for hit in prod
        if "root-cause" in hit.upstream_source.split("+")
    ]
    diagnostic_prod = [hit for hit in prod if hit.upstream_diagnostic]
    if root_cause_prod:
        review.extend(hit for hit in prod if hit not in root_cause_prod)
        prod = root_cause_prod
    elif diagnostic_prod:
        review.extend(hit for hit in prod if hit not in diagnostic_prod)
        prod = diagnostic_prod
    if not root_cause_prod and not diagnostic_prod:
        compound_named_prod = longest_named_identifier_hits(prod, exact_identifiers)
        if compound_named_prod:
            review.extend(hit for hit in prod if hit not in compound_named_prod)
            prod = compound_named_prod
        elif is_typed_date_conversion_query(query_hint):
            focused_prod = [
                hit for hit in prod
                if hit.path in {
                    "be/src/vec/functions/function_cast.h",
                    "be/src/vec/functions/function_cast.cpp",
                }
            ]
            if focused_prod:
                review.extend(hit for hit in prod if hit not in focused_prod)
                prod = focused_prod
    semantic_aliases = semantic_identifier_aliases(query_hint)
    long_semantic_aliases = [identifier for identifier in semantic_aliases if len(identifier) > 3]
    if long_semantic_aliases and not root_cause_prod and not diagnostic_prod:
        long_named_prod = [
            hit for hit in prod
            if production_path_names_short_identifier(hit.path, long_semantic_aliases)
        ]
        if long_named_prod:
            review.extend(hit for hit in prod if hit not in long_named_prod)
            prod = long_named_prod
    short_identifiers = [identifier for identifier in exact_identifiers if len(identifier) <= 3]
    if short_identifiers and not root_cause_prod and not diagnostic_prod:
        named_prod = [
            hit for hit in prod
            if production_path_names_short_identifier(hit.path, short_identifiers)
        ]
        if named_prod:
            query_lower = query_hint.lower()
            be_explicit = any(token in query_lower for token in (" be ", "backend", "vectorized", "be/src/"))
            fe_explicit = any(token in query_lower for token in (" fe ", "frontend", "nereids", "fe/fe-core/"))
            if be_explicit and not fe_explicit and any(hit.path.startswith("be/") for hit in named_prod):
                named_prod = [hit for hit in named_prod if hit.path.startswith("be/")]
            elif fe_explicit and not be_explicit and any(hit.path.startswith("fe/") for hit in named_prod):
                named_prod = [hit for hit in named_prod if hit.path.startswith("fe/")]
            review.extend(hit for hit in prod if hit not in named_prod)
            prod = named_prod
    exact_prod = [hit for hit in prod if hit.upstream_exact or hit.upstream_diagnostic]
    if exact_prod:
        exact_or_companion = [
            hit for hit in prod
            if hit.upstream_exact or hit.upstream_diagnostic or hit.upstream_companion
        ]
        review.extend(hit for hit in prod if hit not in exact_or_companion)
        prod = exact_or_companion
    prod.sort(key=lambda h: (-h.score, h.path))
    review.sort(key=lambda h: (-h.score, h.path))
    allowed = [h.path for h in (prod[:max_items] if truncate else prod)]
    review_context = ([h.path for h in prod[max_items:]] if truncate else []) + [h.path for h in review]
    return allowed, unique_preserve(review_context), rejected


def localization_group_key(path: str) -> str:
    """Group source/header companions without merging distinct implementation units."""
    suffix = Path(path).suffix.lower()
    if suffix in {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp"}:
        return str(Path(path).with_suffix(""))
    return path


def localization_group_id(group_key: str) -> str:
    digest = hashlib.sha256(group_key.encode("utf-8")).hexdigest()[:12]
    return f"localization-{digest}"


def required_compound_class_identifiers(query: str) -> List[str]:
    """Extract class names from an explicit 'must cover A and B' scope statement."""
    match = re.search(r"(?i)\bmust\s+cover\s+(.+?)(?:[.;]|$)", query)
    if not match:
        return []
    identifiers = []
    for name in re.findall(r"\b[A-Z][A-Za-z0-9]*(?:[A-Z][A-Za-z0-9]*)+\b", match.group(1)):
        normalized = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
        if "_" in normalized and normalized not in identifiers:
            identifiers.append(normalized)
    return identifiers if len(identifiers) >= 2 else []


def required_compound_paths(query: str, ranked: Dict[str, PathHit]) -> List[str]:
    identifiers = required_compound_class_identifiers(query)
    if not identifiers:
        return []
    matched: Dict[str, str] = {}
    for path, hit in ranked.items():
        if is_test_path(path) or not is_production_path(path):
            continue
        stem = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", Path(path).stem).lower()
        if stem in identifiers and (hit.upstream_exact or hit.score >= 35):
            matched.setdefault(stem, path)
    if any(identifier not in matched for identifier in identifiers):
        return []
    return [matched[identifier] for identifier in identifiers]


def build_localization_groups(
    production_paths: Sequence[str],
    ranked: Dict[str, PathHit],
) -> List[Dict[str, Any]]:
    grouped: Dict[str, List[PathHit]] = {}
    authoritative: List[PathHit] = []
    for path in unique_preserve(production_paths):
        hit = ranked.get(path)
        if hit is None:
            hit = PathHit(path=path, origin="candidate_patch", key="candidate_patch", score=0)
        if "root-cause" in hit.upstream_source.split("+"):
            authoritative.append(hit)
        else:
            grouped.setdefault(localization_group_key(path), []).append(hit)
    if authoritative:
        authoritative_key = "authoritative-root-cause:" + "|".join(
            sorted(item.path for item in authoritative)
        )
        grouped[authoritative_key] = authoritative

    groups: List[Dict[str, Any]] = []
    for key, hits in grouped.items():
        hits.sort(key=lambda item: (-item.score, item.path))
        score = max((item.score for item in hits), default=0)
        groups.append({
            "group_id": localization_group_id(key),
            "group_key": key,
            "score": score,
            "files": [item.path for item in hits],
            "reasons": unique_preserve(reason for item in hits for reason in item.reasons),
            "authoritative_root_cause": any(
                "root-cause" in item.upstream_source.split("+") for item in hits
            ),
        })
    groups.sort(key=lambda item: (-int(item["score"]), str(item["group_key"])))
    top_score = int(groups[0]["score"]) if groups else 0
    for group in groups:
        group["score_gap_from_top"] = top_score - int(group["score"])
    return groups


def resolve_localization(
    production_paths: Sequence[str],
    ranked: Dict[str, PathHit],
    *,
    ambiguity_score_gap: int,
    selected_group_id: str = "",
    candidate_patch_scoped: bool = False,
) -> Tuple[List[str], List[str], Dict[str, Any]]:
    if ambiguity_score_gap < 0:
        raise ValueError("--ambiguity-score-gap must be zero or greater")
    groups = build_localization_groups(production_paths, ranked)
    base = {
        "ambiguity_score_gap": ambiguity_score_gap,
        "candidate_groups": groups,
        "selected_group_id": "",
        "human_selection_required": False,
    }
    if not groups:
        return [], [], {**base, "decision": "insufficient"}
    if candidate_patch_scoped:
        return list(production_paths), [], {
            **base,
            "decision": "legacy_candidate_patch_scope",
            "selected_group_id": "legacy-candidate-patch",
        }
    if selected_group_id:
        selected = next(
            (group for group in groups if group["group_id"] == selected_group_id),
            None,
        )
        if selected is None:
            valid = ", ".join(str(group["group_id"]) for group in groups)
            raise ValueError(
                f"unknown --select-localization-group {selected_group_id!r}; valid groups: {valid}"
            )
        other_files = [
            path
            for group in groups
            if group is not selected
            for path in group["files"]
        ]
        return list(selected["files"]), other_files, {
            **base,
            "decision": "human_selected",
            "selected_group_id": selected_group_id,
        }

    top = groups[0]
    close = [
        group for group in groups[1:]
        if int(group["score_gap_from_top"]) <= ambiguity_score_gap
    ]
    if close and not bool(top["authoritative_root_cause"]):
        return [], list(production_paths), {
            **base,
            "decision": "ambiguous",
            "human_selection_required": True,
            "ambiguous_group_ids": [top["group_id"], *[group["group_id"] for group in close]],
        }
    selected_files = list(top["files"])
    other_files = [
        path
        for group in groups[1:]
        for path in group["files"]
    ]
    return selected_files, other_files, {
        **base,
        "decision": "resolved",
        "selected_group_id": str(top["group_id"]),
    }


def build_localization_trace(
    *,
    query_hint: str,
    exact_identifiers: Sequence[str],
    context_pack: Dict[str, Any],
    ranked: Dict[str, PathHit],
    localization: Dict[str, Any],
    allowed_prod: Sequence[str],
    required_tests: Sequence[str],
    repo_dir: Optional[Path],
) -> Dict[str, Any]:
    context_records = {
        str(item.get("path")): item
        for item in context_pack.get("context_files") or []
        if isinstance(item, dict) and item.get("path")
    }
    groups = localization.get("candidate_groups") or []
    selected_group_id = str(localization.get("selected_group_id") or "")
    source_symbols: List[Dict[str, Any]] = []
    for path in unique_preserve(
        path for group in groups for path in group.get("files") or []
    ):
        record = context_records.get(path) or {}
        names = unique_preserve(
            str(symbol.get("name"))
            for symbol in record.get("symbols") or []
            if isinstance(symbol, dict) and symbol.get("name")
        )
        source_symbols.append({
            "path": path,
            "symbols": names,
            "matched_terms": unique_preserve(str(item) for item in record.get("matched_terms") or []),
        })

    mappings: List[Dict[str, Any]] = []
    for test_path in required_tests:
        reasons: List[str] = []
        if test_path.startswith("regression-test/suites/"):
            reasons.append("issue-level regression contract")
        if directly_related_unit_test(test_path, allowed_prod):
            reasons.append("direct unit-test relationship to selected production surface")
        named = [identifier for identifier in exact_identifiers if test_path_names_identifier(test_path, [identifier])]
        if named:
            reasons.append("test path names issue identifier: " + ", ".join(named))
        if repo_dir is not None and exact_identifiers:
            occurrences = active_identifier_occurrence_count(repo_dir / test_path, exact_identifiers)
            if occurrences:
                reasons.append(f"active issue identifier occurrences={occurrences}")
        hit = ranked.get(test_path)
        if hit is not None:
            reasons.extend(hit.reasons)

        if selected_group_id and selected_group_id != "legacy-candidate-patch":
            group_ids = [selected_group_id]
        else:
            if test_path.startswith("be/test/"):
                group_ids = [
                    str(group.get("group_id")) for group in groups
                    if any(str(path).startswith("be/") for path in group.get("files") or [])
                ]
            elif "/src/test/" in test_path and test_path.startswith("fe/"):
                group_ids = [
                    str(group.get("group_id")) for group in groups
                    if any(str(path).startswith("fe/") for path in group.get("files") or [])
                ]
            else:
                group_ids = [str(group.get("group_id")) for group in groups]
        group_ids = unique_preserve(group_id for group_id in group_ids if group_id)
        source_files = unique_preserve(
            str(path)
            for group in groups
            if str(group.get("group_id")) in group_ids
            for path in group.get("files") or []
        )
        mappings.append({
            "test_path": test_path,
            "group_ids": group_ids,
            "source_files": source_files,
            "semantic_identifiers": unique_preserve(named),
            "reasons": unique_preserve(reasons) or ["ranked executable test selected by patch plan"],
        })

    expansion = context_pack.get("production_expansion") if isinstance(context_pack.get("production_expansion"), dict) else {}
    return {
        "problem_semantics": {
            "query": query_hint,
            "exact_identifiers": unique_preserve(exact_identifiers),
            "active_profiles": unique_preserve(str(item) for item in expansion.get("active_profiles") or []),
        },
        "source_symbols": source_symbols,
        "candidate_group_ids": [str(group.get("group_id")) for group in groups],
        "selected_group_id": selected_group_id,
        "required_test_mappings": mappings,
        "unmapped_required_tests": [
            item["test_path"] for item in mappings if not item["group_ids"]
        ],
        "context_budget": context_pack.get("context_budget") or {},
    }


def build_manifest(args: argparse.Namespace) -> Dict[str, Any]:
    patch_plan = read_json(args.patch_plan)
    context_pack = read_json(args.context_pack)
    spec_change = read_json(args.spec_change)
    evidence = read_yaml(args.evidence)

    case_receipt = (patch_plan.get("inputs") or {}).get("scope_review")
    reviewed_parents = [
        row
        for row in patch_plan.get("artifact_metadata", {}).get("parent_artifacts", [])
        if Path(row["path"]).parts[-2:] == ("scope-review", "approved.json")
    ]
    if reviewed_parents and (
        len(reviewed_parents) != 1 or case_receipt != reviewed_parents[0]["path"]
    ):
        raise ValueError("missing or changed per-case scope approval in native plan")
    if case_receipt:
        try:
            from cirrodata_skills import scope_resume
        except ModuleNotFoundError:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from cirrodata_skills import scope_resume
        case_root = Path(__file__).resolve().parents[1]
        case_path = Path(case_receipt)
        case_run, case_contract, case_proposal = scope_resume.approved(
            case_root, case_path, patch_plan["inputs"]["repo_dir"]
        )
        if case_proposal["origin"] == scope_resume.KIND:
            from cirrodata_skills.scope_publication import require_writer
            require_writer(case_run)
        if (
            args.candidate_patch
            or args.force_allow_manifest
            or args.select_localization_group
            or args.localization_review
            and Path(args.localization_review).resolve() != case_path
            or Path(args.output_dir).resolve() != case_run / "patch-apply"
        ):
            raise ValueError(
                "reviewed native resume cannot use scope overrides or another output directory"
            )
        suites = [r["path"] for r in case_proposal["bindings"]["test_reviews"]]
        golden = (
            "required"
            if scope_resume.scope.output_paths(
                case_proposal["bindings"]["test_reviews"]
            )
            else "none"
        )
        if (
            set(args.required_test or []) - set(suites)
            or set(args.regression_test_path or []) - set(suites)
            or args.regression_test_action not in ("auto", "modify_existing")
            or args.regression_golden_output not in ("", "auto", golden)
        ):
            raise ValueError(
                "explicit regression configuration conflicts with reviewed scope"
            )
        args.required_test = suites
        args.regression_test_path = suites
        args.regression_test_action = "modify_existing"
        args.regression_golden_output = golden
        args.localization_review=str(case_path)
    pp = patch_permission_state(patch_plan)
    ev = evidence_state(evidence)
    ranked = collect_ranked_paths(patch_plan, context_pack, spec_change)
    read_only_paths = {
        str(item["path"]) for item in (context_pack.get("read_only_context") or {}).get("files", [])
        if isinstance(item, dict) and item.get("path")
    }
    read_only_paths.update(str(item["path"]) for item in context_pack.get("context_files", [])
                           if isinstance(item, dict) and item.get("source") == "explicit-read-only-context" and item.get("path"))
    # Dependency evidence cannot enter production/test ranking, even when
    # duplicated in another upstream artifact or assigned a high score.
    ranked = {path: hit for path, hit in ranked.items() if path not in read_only_paths}
    repo_dir = repo_dir_from_plan(patch_plan)

    exact_identifiers = query_exact_identifiers(patch_plan, spec_change)
    query_hint_original = read_query_hint(patch_plan, spec_change)
    allowed_prod, review_context_files, rejected_path_candidates = collect_prod_from_ranked(
        ranked,
        max_items=args.max_allowed_files,
        min_score=args.min_allowed_file_score,
        exact_identifiers=exact_identifiers,
        query_hint=query_hint_original,
        truncate=False,
    )
    query_hint = query_hint_original.lower()
    if (
        allowed_prod
        and all(path.startswith("fe/") for path in allowed_prod)
        and not any(term in query_hint for term in (
            " be ", "backend", "runtime profile", "pipeline", "vectorized", "be/src/",
        ))
    ):
        review_context_files = [
            path for path in review_context_files
            if not path.startswith("be/")
        ]
    allowed_tests = collect_tests_from_ranked(
        ranked,
        max_items=args.max_allowed_test_files,
        repo_dir=repo_dir,
        exact_identifiers=exact_identifiers,
    )
    declared_tests = declarative_test_candidates(context_pack)
    allowed_tests = unique_preserve([*declared_tests, *allowed_tests])[
        :max(args.max_allowed_test_files, len(declared_tests))
    ]
    if is_typed_date_conversion_query(query_hint_original):
        focused_tests = [
            path for path in allowed_tests
            if {"cast", "date", "decimal"}.issubset(
                set(re.sub(r"[^a-z0-9]+", "_", path.lower()).split("_"))
            )
        ]
        if focused_tests:
            allowed_tests = focused_tests
    allowed_tests = add_paired_regression_outputs(allowed_tests, repo_dir)

    candidate_paths = parse_candidate_patch_paths(args.candidate_patch)
    if candidate_paths:
        candidate_set = set(candidate_paths)
        ranked_paths = list(ranked)
        allowed_prod = [path for path in candidate_paths if not is_test_artifact_path(path)]
        allowed_tests = [path for path in candidate_paths if is_test_artifact_path(path)]
        review_context_files = unique_preserve(
            [path for path in review_context_files if path not in candidate_set]
            + [path for path in ranked_paths if path not in candidate_set and path not in review_context_files]
        )

    compound_paths = [] if candidate_paths else required_compound_paths(query_hint_original, ranked)
    if compound_paths:
        group_key = "required-compound-scope:" + "|".join(compound_paths)
        group = {
            "group_id": localization_group_id(group_key),
            "group_key": group_key,
            "score": max(ranked[path].score for path in compound_paths),
            "files": compound_paths,
            "reasons": ["explicit must-cover compound scope from reviewed query"],
            "authoritative_root_cause": False,
            "score_gap_from_top": 0,
        }
        localized_prod = compound_paths
        localization_review = [path for path in allowed_prod if path not in compound_paths]
        localization = {
            "ambiguity_score_gap": args.ambiguity_score_gap,
            "candidate_groups": [group],
            "selected_group_id": group["group_id"],
            "human_selection_required": False,
            "decision": "required_compound_scope",
        }
        paired_tests = []
        for source_path in compound_paths:
            test_name = Path(source_path).stem + "Test.java"
            paired_tests.extend(
                path for path in ranked
                if is_test_path(path) and Path(path).name == test_name
            )
        allowed_tests = unique_preserve([*paired_tests, *allowed_tests])[:args.max_allowed_test_files]
    else:
        localized_prod, localization_review, localization = resolve_localization(
            allowed_prod,
            ranked,
            ambiguity_score_gap=args.ambiguity_score_gap,
            selected_group_id=args.select_localization_group,
            candidate_patch_scoped=bool(candidate_paths),
        )
    allowed_prod = localized_prod
    review_context_files = unique_preserve(localization_review + review_context_files)

    status = pp.get("status", "unknown")
    evidence_ok = ev.get("status") in {"reproduced", "imported_from_issue"}
    permission_ok = status in {"patch_allowed", "allowed", "ready_for_patch"}
    mode = "patch_manifest"
    blocked_reasons: List[str] = []
    if not permission_ok:
        mode = "investigation_only"
        blocked_reasons.append(f"patch_permission.status={status}")
    if not evidence_ok:
        mode = "investigation_only"
        blocked_reasons.append(f"evidence.reproduction.status={ev.get('status')}")
    # A budget is not evidence that a competing implementation disappeared.
    # Resolve groups using the full eligible pool, then refuse partial groups.
    omitted = (context_pack.get("context_budget") or {}).get("relevance_filter", {}).get(
        "omitted_source_candidates", 0)
    authoritative = any(group.get("authoritative_root_cause") for group in localization.get("candidate_groups", []))
    if (not authoritative and context_pack.get('artifact_metadata', {}).get('lineage_status') == 'bound'
            and 'omitted_source_candidates' not in (context_pack.get('context_budget') or {}).get('relevance_filter', {})):
        mode = 'investigation_only'
        blocked_reasons.append('localization_search_unverified: legacy context cannot prove candidate-pool completeness; regenerate context')
        review_context_files = unique_preserve([*allowed_prod, *review_context_files])
        allowed_prod = []
    if omitted and not authoritative:
        mode = "investigation_only"
        blocked_reasons.append("localization_search_incomplete: Context Pack omitted source candidates; rebuild with sufficient bounded context")
        review_context_files = unique_preserve([*allowed_prod, *review_context_files])
        allowed_prod = []
    if len(allowed_prod) > args.max_allowed_files:
        mode = "investigation_only"
        blocked_reasons.append("localization_scope_budget_exceeded: selected group exceeds max-allowed-files; do not truncate companion scope")
        review_context_files = unique_preserve([*allowed_prod, *review_context_files])
        allowed_prod = []
    if localization.get("decision") == "ambiguous":
        mode = "investigation_only"
        group_ids = ", ".join(localization.get("ambiguous_group_ids") or [])
        blocked_reasons.append(
            "localization_ambiguous: human selection required between candidate groups "
            + group_ids
        )
    elif not allowed_prod and not args.allow_test_only:
        mode = "investigation_only"
        blocked_reasons.append("no high-confidence allowed production files were found")

    if args.force_allow_manifest and localization.get("decision") != "ambiguous" and not any(
        reason.startswith(("localization_search_incomplete:", "localization_search_unverified:", "localization_scope_budget_exceeded:")) for reason in blocked_reasons
    ):
        mode = "patch_manifest_for_human_review"
        blocked_reasons.append("force_allow_manifest=true; human review required")

    if repo_dir is not None:
        for path in allowed_prod:
            target = repo_dir / path
            if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(repo_dir.resolve()):
                raise ValueError(f"MANIFEST_PRODUCTION_PATH_MISSING: {path}; verify the bound checkout")

    if args.required_test:
        required_tests = unique_preserve(
            path for raw in args.required_test
            if (path := normalize_path(raw)) and is_test_path(path)
        )
        if len(required_tests) != len(unique_preserve(args.required_test)):
            raise ValueError("--required-test must be a valid repository test path")
        declared_new = set(getattr(args, "regression_test_path", []) or []) if getattr(args, "regression_test_action", "") == "create_new" else set()
        for path in required_tests:
            if path in declared_new:
                continue
            target = repo_dir / path if repo_dir else None
            if target is None or not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(repo_dir.resolve()):
                raise ValueError(f"MANIFEST_REQUIRED_TEST_MISSING: {path}; use an existing bound test or declare create_new")
        allowed_tests = add_paired_regression_outputs(unique_preserve([*allowed_tests, *required_tests]), repo_dir)
    else:
        # Keep the execution contract minimal. Expected-output/helper artifacts
        # remain editable, and unit tests remain optional when issue-level SQL
        # regression coverage is available.
        required_tests = required_tests_from_contract(
            allowed_tests,
            context_pack,
            exact_identifiers=exact_identifiers,
        )

    regression_test_policy, allowed_tests, regression_policy_blockers = build_regression_test_policy(
        args,
        required_tests,
        allowed_tests,
        repo_dir,
        context_pack,
    )
    if regression_test_policy["action"] in {"modify_existing", "create_new"}:
        required_tests = unique_preserve([
            *required_tests,
            *regression_test_policy["test_files"],
        ])
    if regression_policy_blockers:
        mode = "investigation_only"
        blocked_reasons.extend(regression_policy_blockers)

    if read_only_paths & set([*allowed_prod, *allowed_tests, *required_tests]):
        raise ValueError("MANIFEST_READ_ONLY_CONTEXT_SCOPE_CONFLICT")
    review_context_files = unique_preserve([*review_context_files, *sorted(read_only_paths)])

    localization_trace = build_localization_trace(
        query_hint=query_hint_original,
        exact_identifiers=exact_identifiers,
        context_pack=context_pack,
        ranked=ranked,
        localization=localization,
        allowed_prod=allowed_prod,
        required_tests=required_tests,
        repo_dir=repo_dir,
    )

    manifest = {
        "schema_version": "1.1",
        "script_version": SCRIPT_VERSION,
        "generated_at": utc_now_iso(),
        "mode": mode,
        "blocked_reasons": blocked_reasons,
        "patch_permission": pp,
        "evidence_state": ev,
        "human_review_required": True,
        "localization": localization,
        "localization_trace": localization_trace,
        "allowed_files": allowed_prod,
        "allowed_test_files": allowed_tests,
        "forbidden_files": [],
        "review_context_files": review_context_files,
        "rejected_path_candidates": rejected_path_candidates[:50],
        "required_tests": required_tests,
        "regression_test_policy": regression_test_policy,
        "path_selection_policy": {
            "max_allowed_files": args.max_allowed_files,
            "max_allowed_test_files": args.max_allowed_test_files,
            "min_allowed_file_score": args.min_allowed_file_score,
            "notes": [
                "Non-repository labels such as query/issue, evidence-file, repo-index, and issue_or_ci are ignored.",
                "Only high-confidence production paths are editable; lower-confidence related files are review_context_files.",
                "Different high-confidence implementation groups within the ambiguity score gap block source edits until one stable group_id is selected by a human.",
                "A coding agent must not expand allowed_files without regenerating the manifest or human approval.",
                "The normal Candidate Patch flow treats this manifest as an editable upper bound; proposal and executor bind the exact patch subset.",
                "Exact identifiers named by the issue focus required tests on suites with substantial active call coverage.",
                "Checked-in .out files paired with selected Groovy suites are supplemental editable artifacts and are not executable required tests.",
                "Legacy/manual candidate_patch input narrows editable scope to its paths and is not part of the normal generation sequence.",
            ],
        },
        "edit_constraints": [
            "Do not edit files outside allowed_files or allowed_test_files.",
            "Use review_context_files for reading only unless the manifest is regenerated.",
            "Do not change generated files, thirdparty code, build output, docs, or .skill-runs artifacts unless explicitly allowed.",
            "For wrong-result issues, preserve SQL semantics and add/keep regression validation.",
            "Re-run post-patch checks before considering the patch complete.",
        ],
        "review_focus": [
            "evidence gate is satisfied before code changes",
            "patch scope is minimal",
            "allowed_files are high-confidence implementation candidates, not every related file",
            "required regression tests cover the issue behavior",
            "planner/runtime semantics are preserved",
        ],
        "inputs": {
            "patch_plan": args.patch_plan,
            "context_pack": args.context_pack,
            "spec_change": args.spec_change,
            "evidence": args.evidence,
            "candidate_patch": args.candidate_patch,
        },
    }
    declared = context_pack.get('localization_rules') or {}
    if declared.get('semantic_review_required'):
        declared_prod = {item['path'] for item in declared.get('production_candidates', [])}
        declared_tests = {item['path'] for item in declared.get('test_candidates', [])}
        if not declared_tests or not set(required_tests) <= declared_tests:
            manifest['mode'] = 'investigation_only'
            manifest['blocked_reasons'].append('semantic_review_test_selection_missing')
        if args.force_allow_manifest or candidate_paths:
            manifest['mode'] = 'investigation_only'
            manifest['blocked_reasons'].append('semantic_review_override_forbidden')
        if manifest['mode'] == 'patch_manifest' and not manifest['blocked_reasons']:
            if not set(allowed_prod) <= declared_prod:
                raise ValueError('semantic review cannot promote index-only production candidates')
            manifest['semantic_review'] = {
                'status': 'required', 'rule_ids': declared['rule_ids'],
                'candidate_files': list(allowed_prod), 'execution_authorized': False,
            }
            manifest['mode'] = 'semantic_review_required'
            manifest['blocked_reasons'] = ['semantic_review_required']
        manifest['review_context_files'] = unique_preserve([*manifest['review_context_files'], *allowed_prod])
        manifest['allowed_files'] = []
    if case_receipt:
        native = attach_artifact_metadata(
            manifest,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_edit_manifest",
            producer_name="apply_patch_plan.py",
            producer_version=SCRIPT_VERSION,
            output_path=case_run / "patch-apply/patch-edit-manifest.json",
            parent_paths=[
                args.patch_plan,
                args.context_pack,
                args.spec_change,
                args.evidence,
            ],
        )
        scope_resume.check_native(
            case_root, case_run, case_contract, case_proposal, native, case_path
        )
        original = case_run / "scope-review/native-source.json"
        if original.exists():
            previous = scope_resume.document(scope_resume.inside(case_run, original))
            scope_resume.check_native(
                case_root, case_run, case_contract, case_proposal, previous, case_path
            )
            if scope_resume.scope.authority_fields(
                previous
            ) != scope_resume.scope.authority_fields(native):
                raise ValueError("native scope differs from sealed generation")
        else:
            scope_resume.scope.seal(case_run,original.name,native)
    if getattr(args, 'localization_review', ''):
        try:
            from cirrodata_skills.localization_review import narrow_manifest
        except ModuleNotFoundError as exc:
            if exc.name != 'cirrodata_skills':
                raise
            # Make launches this file as a script, whose sys.path starts at
            # scripts/, not the source checkout root. Installed packages keep
            # their normal import path; only a source checkout needs this root.
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from cirrodata_skills.localization_review import narrow_manifest
        manifest = narrow_manifest(Path(__file__).resolve().parents[1], manifest, Path(args.localization_review), repo_dir)
    return manifest


def render_plan(manifest: Dict[str, Any]) -> str:
    lines = [
        "# Patch Apply Plan",
        "",
        f"Script version: `{SCRIPT_VERSION}`",
        f"Generated at: `{manifest.get('generated_at')}`",
        f"Mode: `{manifest.get('mode')}`",
        "",
        "## Patch Permission",
        "",
        f"- Status: `{manifest.get('patch_permission', {}).get('status', 'unknown')}`",
        f"- Reason: {manifest.get('patch_permission', {}).get('reason', 'not provided')}",
        "",
        "## Evidence State",
        "",
        f"- Reproduction status: `{manifest.get('evidence_state', {}).get('status', 'unknown')}`",
        f"- Source: `{manifest.get('evidence_state', {}).get('source', 'unknown')}`",
        f"- Confidence: `{manifest.get('evidence_state', {}).get('confidence', 'unknown')}`",
        "",
    ]
    if manifest.get("blocked_reasons"):
        lines += ["## Blocked Reasons", ""]
        lines += [f"- {r}" for r in manifest["blocked_reasons"]]
        lines.append("")
    localization = manifest.get("localization") or {}
    lines += [
        "## Localization Decision",
        "",
        f"- Decision: `{localization.get('decision', 'unknown')}`",
        f"- Selected group: `{localization.get('selected_group_id') or 'none'}`",
        f"- Human selection required: `{str(bool(localization.get('human_selection_required'))).lower()}`",
        "",
        "### Candidate Groups",
        "",
    ]
    for group in localization.get("candidate_groups") or []:
        lines.append(
            f"- `{group.get('group_id')}` score={group.get('score')} "
            f"gap={group.get('score_gap_from_top')}: "
            + ", ".join(f"`{path}`" for path in group.get("files") or [])
        )
    if not localization.get("candidate_groups"):
        lines.append("- none")
    lines.append("")
    trace = manifest.get("localization_trace") or {}
    semantics = trace.get("problem_semantics") or {}
    lines += ["## Localization Trace", ""]
    lines.append(
        "- Exact identifiers: "
        + (", ".join(f"`{item}`" for item in semantics.get("exact_identifiers") or []) or "none")
    )
    lines.append(
        "- Context payload: "
        f"`{(trace.get('context_budget') or {}).get('used_total_bytes', 'unknown')}` bytes"
    )
    lines.append("")
    lines.append("### Required Test Mappings")
    lines.append("")
    for mapping in trace.get("required_test_mappings") or []:
        lines.append(
            f"- `{mapping.get('test_path')}` -> "
            + (", ".join(f"`{item}`" for item in mapping.get("group_ids") or []) or "unmapped")
        )
        for reason in mapping.get("reasons") or []:
            lines.append(f"  - {reason}")
    if not trace.get("required_test_mappings"):
        lines.append("- none")
    lines.append("")
    lines += ["## Allowed Production Files", ""]
    lines += [f"- `{p}`" for p in manifest.get("allowed_files", [])] or ["- none"]
    lines += ["", "## Allowed Test Files", ""]
    lines += [f"- `{p}`" for p in manifest.get("allowed_test_files", [])] or ["- none"]
    lines += ["", "## Review Context Files", ""]
    lines += [f"- `{p}`" for p in manifest.get("review_context_files", [])[:30]] or ["- none"]
    lines += ["", "## Required Tests", ""]
    lines += [f"- `{t}`" for t in manifest.get("required_tests", [])] or ["- none"]
    policy = manifest.get("regression_test_policy") or {}
    lines += ["", "## Regression Test Authoring", ""]
    lines.append(f"- Action: `{policy.get('action', 'legacy')}`")
    lines.append(f"- Decision source: `{policy.get('decision_source', 'legacy')}`")
    lines.append(f"- Validation: `{policy.get('validation', 'not_applicable')}`")
    for path in policy.get("test_files") or []:
        lines.append(f"- Test file: `{path}`")
    for path in policy.get("expected_output_files") or []:
        lines.append(f"- Expected output: `{path}`")
    waiver = policy.get("waiver") or {}
    if waiver.get("reason"):
        lines.append(f"- Waiver: {waiver.get('reviewer')} at {waiver.get('reviewed_at')}: {waiver.get('reason')}")
    lines += ["", "## Path Selection Policy", ""]
    for note in manifest.get("path_selection_policy", {}).get("notes", []):
        lines.append(f"- {note}")
    lines += ["", "## Edit Constraints", ""]
    lines += [f"- {c}" for c in manifest.get("edit_constraints", [])]
    lines += ["", "## Review Focus", ""]
    lines += [f"- {r}" for r in manifest.get("review_focus", [])]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate controlled patch edit manifest from CirroData Agent artifacts.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    parser.add_argument("--patch-plan", default=".skill-runs/patch-plan.json")
    parser.add_argument("--context-pack", default=".skill-runs/context-pack/context-pack.json")
    parser.add_argument("--spec-change", default=".skill-runs/spec-change/spec-change.json")
    parser.add_argument("--evidence", default=".skill-runs/evidence.yaml")
    parser.add_argument("--candidate-patch", default=None, help="Legacy/manual input that narrows editable scope to exact patch paths; do not use in the normal Candidate Patch sequence.")
    parser.add_argument("--required-test", action="append", default=[], help="Executable test path required after the patch; repeat as needed.")
    parser.add_argument(
        "--regression-test-action",
        choices=("auto", "modify_existing", "create_new", "not_required"),
        default="auto",
        help="Declare whether the Candidate must modify, create, or explicitly waive a Groovy regression test.",
    )
    parser.add_argument(
        "--regression-test-path",
        action="append",
        default=[],
        help="Existing or new regression-test/suites/**/*.groovy path; repeat as needed.",
    )
    parser.add_argument(
        "--regression-not-required-reason",
        default="",
        help="Human-reviewed reason for an explicit not_required regression-test action.",
    )
    parser.add_argument("--regression-waiver-reviewer", default="")
    parser.add_argument("--regression-waiver-reviewed-at", default="")
    parser.add_argument("--regression-golden-output", choices=("", "auto", "required", "none"), default="")
    parser.add_argument("--output-dir", default=".skill-runs/patch-apply")
    parser.add_argument("--allow-test-only", action="store_true", help="Allow a manifest that only edits tests.")
    parser.add_argument("--force-allow-manifest", action="store_true", help="Emit a human-review manifest even when gates are not satisfied.")
    parser.add_argument("--max-allowed-files", type=int, default=6, help="Maximum editable production files in allowed_files.")
    parser.add_argument("--max-allowed-test-files", type=int, default=12, help="Maximum editable test files in allowed_test_files.")
    parser.add_argument("--min-allowed-file-score", type=int, default=35, help="Minimum confidence score for editable production files.")
    parser.add_argument(
        "--ambiguity-score-gap",
        type=int,
        default=DEFAULT_AMBIGUITY_SCORE_GAP,
        help="Block when the second implementation group is within this score gap of the top group.",
    )
    parser.add_argument('--localization-review', default='', help='Approved, run-bound narrowing receipt; cannot unlock or widen scope')
    parser.add_argument(
        "--select-localization-group",
        default="",
        help="Human-reviewed stable group_id used to resolve an ambiguous localization manifest.",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite output files.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(SCRIPT_VERSION)
        return 0

    out = Path(args.output_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "patch-edit-manifest.json"
    plan_path = out / "patch-apply-plan.md"
    if not args.force:
        for p in (manifest_path, plan_path):
            if p.exists():
                print(f"ERROR: output exists, pass --force to overwrite: {p}", file=sys.stderr)
                return 2

    manifest = attach_artifact_metadata(
        build_manifest(args),
        schema_version=SCHEMA_VERSION,
        artifact_type="patch_edit_manifest",
        producer_name="apply_patch_plan.py",
        producer_version=SCRIPT_VERSION,
        output_path=manifest_path,
        parent_paths=[args.patch_plan, args.context_pack, args.spec_change, args.evidence]
        + ([args.candidate_patch] if args.candidate_patch else [])
        + ([args.localization_review] if args.localization_review else []),
    )
    atomic_write_json(manifest_path, manifest)
    plan_path.write_text(render_plan(manifest), encoding="utf-8")

    print(f"Patch apply plan written to: {plan_path}")
    print(f"Patch edit manifest written to: {manifest_path}")
    print(f"Mode: {manifest.get('mode')}")
    print(f"Allowed production files: {len(manifest.get('allowed_files', []))}")
    print(f"Allowed test files: {len(manifest.get('allowed_test_files', []))}")
    print(f"Review context files: {len(manifest.get('review_context_files', []))}")
    if manifest.get("blocked_reasons"):
        print("Blocked reasons:")
        for r in manifest["blocked_reasons"]:
            print(f"- {r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
