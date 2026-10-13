#!/usr/bin/env python3
"""
Validate the Apache Doris Knowledge Map YAML files.

The script checks:
1. required files exist and parse as YAML;
2. required top-level keys exist;
3. IDs are unique inside important lists;
4. cross-file references are resolvable where possible;
5. repository paths referenced by the maps exist in a Doris checkout, when --repo-dir is provided;
6. confidence / needs_human_review metadata is present on records that are meant to be reviewed.

Example:
  python3 scripts/validate_knowledge_map.py \
    --knowledge-map-dir ./knowledge-map \
    --repo-dir ../doris \
    --report ./validation-report.md

The script intentionally avoids Doris-specific build steps. It only validates knowledge-map integrity.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    print("PyYAML is required. Install with: pip install pyyaml", file=sys.stderr)
    raise SystemExit(2) from exc


SCRIPT_VERSION = "2026-10-13-v3.5-exact-baseline-overlays"

REQUIRED_FILES = {
    "modules.yaml": ["modules"],
    "directories.yaml": ["root_directories"],
    "files.yaml": ["key_files"],
    "development-patterns.yaml": ["patterns"],
    "test-map.yaml": ["test_mappings"],
    "docs-map.yaml": ["doc_roots", "doc_change_mappings"],
    "risk-map.yaml": ["risk_taxonomy", "module_risks"],
    "review-rules.yaml": ["review_rules"],
    "pr-checklist.yaml": ["checklist_phases"],
    "router.yaml": ["module_routes", "pattern_routes"],
    "commands.yaml": ["commands"],
    "validation-rules.yaml": ["validation_phases"],
    "case-card-template.yaml": ["metadata", "classification"],
    "release-policy.yaml": ["versioning", "release_channels"],
    "localization-rules.yaml": ["schema_version", "rules"],
    "branch-capabilities.yaml": ["schema_version", "branches"],
    "branch-overlays.yaml": ["schema_version", "branches"],
}

SEVERITY_ORDER = {"info": 0, "warning": 1, "error": 2, "blocked": 3}
# Only these fields are treated as repository paths.
# Keep this list intentionally narrow. Fields such as suggested_tests,
# description, hints, review_focus, risk_points, and output_schema often
# contain prose or schema type names, not real paths.
PATH_KEYS = {
    "path",
    "paths",
    "directory",
    "directories",
    "related_paths",
    "likely_paths",
    "likely_doc_targets",
    "doc_targets",
    "test_paths",
    "related_tests",
    "production_roots",
    "review_context",
}

SCHEMA_OR_PROSE_LOCATION_MARKERS = (
    "input_schema",
    "output_schema",
    "report_schema",
    "template_schema",
    "example_schema",
    "description",
    "hints",
    "agent_hints",
    "review_focus",
    "risk_points",
    "suggested_tests",
)

KNOWLEDGE_MAP_FILE_LOCATION = "project.knowledge_maps"
SKIP_PATH_PREFIXES = ("http://", "https://", "git@", "mailto:")
NON_PATH_VALUES = {
    "FE",
    "BE",
    "Docs",
    "Cloud",
    "RegressionTest",
    "Java Unit Test",
    "C++ Unit Test",
    "Regression SQL Test",
    "Performance Test",
}


@dataclass
class Finding:
    severity: str
    code: str
    message: str
    file: Optional[str] = None
    location: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class ValidationState:
    findings: List[Finding] = field(default_factory=list)
    data: Dict[str, Any] = field(default_factory=dict)
    knowledge_dir: Path = Path(".")
    repo_dir: Optional[Path] = None

    def add(
        self,
        severity: str,
        code: str,
        message: str,
        file: Optional[str] = None,
        location: Optional[str] = None,
        suggestion: Optional[str] = None,
    ) -> None:
        if severity not in SEVERITY_ORDER:
            severity = "warning"
        self.findings.append(Finding(severity, code, message, file, location, suggestion))

    @property
    def status(self) -> str:
        if any(f.severity in {"blocked", "error"} for f in self.findings):
            return "BLOCKED"
        if any(f.severity == "warning" for f in self.findings):
            return "WARNING"
        return "PASS"


def normalize_token(value: Any) -> str:
    text = str(value or "").strip()
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", text)
    text = text.replace("/", "_").replace("-", "_").replace(" ", "_")
    text = re.sub(r"[^a-zA-Z0-9_]+", "", text)
    text = re.sub(r"_+", "_", text)
    return text.lower().strip("_")


def as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def load_yaml_files(state: ValidationState) -> None:
    for filename, required_keys in REQUIRED_FILES.items():
        path = state.knowledge_dir / filename
        if not path.exists():
            state.add("error", "FILE_MISSING", f"Required file is missing: {filename}", filename)
            continue
        try:
            with path.open("r", encoding="utf-8") as handle:
                content = yaml.safe_load(handle)
        except yaml.YAMLError as exc:
            state.add("error", "YAML_PARSE_ERROR", f"YAML parse failed: {exc}", filename)
            continue
        except OSError as exc:
            state.add("error", "FILE_READ_ERROR", f"Could not read file: {exc}", filename)
            continue
        if content is None:
            state.add("error", "EMPTY_YAML", "YAML file is empty", filename)
            continue
        if not isinstance(content, dict):
            state.add("error", "TOP_LEVEL_NOT_MAP", "Top-level YAML value must be a mapping/object", filename)
            continue
        state.data[filename] = content
        for key in required_keys:
            if key not in content:
                state.add("error", "REQUIRED_KEY_MISSING", f"Missing top-level key: {key}", filename)


def collect_records(data: Dict[str, Any], key: str) -> List[Dict[str, Any]]:
    value = data.get(key, [])
    return value if isinstance(value, list) else []


def validate_unique_ids(state: ValidationState, filename: str, list_key: str, id_keys: Sequence[str]) -> Set[str]:
    content = state.data.get(filename, {})
    records = collect_records(content, list_key)
    seen: Dict[str, int] = {}
    ids: Set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            state.add("warning", "RECORD_NOT_MAP", f"Record under {list_key}[{index}] is not a mapping", filename, f"{list_key}[{index}]")
            continue
        raw_id = next((record.get(k) for k in id_keys if record.get(k)), None)
        if not raw_id:
            state.add("warning", "ID_MISSING", f"Record has no ID key among {list(id_keys)}", filename, f"{list_key}[{index}]")
            continue
        norm = normalize_token(raw_id)
        ids.add(norm)
        seen[norm] = seen.get(norm, 0) + 1
    for norm, count in seen.items():
        if count > 1:
            state.add("error", "DUPLICATE_ID", f"Duplicate ID after normalization: {norm}", filename, list_key)
    return ids


def build_reference_sets(state: ValidationState) -> Dict[str, Set[str]]:
    refs: Dict[str, Set[str]] = {
        "modules": set(),
        "patterns": set(),
        "review_rules": set(),
        "risks": set(),
        "tests": set(),
        "docs": set(),
        "commands": set(),
    }

    for module in collect_records(state.data.get("modules.yaml", {}), "modules"):
        if isinstance(module, dict):
            for key in ("id", "name"):
                if module.get(key):
                    refs["modules"].add(normalize_token(module[key]))

    for pattern in collect_records(state.data.get("development-patterns.yaml", {}), "patterns"):
        if isinstance(pattern, dict):
            for key in ("id", "name"):
                if pattern.get(key):
                    refs["patterns"].add(normalize_token(pattern[key]))

    for rule in collect_records(state.data.get("review-rules.yaml", {}), "review_rules"):
        if isinstance(rule, dict):
            for key in ("id", "rule_id", "name"):
                if rule.get(key):
                    refs["review_rules"].add(normalize_token(rule[key]))

    risk_data = state.data.get("risk-map.yaml", {})
    for risk in collect_records(risk_data, "risk_taxonomy"):
        if isinstance(risk, dict):
            for key in ("id", "name", "risk_id"):
                if risk.get(key):
                    refs["risks"].add(normalize_token(risk[key]))
    for group_key in ("cross_cutting_risks", "pattern_risk_mapping", "file_risk_overrides"):
        for item in collect_records(risk_data, group_key):
            if isinstance(item, dict):
                for key in ("id", "risk", "risk_id", "name"):
                    if item.get(key):
                        refs["risks"].add(normalize_token(item[key]))
                for risk_name in as_list(item.get("risks") or item.get("risk_points")):
                    refs["risks"].add(normalize_token(risk_name))

    test_data = state.data.get("test-map.yaml", {})
    for item in collect_records(test_data, "test_mappings"):
        if isinstance(item, dict):
            for key in ("id", "change_area", "name"):
                if item.get(key):
                    refs["tests"].add(normalize_token(item[key]))
    for item in collect_records(test_data, "pattern_to_test_mapping"):
        if isinstance(item, dict):
            for test_name in as_list(item.get("tests") or item.get("test_mappings")):
                refs["tests"].add(normalize_token(test_name))

    docs_data = state.data.get("docs-map.yaml", {})
    for item in collect_records(docs_data, "doc_change_mappings"):
        if isinstance(item, dict):
            for key in ("id", "change_type", "name"):
                if item.get(key):
                    refs["docs"].add(normalize_token(item[key]))
    for item in collect_records(docs_data, "doc_roots"):
        if isinstance(item, dict):
            for key in ("id", "name", "path"):
                if item.get(key):
                    refs["docs"].add(normalize_token(item[key]))

    for command in collect_records(state.data.get("commands.yaml", {}), "commands"):
        if isinstance(command, dict):
            name = command.get("name")
            if name:
                refs["commands"].add(normalize_token(name))
                refs["commands"].add(str(name).strip())

    return refs


def validate_id_collections(state: ValidationState) -> None:
    validate_unique_ids(state, "modules.yaml", "modules", ("id", "name"))
    validate_unique_ids(state, "development-patterns.yaml", "patterns", ("id", "name"))
    validate_unique_ids(state, "review-rules.yaml", "review_rules", ("id", "rule_id", "name"))
    validate_unique_ids(state, "test-map.yaml", "test_mappings", ("id", "change_area", "name"))
    validate_unique_ids(state, "docs-map.yaml", "doc_change_mappings", ("id", "change_type", "name"))
    validate_unique_ids(state, "router.yaml", "module_routes", ("id", "name"))
    validate_unique_ids(state, "router.yaml", "pattern_routes", ("id", "name"))
    validate_unique_ids(state, "commands.yaml", "commands", ("name", "id"))
    validate_unique_ids(state, "localization-rules.yaml", "rules", ("id",))


def validate_localization_rules(state: ValidationState) -> None:
    content = state.data.get("localization-rules.yaml", {})
    if content.get("schema_version") != "cirrodata.localization-rules/v2":
        state.add("error", "LOCALIZATION_SCHEMA", "Unsupported localization-rules schema", "localization-rules.yaml")
    domains = content.get("domains") if isinstance(content.get("domains"), dict) else {}
    cost_classes = {"fe_incremental", "fe_full", "be_incremental", "be_full"}
    for domain_id, domain in domains.items():
        location = f"domains.{domain_id}"
        if not isinstance(domain, dict):
            state.add("error", "LOCALIZATION_DOMAIN_SHAPE", "Domain must be a mapping", "localization-rules.yaml", location)
            continue
        for field in ("activation_terms", "production_roots", "path_terms", "symbol_terms"):
            if not isinstance(domain.get(field), list):
                state.add("error", "LOCALIZATION_DOMAIN_SHAPE", f"Domain requires array field: {field}", "localization-rules.yaml", location)
    for index, rule in enumerate(collect_records(content, "rules")):
        location = f"rules[{index}]"
        match = rule.get("match") if isinstance(rule, dict) else None
        hypothesis = rule.get("hypothesis") if isinstance(rule, dict) else None
        if not isinstance(rule, dict) or not rule.get("id") or not isinstance(rule.get("priority"), int):
            state.add("error", "LOCALIZATION_RULE_SHAPE", "Rule requires id and integer priority", "localization-rules.yaml", location)
            continue
        if re.search(r"(?:issue[-_ ]?|#)\d{4,}", yaml.safe_dump(rule), re.IGNORECASE):
            state.add("error", "ISSUE_SPECIFIC_ROUTE", "Localization rules must not route by issue number", "localization-rules.yaml", location)
        if not isinstance(match, dict) or not (
            match.get("fallback") is True
            or any(match.get(key) for key in ("task_types", "modules_all", "modules_any", "keywords_all", "keywords_any"))
        ):
            state.add("error", "LOCALIZATION_MATCH", "Rule requires module or semantic keyword signals", "localization-rules.yaml", location)
        if rule.get("domain") not in domains:
            state.add("error", "LOCALIZATION_DOMAIN", f"Rule references unregistered domain: {rule.get('domain')}", "localization-rules.yaml", location)
        if not rule.get("applies_to_branches"):
            state.add("error", "LOCALIZATION_BRANCH", "Rule requires explicit applies_to_branches", "localization-rules.yaml", location)
        elif any(not re.fullmatch(r"branch-\d+\.\d+", str(branch)) for branch in rule.get("applies_to_branches") or []):
            state.add("error", "LOCALIZATION_BRANCH", "applies_to_branches entries must use branch-X.Y", "localization-rules.yaml", location)
        if not isinstance(hypothesis, dict) or any(not hypothesis.get(key) for key in ("layer", "confidence", "reason", "required_next_evidence")):
            state.add("error", "LOCALIZATION_HYPOTHESIS", "Rule hypothesis is incomplete", "localization-rules.yaml", location)
        for field in ("production_candidates", "test_candidates"):
            candidates = rule.get(field)
            if not isinstance(candidates, list):
                state.add("error", "LOCALIZATION_CANDIDATES", f"{field} must be an array", "localization-rules.yaml", location)
                continue
            for candidate_index, candidate in enumerate(candidates):
                candidate_location = f"{location}.{field}[{candidate_index}]"
                path = candidate.get("path") if isinstance(candidate, dict) else ""
                cost = candidate.get("build_cost_class") if isinstance(candidate, dict) else ""
                if not path or str(path).endswith("/"):
                    state.add("error", "LOCALIZATION_EDITABLE_DIRECTORY", f"{field} entries must name files, not directories", "localization-rules.yaml", candidate_location)
                if cost not in cost_classes:
                    state.add("error", "LOCALIZATION_BUILD_COST", f"Invalid build_cost_class: {cost}", "localization-rules.yaml", candidate_location)
                if field == "test_candidates" and (candidate.get("executable") is not True or not executable_test_path(str(path))):
                    state.add("error", "LOCALIZATION_TEST_EXECUTABLE", f"Test candidate is not a known executable test shape: {path}", "localization-rules.yaml", candidate_location)


def executable_test_path(path: str) -> bool:
    return bool(
        re.fullmatch(r"regression-test/suites/.+\.(?:groovy|sql)", path)
        or re.fullmatch(r"fe/.+/src/test/.+\.java", path)
        or re.fullmatch(r"be/test/.+\.(?:cpp|cc)", path)
    )


def validate_branch_maps(state: ValidationState) -> None:
    try:
        from scripts.validate_artifact_contract import validate_path
        from scripts.localization_rules import for_branch
    except ImportError:
        from validate_artifact_contract import validate_path
        from localization_rules import for_branch
    schema_dir = Path(__file__).resolve().parents[1] / "schemas"
    valid = True
    for filename in ("branch-capabilities.yaml", "branch-overlays.yaml"):
        result = validate_path(state.knowledge_dir / filename, schema_dir)
        for error in result["errors"]:
            valid = False
            state.add("error", "BRANCH_CONTRACT", error, filename)
    if not valid:
        return
    catalog = state.data["branch-capabilities.yaml"]["branches"]
    overlays = state.data["branch-overlays.yaml"]
    for branch, overlay in overlays["branches"].items():
        profile = catalog.get(branch)
        if not profile or profile["source_commit"] != overlay["source_commit"]:
            state.add("error", "BRANCH_BASELINE", "Overlay must bind its capability profile commit", "branch-overlays.yaml", branch)
            continue
        snapshots = [overlay, *overlay.get("baselines", {}).values()]
        if any(mapping["domain"] not in profile["domains"] for snapshot in snapshots for mapping in snapshot["mappings"]):
            state.add("error", "BRANCH_DOMAIN", "Mapping domain is outside the branch profile", "branch-overlays.yaml", branch)
        try:
            for_branch(state.data["localization-rules.yaml"], branch, overlays)
            for commit in overlay.get("baselines", {}):
                for_branch(state.data["localization-rules.yaml"], branch, overlays, commit)
        except (ValueError, KeyError, TypeError) as exc:
            state.add("error", "BRANCH_MAPPING", str(exc), "branch-overlays.yaml", branch)


def iter_nested(value: Any, path: str = "") -> Iterable[Tuple[str, Any]]:
    if isinstance(value, dict):
        for key, child in value.items():
            next_path = f"{path}.{key}" if path else str(key)
            yield next_path, child
            yield from iter_nested(child, next_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            next_path = f"{path}[{index}]"
            yield next_path, child
            yield from iter_nested(child, next_path)


def values_at_key(obj: Any, wanted_keys: Set[str]) -> Iterable[Tuple[str, Any]]:
    for location, value in iter_nested(obj):
        last = location.split(".")[-1]
        last = re.sub(r"\[\d+\]$", "", last)
        if last in wanted_keys:
            yield location, value


def validate_router_refs(state: ValidationState, refs: Dict[str, Set[str]]) -> None:
    router = state.data.get("router.yaml", {})
    route_sets = [
        ("modules", refs["modules"], "MODULE_REF_NOT_FOUND"),
        ("patterns", refs["patterns"], "PATTERN_REF_NOT_FOUND"),
        ("review_rules", refs["review_rules"], "REVIEW_RULE_REF_NOT_FOUND"),
        ("tests", refs["tests"], "TEST_REF_NOT_FOUND"),
        ("docs", refs["docs"], "DOC_REF_NOT_FOUND"),
        ("risks", refs["risks"], "RISK_REF_NOT_FOUND"),
    ]
    for location, value in iter_nested(router):
        if should_skip_reference_validation(location):
            continue
        if not isinstance(value, dict):
            continue
        output = value.get("output")
        if not isinstance(output, dict):
            continue
        for field, known, code in route_sets:
            for item in as_list(output.get(field)):
                norm = normalize_token(item)
                if norm and known and norm not in known:
                    state.add("warning", code, f"Router references unknown {field[:-1]}: {item}", "router.yaml", location)


def validate_command_refs(state: ValidationState) -> None:
    commands = collect_records(state.data.get("commands.yaml", {}), "commands")
    known_files = set(REQUIRED_FILES)
    for index, command in enumerate(commands):
        if not isinstance(command, dict):
            continue
        for used in as_list(command.get("uses")):
            if isinstance(used, str) and used.endswith(".yaml") and used not in known_files:
                state.add("warning", "COMMAND_USES_UNKNOWN_FILE", f"Command references an unknown YAML file: {used}", "commands.yaml", f"commands[{index}].uses")


def validate_knowledge_map_file_refs(state: ValidationState) -> None:
    known_files = set(REQUIRED_FILES)
    for filename in ("router.yaml", "commands.yaml"):
        content = state.data.get(filename, {})
        for location, value in iter_nested(content):
            if not is_knowledge_map_file_reference(location):
                continue
            for item in as_list(value):
                if isinstance(item, str) and item.endswith(".yaml") and item not in known_files:
                    state.add("warning", "KNOWLEDGE_MAP_FILE_NOT_FOUND", f"Knowledge map file reference is unknown: {item}", filename, location)


def validate_metadata(state: ValidationState) -> None:
    files_to_check = {
        "modules.yaml": "modules",
        "directories.yaml": "root_directories",
        "files.yaml": "key_files",
        "development-patterns.yaml": "patterns",
        "test-map.yaml": "test_mappings",
        "docs-map.yaml": "doc_change_mappings",
        "risk-map.yaml": "module_risks",
        "review-rules.yaml": "review_rules",
    }
    for filename, list_key in files_to_check.items():
        records = collect_records(state.data.get(filename, {}), list_key)
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                continue
            if "needs_human_review" not in record:
                state.add("info", "HUMAN_REVIEW_FIELD_MISSING", "Record does not declare needs_human_review", filename, f"{list_key}[{index}]")
            confidence = record.get("confidence")
            if confidence is not None and str(confidence) not in {"high", "medium", "low"}:
                state.add("warning", "INVALID_CONFIDENCE", f"Unexpected confidence value: {confidence}", filename, f"{list_key}[{index}]")


def looks_like_path(value: str) -> bool:
    value = value.strip()
    if not value or value in NON_PATH_VALUES:
        return False
    if value.startswith(SKIP_PATH_PREFIXES):
        return False
    if value.startswith("/"):
        return False
    if " " in value and "/" not in value:
        return False
    if value.startswith("$") or value.startswith("<"):
        return False
    if value.startswith("./"):
        return True
    if "/" in value:
        return True
    if re.search(r"\.(java|cpp|cc|h|hpp|proto|thrift|groovy|md|sh|py|yaml|yml|xml|cmake|json)$", value):
        return True
    return False


def normalize_repo_path(value: str) -> str:
    value = value.strip()
    value = value[2:] if value.startswith("./") else value
    return value.strip("/")




def is_schema_or_prose_location(location: str) -> bool:
    parts = re.split(r"\.|\[\d+\]", location)
    return any(part in SCHEMA_OR_PROSE_LOCATION_MARKERS for part in parts)


def is_knowledge_map_file_reference(location: str) -> bool:
    return location.startswith(KNOWLEDGE_MAP_FILE_LOCATION)


def should_skip_reference_validation(location: str) -> bool:
    return is_schema_or_prose_location(location) or is_knowledge_map_file_reference(location)


def should_skip_path_validation(location: str) -> bool:
    return is_schema_or_prose_location(location) or is_knowledge_map_file_reference(location)

def iter_path_candidates(state: ValidationState) -> Iterable[Tuple[str, str, str]]:
    for filename, content in state.data.items():
        if filename == "branch-overlays.yaml":
            continue  # Branch-specific paths require branch inspect against their exact checkout.
        for location, value in values_at_key(content, PATH_KEYS):
            if should_skip_path_validation(location):
                continue
            for item in as_list(value):
                if isinstance(item, str) and looks_like_path(item):
                    yield filename, location, item


def validate_repo_paths(state: ValidationState) -> None:
    if state.repo_dir is None:
        state.add("warning", "REPO_DIR_NOT_PROVIDED", "Repository path validation skipped because --repo-dir was not provided")
        return
    if not state.repo_dir.exists():
        state.add("error", "REPO_DIR_MISSING", f"Repository directory does not exist: {state.repo_dir}")
        return
    for filename, location, raw_path in iter_path_candidates(state):
        rel = normalize_repo_path(raw_path)
        if not rel:
            continue
        if any(token in rel for token in ("<", ">", "${")):
            continue
        full = state.repo_dir / rel
        if "*" in rel:
            matches = list(state.repo_dir.glob(rel))
            if not matches:
                state.add("warning", "PATH_GLOB_NO_MATCH", f"Path glob did not match anything: {raw_path}", filename, location)
        elif not full.exists():
            state.add("warning", "PATH_NOT_FOUND", f"Referenced path does not exist in repo: {raw_path}", filename, location)
    localization = state.data.get("localization-rules.yaml", {})
    for index, rule in enumerate(collect_records(localization, "rules")):
        if not isinstance(rule, dict):
            continue
        values = list(rule.get("review_context") or [])
        values += [item.get("path") for field in ("production_candidates", "test_candidates") for item in (rule.get(field) or []) if isinstance(item, dict)]
        for raw_path in values:
            if not isinstance(raw_path, str) or not looks_like_path(raw_path):
                continue
            full = state.repo_dir / normalize_repo_path(raw_path)
            if not full.exists():
                state.add("error", "LOCALIZATION_PATH_NOT_FOUND", f"Localization rule path does not exist in repo: {raw_path}", "localization-rules.yaml", f"rules[{index}]")


def validate_pr_rule_refs(state: ValidationState, refs: Dict[str, Set[str]]) -> None:
    pr = state.data.get("pr-checklist.yaml", {})
    known_rule_ids = refs["review_rules"]
    # Only validate explicit DR-* strings; prose may mention rule-like names.
    for location, value in iter_nested(pr):
        if isinstance(value, str):
            for match in re.findall(r"DR-[A-Z]+-\d+", value):
                if normalize_token(match) not in known_rule_ids:
                    state.add("warning", "PR_CHECKLIST_UNKNOWN_REVIEW_RULE", f"PR checklist mentions unknown review rule: {match}", "pr-checklist.yaml", location)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and re.fullmatch(r"DR-[A-Z]+-\d+", item):
                    if normalize_token(item) not in known_rule_ids:
                        state.add("warning", "PR_CHECKLIST_UNKNOWN_REVIEW_RULE", f"PR checklist references unknown review rule: {item}", "pr-checklist.yaml", location)


def validate_module_refs(state: ValidationState, refs: Dict[str, Set[str]]) -> None:
    known_modules = refs["modules"]
    module_key_names = {"module", "modules", "likely_modules", "matched_modules"}
    for filename, content in state.data.items():
        for location, value in values_at_key(content, module_key_names):
            if should_skip_reference_validation(location):
                continue
            for item in as_list(value):
                if not isinstance(item, str):
                    continue
                norm = normalize_token(item)
                if norm and known_modules and norm not in known_modules:
                    # Avoid warning on nested English descriptions that happen to use key names.
                    state.add("warning", "MODULE_REF_NOT_FOUND", f"Unknown module reference: {item}", filename, location)


def validate_pattern_refs(state: ValidationState, refs: Dict[str, Set[str]]) -> None:
    known_patterns = refs["patterns"]
    pattern_key_names = {"pattern", "patterns", "matched_patterns", "development_patterns"}
    for filename, content in state.data.items():
        for location, value in values_at_key(content, pattern_key_names):
            if should_skip_reference_validation(location):
                continue
            for item in as_list(value):
                if not isinstance(item, str):
                    continue
                norm = normalize_token(item)
                if norm and known_patterns and norm not in known_patterns:
                    state.add("warning", "PATTERN_REF_NOT_FOUND", f"Unknown development pattern reference: {item}", filename, location)


def run_validation(knowledge_dir: Path, repo_dir: Optional[Path]) -> ValidationState:
    state = ValidationState(knowledge_dir=knowledge_dir, repo_dir=repo_dir)
    load_yaml_files(state)
    validate_id_collections(state)
    validate_localization_rules(state)
    validate_branch_maps(state)
    refs = build_reference_sets(state)
    validate_router_refs(state, refs)
    validate_knowledge_map_file_refs(state)
    validate_command_refs(state)
    validate_pr_rule_refs(state, refs)
    validate_module_refs(state, refs)
    validate_pattern_refs(state, refs)
    validate_metadata(state)
    validate_repo_paths(state)
    return state


def finding_counts(findings: Sequence[Finding]) -> Dict[str, int]:
    counts = {"blocked": 0, "error": 0, "warning": 0, "info": 0}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return counts


def render_markdown(state: ValidationState) -> str:
    counts = finding_counts(state.findings)
    lines = [
        "# Doris Knowledge Map Validation Report",
        "",
        f"Status: **{state.status}**",
        "",
        "## Summary",
        "",
        f"- Knowledge map directory: `{state.knowledge_dir}`",
        f"- Repository directory: `{state.repo_dir}`" if state.repo_dir else "- Repository directory: not provided",
        f"- Blocked: {counts.get('blocked', 0)}",
        f"- Errors: {counts.get('error', 0)}",
        f"- Warnings: {counts.get('warning', 0)}",
        f"- Info: {counts.get('info', 0)}",
        "",
    ]
    if not state.findings:
        lines += ["No findings.", ""]
        return "\n".join(lines)

    order = ["blocked", "error", "warning", "info"]
    for severity in order:
        items = [f for f in state.findings if f.severity == severity]
        if not items:
            continue
        lines += [f"## {severity.upper()} findings", ""]
        for item in items:
            where = ""
            if item.file:
                where += f" `{item.file}`"
            if item.location:
                where += f" at `{item.location}`"
            lines.append(f"- **{item.code}**{where}: {item.message}")
            if item.suggestion:
                lines.append(f"  - Suggestion: {item.suggestion}")
        lines.append("")
    return "\n".join(lines)


def render_json(state: ValidationState) -> str:
    return json.dumps(
        {
            "status": state.status,
            "knowledge_map_dir": str(state.knowledge_dir),
            "repo_dir": str(state.repo_dir) if state.repo_dir else None,
            "counts": finding_counts(state.findings),
            "findings": [finding.__dict__ for finding in state.findings],
        },
        ensure_ascii=False,
        indent=2,
    )


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate Doris Knowledge Map YAML files.")
    parser.add_argument("--knowledge-map-dir", default="knowledge-map", help="Directory containing the knowledge-map YAML files.")
    parser.add_argument("--repo-dir", default=None, help="Optional Apache Doris repository checkout used for path validation.")
    parser.add_argument("--report", default="validation-report.md", help="Output report path. Use .json for JSON output.")
    parser.add_argument("--format", choices=["markdown", "json"], default=None, help="Report format. Defaults from --report extension.")
    parser.add_argument("--strict", action="store_true", help="Return non-zero exit code on warnings as well as errors.")
    parser.add_argument("--print-version", action="store_true", help="Print script version and exit.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(SCRIPT_VERSION)
        return 0
    knowledge_dir = Path(args.knowledge_map_dir).expanduser().resolve()
    repo_dir = Path(args.repo_dir).expanduser().resolve() if args.repo_dir else None
    report_path = Path(args.report).expanduser().resolve()
    report_format = args.format or ("json" if report_path.suffix.lower() == ".json" else "markdown")

    state = run_validation(knowledge_dir, repo_dir)
    output = render_json(state) if report_format == "json" else render_markdown(state)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(output, encoding="utf-8")

    print(f"Validator version: {SCRIPT_VERSION}")
    print(f"Validation status: {state.status}")
    print(f"Report written to: {report_path}")
    counts = finding_counts(state.findings)
    print(f"Findings: blocked={counts.get('blocked', 0)}, error={counts.get('error', 0)}, warning={counts.get('warning', 0)}, info={counts.get('info', 0)}")

    if state.status == "BLOCKED":
        return 1
    if args.strict and state.status == "WARNING":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
