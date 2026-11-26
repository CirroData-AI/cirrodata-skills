import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import yaml

from scripts import build_release_manifest, release_archive, release_readiness, validate_release_bundle
from scripts import validate_knowledge_map, validate_script_versions, validate_team_trial


def release_jdk_errors(workflow: dict) -> list[str]:
    steps = workflow['jobs']['release-package']['steps']
    installers = [(index, step) for index, step in enumerate(steps)
                  if str(step.get('uses', '')).startswith('actions/setup-java@')]
    builds = [index for index, step in enumerate(steps) if step.get('run') == 'make release-package']
    if len(installers) != 1 or len(builds) != 1:
        return ['release package requires one explicit JDK setup before its build']
    index, step = installers[0]
    settings = step.get('with') or {}
    if (index >= builds[0] or str(settings.get('java-version')) != '17'
            or settings.get('distribution') != 'temurin' or settings.get('set-default', True) is not True):
        return ['release package must select Temurin 17 for JAVA_HOME and PATH before smoke']
    return []


class ReleaseGovernanceTest(unittest.TestCase):
    def test_archived_development_plan_matches_historical_audit(self):
        root = Path(__file__).resolve().parents[1]
        audit = root / "evaluation/evidence/0.16.0/p1-formal-d9ff91e-v1/plan-audit.json"
        expected = json.loads(audit.read_text(encoding="utf-8"))["original_plan_sha256"]
        docs = root / "docs"
        for directory in (docs, docs / "archive/v0.16.0/development"):
            with self.subTest(directory=directory):
                plan = directory / "v0.16.0-development-plan.md"
                self.assertEqual(expected, hashlib.sha256(plan.read_bytes()).hexdigest())
                for name in ("v0.16.0-scope-freeze.md", "v0.16.0-development-validation.md"):
                    self.assertTrue((directory / name).is_file(), name)

    def test_release_ci_selects_jdk_17_before_installed_smoke(self):
        root = Path(__file__).resolve().parents[1]
        workflow = yaml.safe_load((root / '.github/workflows/ci.yml').read_text())
        self.assertEqual([], release_jdk_errors(workflow))

    def test_release_ci_rejects_missing_wrong_late_or_nondefault_jdk(self):
        root = Path(__file__).resolve().parents[1]
        original = yaml.safe_load((root / '.github/workflows/ci.yml').read_text())
        for kind in ('missing', 'wrong_version', 'late', 'not_default'):
            with self.subTest(kind=kind):
                workflow = copy.deepcopy(original)
                steps = workflow['jobs']['release-package']['steps']
                setup = next(step for step in steps if str(step.get('uses', '')).startswith('actions/setup-java@'))
                if kind == 'missing':
                    steps.remove(setup)
                elif kind == 'wrong_version':
                    setup['with']['java-version'] = '25'
                elif kind == 'late':
                    steps.remove(setup)
                    steps.append(setup)
                else:
                    setup['with']['set-default'] = False
                self.assertTrue(release_jdk_errors(workflow))

    def test_release_package_is_independent_from_human_approval_gate(self):
        root = Path(__file__).resolve().parents[1]
        makefile = (root / "Makefile").read_text(encoding="utf-8")
        self.assertIn("RELEASE_BUILD_PYTHON ?= python3", makefile)
        self.assertNotIn("--no-build-isolation", makefile)
        self.assertIn("release-package: release-check validate-release-archive\n", makefile)
        self.assertNotIn(
            "release-package: release-check validate-release-archive team-trial-gate",
            makefile,
        )

    def test_script_version_inventories_are_complete_and_synchronized(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual([], validate_script_versions.validate(root))

    def test_published_knowledge_map_has_no_empty_yaml_placeholders(self):
        root = Path(__file__).resolve().parents[1]
        empty = [str(path.relative_to(root)) for path in (root / "knowledge-map").rglob("*.yaml") if path.stat().st_size == 0]
        self.assertEqual([], empty)

    def test_published_workflow_commands_name_real_makefile_targets(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual([], validate_release_bundle.validate_documented_commands(root))

    def test_documented_command_drift_is_rejected(self):
        known = {"cirrodata-patch-plan"}
        stale_target = {"workflows/example.md": "```bash\nmake doris-patch-plan CIRRODATA_REPO=/repo\n```\n"}
        self.assertEqual(
            ["workflows/example.md documents unknown make target: doris-patch-plan"],
            validate_release_bundle.documented_command_errors(known, stale_target),
        )
        retired_variable = {"workflows/example.md": "```bash\nmake cirrodata-patch-plan DORIS_REPO=/repo\n```\n"}
        self.assertEqual(
            ["workflows/example.md documents retired variable: DORIS_REPO"],
            validate_release_bundle.documented_command_errors(known, retired_variable),
        )

    def test_documented_command_check_ignores_prose_outside_command_blocks(self):
        known = {"cirrodata-patch-plan"}
        prose = {"workflows/example.md": "Be sure to make sure DORIS_REPO= is never used.\n"}
        self.assertEqual([], validate_release_bundle.documented_command_errors(known, prose))

    def test_localization_knowledge_rules_are_valid(self):
        root = Path(__file__).resolve().parents[1]
        state = validate_knowledge_map.run_validation(root / "knowledge-map", None)
        self.assertFalse([finding for finding in state.findings if finding.severity in {"error", "blocked"}])

    def test_localization_rules_reject_issue_routes_and_editable_directories(self):
        state = validate_knowledge_map.ValidationState()
        state.data["localization-rules.yaml"] = {
            "schema_version": "cirrodata.localization-rules/v2",
            "domains": {
                "sql": {
                    "activation_terms": [],
                    "production_roots": ["fe/"],
                    "path_terms": [],
                    "symbol_terms": [],
                }
            },
            "rules": [{
                "id": "issue_51001_route",
                "priority": 1,
                "applies_to_branches": ["main"],
                "domain": "sql",
                "match": {"keywords_any": ["issue #51001"]},
                "production_candidates": [{"path": "be/src/vec/functions/", "build_cost_class": "be_incremental"}],
                "review_context": [],
                "test_candidates": [],
                "hypothesis": {
                    "layer": "BE",
                    "confidence": "low",
                    "reason": "bad route",
                    "required_next_evidence": ["test"],
                },
            }],
        }

        validate_knowledge_map.validate_localization_rules(state)
        codes = {finding.code for finding in state.findings}
        self.assertIn("ISSUE_SPECIFIC_ROUTE", codes)
        self.assertIn("LOCALIZATION_EDITABLE_DIRECTORY", codes)
        self.assertIn("LOCALIZATION_BRANCH", codes)

    def test_repository_structured_product_versions_match(self):
        root = Path(__file__).resolve().parents[1]
        expected = (root / "VERSION").read_text(encoding="utf-8").strip()
        case_catalog = yaml.safe_load((root / "examples" / "case-catalog.yaml").read_text(encoding="utf-8"))
        team_trial = yaml.safe_load((root / "release" / "team-trial-plan.yaml").read_text(encoding="utf-8"))
        self.assertEqual(expected, case_catalog["product_version"])
        self.assertEqual(expected, team_trial["product_version"])

    def write_wheel(self, wheel: Path, version: str) -> None:
        prefix = "pkg.data/data/share/cirrodata-skills/"
        with zipfile.ZipFile(wheel, "w") as archive:
            for path in validate_release_bundle.required_bundle_paths(version):
                archive.writestr(prefix + path, version if path == "VERSION" else "x")
            archive.writestr("cirrodata_skills/cli.py", "")
            archive.writestr("pkg.dist-info/entry_points.txt", "")
            archive.writestr(
                "pkg.dist-info/METADATA",
                f"Name: cirrodata-skills\nVersion: {version}\n",
            )

    def prepare_archive_inputs(self, root: Path) -> tuple[Path, Path]:
        version = "1.2.3"
        (root / "VERSION").write_text(version, encoding="utf-8")
        for relative in release_archive.document_paths(root):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(relative, encoding="utf-8")
        wheel = root / "test.whl"
        self.write_wheel(wheel, version)
        manifest = root / "release-manifest.json"
        manifest.write_text(
            json.dumps(build_release_manifest.build_manifest(wheel, root / "VERSION", root)),
            encoding="utf-8",
        )
        return wheel, manifest

    def test_release_archive_is_deterministic_and_checksum_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel, manifest = self.prepare_archive_inputs(root)
            archive_one = root / "one.tar.gz"
            archive_two = root / "two.tar.gz"
            checksums_one = root / "one.txt"
            checksums_two = root / "two.txt"
            release_archive.build_archive(wheel, manifest, root, archive_one, checksums_one)
            release_archive.build_archive(wheel, manifest, root, archive_two, checksums_two)
            self.assertEqual(release_archive.sha256(archive_one), release_archive.sha256(archive_two))
            self.assertEqual([], release_archive.validate_archive(wheel, manifest, archive_one, checksums_one, root))
            checksums_one.write_text("0" * 64 + f"  {wheel.name}\n", encoding="utf-8")
            errors = release_archive.validate_archive(wheel, manifest, archive_one, checksums_one, root)
            self.assertIn(f"checksum mismatch for {wheel.name}", errors)

    def trial_plan(self, *, passed: bool) -> dict:
        scenario_status = "passed" if passed else "pending"
        approval_status = "approved" if passed else "pending"
        return {
            "schema_version": "cirrodata.team-trial/v1",
            "product_version": "1.2.3",
            "scenarios": [
                {
                    "id": scenario_id,
                    "status": scenario_status,
                    "operator": "operator-a" if passed else None,
                    "completed_at": "2026-08-14T00:00:00Z" if passed else None,
                    "evidence": [f"evidence/{scenario_id}.json"] if passed else [],
                }
                for scenario_id in sorted(validate_team_trial.REQUIRED_SCENARIOS)
            ],
            "approvals": [
                {
                    "role": role,
                    "status": approval_status,
                    "reviewer": f"{role}-reviewer" if passed else None,
                    "reviewed_at": "2026-08-14T01:00:00Z" if passed else None,
                }
                for role in sorted(validate_team_trial.REQUIRED_APPROVALS)
            ],
        }

    def test_pending_team_trial_is_valid_contract_but_blocked_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "VERSION"
            plan = root / "team-trial.yaml"
            version.write_text("1.2.3", encoding="utf-8")
            plan.write_text(yaml.safe_dump(self.trial_plan(passed=False)), encoding="utf-8")
            contract_errors, _ = validate_team_trial.validate(plan, version, require_passed=False)
            gate_errors, _ = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertEqual([], contract_errors)
            self.assertTrue(any("is not passed" in error for error in gate_errors))
            self.assertTrue(any("is not approved" in error for error in gate_errors))

    def test_completed_team_trial_passes_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "VERSION"
            plan = root / "team-trial.yaml"
            version.write_text("1.2.3", encoding="utf-8")
            evidence_dir = root / "evidence"
            evidence_dir.mkdir()
            for scenario_id in validate_team_trial.REQUIRED_SCENARIOS:
                (evidence_dir / f"{scenario_id}.json").write_text("{}", encoding="utf-8")
            plan.write_text(yaml.safe_dump(self.trial_plan(passed=True)), encoding="utf-8")
            errors, details = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertEqual([], errors)
            self.assertEqual(4, details["passed_scenarios"])
            self.assertEqual(2, details["approved_roles"])

    def test_team_trial_verifies_optional_evidence_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "VERSION"
            plan = root / "team-trial.yaml"
            version.write_text("1.2.3", encoding="utf-8")
            evidence_dir = root / "evidence"
            evidence_dir.mkdir()
            payload = self.trial_plan(passed=True)
            for scenario_id in validate_team_trial.REQUIRED_SCENARIOS:
                evidence = evidence_dir / f"{scenario_id}.json"
                evidence.write_text("{}", encoding="utf-8")
            checksums = evidence_dir / "SHA256SUMS"
            checksums.write_text(
                "".join(
                    f"{hashlib.sha256((evidence_dir / f'{scenario_id}.json').read_bytes()).hexdigest()}  {scenario_id}.json\n"
                    for scenario_id in sorted(validate_team_trial.REQUIRED_SCENARIOS)
                ),
                encoding="utf-8",
            )
            payload["evidence_archive"] = {"root": "evidence", "checksums": "evidence/SHA256SUMS"}
            plan.write_text(yaml.safe_dump(payload), encoding="utf-8")
            errors, details = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertEqual([], errors)
            self.assertTrue(details["evidence_archive_verified"])
            (evidence_dir / "candidate_prepare_without_worktree_mutation.json").write_text(
                '{"tampered": true}', encoding="utf-8"
            )
            errors, details = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertTrue(any("evidence checksum mismatch" in error for error in errors))
            self.assertFalse(details["evidence_archive_verified"])
            checksums.write_text(
                "".join(
                    f"{hashlib.sha256((evidence_dir / f'{scenario_id}.json').read_bytes()).hexdigest()}  {scenario_id}.json\n"
                    for scenario_id in sorted(validate_team_trial.REQUIRED_SCENARIOS)
                    if scenario_id != "candidate_prepare_without_worktree_mutation"
                ),
                encoding="utf-8",
            )
            errors, details = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertTrue(any("archived evidence is not checksum-bound" in error for error in errors))
            self.assertFalse(details["evidence_archive_verified"])

    def test_team_trial_rejects_missing_evidence_and_same_reviewer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "VERSION"
            plan = root / "team-trial.yaml"
            version.write_text("1.2.3", encoding="utf-8")
            payload = self.trial_plan(passed=True)
            for approval in payload["approvals"]:
                approval["reviewer"] = "same-person"
            plan.write_text(yaml.safe_dump(payload), encoding="utf-8")
            errors, _ = validate_team_trial.validate(plan, version, require_passed=True)
            self.assertTrue(any("requires existing local or HTTPS evidence" in error for error in errors))
            self.assertIn(
                "release_owner and pilot_operator approvals must use different reviewers",
                errors,
            )

    def test_recommended_tag_uses_pep440_rc_mapping(self):
        self.assertEqual("v0.4.0-rc1", release_readiness.recommended_tag("0.4.0rc1"))

    def test_clean_bound_release_with_completed_trial_is_ready_for_human_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "source"
            artifacts = base / "artifacts"
            root.mkdir()
            artifacts.mkdir()
            (root / "VERSION").write_text("0.17.0", encoding="utf-8")
            for relative in release_archive.document_paths(root):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(relative, encoding="utf-8")
            evidence_dir = root / "evidence"
            evidence_dir.mkdir()
            for scenario_id in validate_team_trial.REQUIRED_SCENARIOS:
                (evidence_dir / f"{scenario_id}.json").write_text("{}", encoding="utf-8")
            team_plan = root / "team-trial.yaml"
            team_plan.write_text(yaml.safe_dump(dict(self.trial_plan(passed=True), product_version="0.17.0")), encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(root), "add", "."], check=True)
            subprocess.run(["git", "-C", str(root), "commit", "-qm", "release source"], check=True)
            from cirrodata_skills.release_binding import candidate_binding, binding_digest
            trial = yaml.safe_load(team_plan.read_text())
            trial['candidate_binding'] = candidate_binding(root, team_plan)
            for approval in trial['approvals']:
                approval['candidate_binding_sha256'] = binding_digest(trial['candidate_binding'])
            team_plan.write_text(yaml.safe_dump(trial))
            subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(root), 'commit', '-qm', 'record candidate-bound approvals'], check=True)
            wheel = artifacts / "test.whl"
            self.write_wheel(wheel, "0.17.0")
            manifest = artifacts / "release-manifest.json"
            manifest.write_text(
                json.dumps(build_release_manifest.build_manifest(wheel, root / "VERSION", root)),
                encoding="utf-8",
            )
            archive = artifacts / "release.tar.gz"
            checksums = artifacts / "checksums.txt"
            release_archive.build_archive(wheel, manifest, root, archive, checksums)
            report = release_readiness.evaluate(
                root=root,
                wheel=wheel,
                manifest_path=manifest,
                archive_path=archive,
                checksums=checksums,
                team_trial_plan=team_plan,
            )
            self.assertEqual("ready_for_human_release", report["status"])
            self.assertFalse(report["automatic_release_authorized"])
            (root / 'product.py').write_text('behavior_changed_after_approval = True\n')
            subprocess.run(['git', '-C', str(root), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(root), 'commit', '-qm', 'product changed without new approval'], check=True)
            manifest.write_text(json.dumps(build_release_manifest.build_manifest(wheel, root / 'VERSION', root)))
            release_archive.build_archive(wheel, manifest, root, archive, checksums)
            drifted = release_readiness.evaluate(root=root, wheel=wheel, manifest_path=manifest,
                archive_path=archive, checksums=checksums, team_trial_plan=team_plan)
            self.assertEqual('blocked', drifted['status'])
            self.assertTrue(any('content changed' in error for error in drifted['errors']))

    def test_readiness_cli_writes_derived_team_trial_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = root / "VERSION"
            plan = root / "team-trial.yaml"
            output = root / "readiness.json"
            trial_output = root / "team-trial-report.json"
            version.write_text("1.2.3", encoding="utf-8")
            plan.write_text(yaml.safe_dump(self.trial_plan(passed=False)), encoding="utf-8")
            blocked = {
                "status": "blocked",
                "errors": ["approval release_owner is not approved"],
                "team_trial": {"product_version": "1.2.3", "approved_roles": 0},
            }
            with mock.patch.object(release_readiness, "evaluate", return_value=blocked), \
                    mock.patch.object(
                        release_readiness,
                        "validate_team_trial",
                        return_value=(["approval release_owner is not approved"], {"approved_roles": 0}),
                    ), \
                    mock.patch(
                        "sys.argv",
                        [
                            "release_readiness.py", "--root", str(root), "--wheel", str(root / "x.whl"),
                            "--manifest", str(root / "manifest.json"), "--archive", str(root / "x.tar.gz"),
                            "--checksums", str(root / "checksums.txt"), "--team-trial-plan", str(plan),
                            "--team-trial-report", str(trial_output), "--output", str(output),
                        ],
                    ):
                self.assertEqual(1, release_readiness.main())
            report = json.loads(trial_output.read_text(encoding="utf-8"))
            self.assertEqual("blocked", report["status"])
            self.assertEqual(0, report["approved_roles"])


if __name__ == "__main__":
    unittest.main()
