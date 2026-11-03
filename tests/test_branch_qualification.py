import copy
import hashlib
import io
import json
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from cirrodata_skills import cli, qualification
from cirrodata_skills.repair_cycle_bootstrap import create_contract
from cirrodata_skills.run_status import build_status
from scripts import context_pack, localization_rules, patch_planner, validate_artifact_contract

ROOT = Path(__file__).resolve().parents[1]


class BranchQualificationTest(unittest.TestCase):
    def test_shared_semantics_and_branch_test_override_reach_both_consumers(self):
        original = localization_rules.load(ROOT / "knowledge-map/localization-rules.yaml")
        overlay = yaml.safe_load((ROOT / "knowledge-map/branch-overlays.yaml").read_text())
        mapping = overlay["branches"]["branch-4.0"]["mappings"][1]
        mapping["test_candidates"] = [{"path": "regression-test/suites/new/test_mod.groovy", "executable": True, "build_cost_class": "be_incremental"}]
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            rules_path = directory / "localization-rules.yaml"
            rules_path.write_text(yaml.safe_dump(original))
            (directory / "branch-overlays.yaml").write_text(yaml.safe_dump(overlay))
            with mock.patch.object(patch_planner, "LOCALIZATION_RULES", rules_path):
                cause = patch_planner.knowledge_map_root_cause("wrong_result_bugfix", ["BEExecution"], "mod(-2147483648,-1)", "branch-4.0")
            with mock.patch.object(context_pack, "LOCALIZATION_RULES", rules_path):
                contract = context_pack.localization_contract({"task": {"target_branch": "branch-4.0"}, "candidate_root_causes": [{"id": cause.id}]})
            self.assertEqual("regression-test/suites/new/test_mod.groovy", contract["test_candidates"][0]["path"])
            self.assertEqual("be_integer_modulo_boundary", cause.id)
            self.assertEqual(["branch-3.1"], next(rule for rule in original["rules"] if rule["id"] == cause.id)["applies_to_branches"])

    def test_duplicate_unknown_and_unsafe_mappings_stop(self):
        rules = localization_rules.load(ROOT / "knowledge-map/localization-rules.yaml")
        base = yaml.safe_load((ROOT / "knowledge-map/branch-overlays.yaml").read_text())
        for mode in ("duplicate", "unknown", "unsafe"):
            overlay = copy.deepcopy(base)
            mappings = overlay["branches"]["branch-4.0"]["mappings"]
            if mode == "duplicate":
                mappings.append(copy.deepcopy(mappings[0]))
            elif mode == "unknown":
                mappings[0]["rule_id"] = "unknown_rule"
            else:
                mappings[0]["production_candidates"] = [{"path": "../escape.cpp", "build_cost_class": "be_incremental"}]
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                localization_rules.for_branch(rules, "branch-4.0", overlay)

    def test_exact_historical_baseline_reaches_both_consumers_without_changing_release(self):
        commit = "a" * 40
        original = localization_rules.load(ROOT / "knowledge-map/localization-rules.yaml")
        overlay = yaml.safe_load((ROOT / "knowledge-map/branch-overlays.yaml").read_text())
        mapping = copy.deepcopy(overlay["branches"]["branch-4.0"]["mappings"][1])
        mapping["test_candidates"] = [{"path": "regression-test/suites/old/test_mod.groovy", "executable": True, "build_cost_class": "be_incremental"}]
        overlay["branches"]["branch-4.0"]["baselines"] = {commit: {"purpose": "historical_replay", "mappings": [mapping]}}
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            path = directory / "localization-rules.yaml"
            path.write_text(yaml.safe_dump(original))
            (directory / "branch-overlays.yaml").write_text(yaml.safe_dump(overlay))
            with mock.patch.object(patch_planner, "LOCALIZATION_RULES", path):
                cause = patch_planner.knowledge_map_root_cause("wrong_result_bugfix", ["BEExecution"], "mod(-1,-1)", "branch-4.0", commit)
            with mock.patch.object(context_pack, "LOCALIZATION_RULES", path):
                historical = context_pack.localization_contract({"task": {"target_branch": "branch-4.0"}, "inputs": {"source_commit": commit}, "candidate_root_causes": [{"id": cause.id}]})
                release = context_pack.localization_contract({"task": {"target_branch": "branch-4.0"}, "candidate_root_causes": [{"id": cause.id}]})
            self.assertEqual(mapping["test_candidates"], historical["test_candidates"])
            self.assertNotEqual(historical["test_candidates"], release["test_candidates"])
            self.assertEqual("historical_replay", qualification.selected_overlay(ROOT, overlay, "branch-4.0", commit)["purpose"])
            self.assertEqual(original, localization_rules.load(path))

    def test_historical_snapshot_rejects_aliases_release_shadowing_and_qualification_claims(self):
        original = localization_rules.load(ROOT / "knowledge-map/localization-rules.yaml")
        base = yaml.safe_load((ROOT / "knowledge-map/branch-overlays.yaml").read_text())
        for commit, purpose in (("HEAD", "historical_replay"), (base["branches"]["branch-4.0"]["source_commit"], "historical_replay"), ("a" * 40, "release_qualification")):
            overlay = copy.deepcopy(base)
            overlay["branches"]["branch-4.0"]["baselines"] = {commit: {"purpose": purpose, "mappings": []}}
            with self.subTest(commit=commit, purpose=purpose), self.assertRaises(ValueError):
                localization_rules.for_branch(original, "branch-4.0", overlay, commit)

    def test_41_uses_reviewed_function_path_and_unmapped_rules_stay_disabled(self):
        cause = patch_planner.knowledge_map_root_cause("wrong_result_bugfix", ["BEExecution"], "mod(1,2)", "branch-4.1")
        contract = context_pack.localization_contract({"task": {"target_branch": "branch-4.1"}, "candidate_root_causes": [{"id": cause.id}]})
        self.assertEqual("be/src/exprs/function/modulo.cpp", contract["production_candidates"][0]["path"])
        self.assertIsNone(patch_planner.knowledge_map_root_cause("wrong_result_bugfix", ["SchemaChange"], "modify distribution column", "branch-4.1"))

    def test_missing_branch_source_path_cannot_be_replaced_by_ranked_neighbors(self):
        payload = localization_rules.load(ROOT / "knowledge-map/localization-rules.yaml", target_branch="branch-4.0")
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "BRANCH_PATH_MISSING"):
                localization_rules.require_rule_paths(payload, {"be_integer_modulo_boundary"}, Path(temporary))

    def test_all_shipped_scenarios_have_verified_inputs(self):
        for path in (ROOT / "examples/replay-scenarios").glob("*/scenario.yaml"):
            value = qualification.validate_document(ROOT, path, "replay-scenario.schema.json")
            for item in value["files"]:
                source = qualification.safe_file(path.parent, item["path"])
                self.assertEqual(item["sha256"], hashlib.sha256(source.read_bytes()).hexdigest())

    def test_configuration_contracts_registered_and_strict(self):
        for filename in ("branch-capabilities.yaml", "branch-overlays.yaml"):
            self.assertEqual("pass", validate_artifact_contract.validate_path(ROOT / "knowledge-map" / filename, ROOT / "schemas")["status"])
        value = yaml.safe_load((ROOT / "knowledge-map/branch-capabilities.yaml").read_text())
        value["branches"]["branch-4.0"]["qualified"] = True
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid.yaml"
            path.write_text(yaml.safe_dump(value))
            self.assertEqual("failure", validate_artifact_contract.validate_path(path, ROOT / "schemas")["status"])

    def repository(self, directory):
        subprocess.run(["git", "init", "-q", str(directory)], check=True)
        (directory / "baseline").write_text("baseline")
        subprocess.run(["git", "-C", str(directory), "add", "baseline"], check=True)
        subprocess.run(["git", "-C", str(directory), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "baseline"], check=True)
        return subprocess.check_output(["git", "-C", str(directory), "rev-parse", "HEAD"], text=True).strip()

    def test_platform_inspection_and_selected_ref_do_not_promote_release_qualification(self):
        selected = "1" * 40
        with tempfile.TemporaryDirectory() as temporary:
            java_home = Path(temporary)
            (java_home / "bin").mkdir()
            (java_home / "bin/java").touch()
            with mock.patch.dict("os.environ", {"JAVA_HOME": str(java_home)}), \
                    mock.patch.object(qualification, "run_git", side_effect=lambda repo, *args: "" if args[0] == "status" else selected), \
                    mock.patch.object(qualification, "safe_file", return_value=java_home / "file"), \
                    mock.patch.object(qualification.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", 'openjdk version "17.0.18"')):
                for system in ("Darwin", "Linux"):
                    with self.subTest(system=system), mock.patch.object(qualification.platform, "system", return_value=system):
                        report = qualification.inspect_branch(ROOT, java_home, "branch-4.0", selected, "coupled", "selected-ref")
                        self.assertEqual("checked", report["status"])
                        self.assertFalse(report["repository"]["release_baseline_match"])
                        self.assertFalse(report["qualification_promoted"])
                        for domain in report["domains"].values():
                            self.assertEqual("passed", domain["repository_checked"])
                            self.assertEqual("pending", domain["tests_executed"])
                            self.assertEqual("pending", domain["repair_closed"])
                        strict = qualification.inspect_branch(ROOT, java_home, "branch-4.0", selected, "coupled")
                        self.assertIn("BRANCH_BASELINE_MISMATCH", {item["code"] for item in strict["blockers"]})
                        self.assertTrue(all(item["repository_checked"] == "pending" for item in strict["domains"].values()))

    def test_selected_ref_still_blocks_dirty_and_head_mismatch(self):
        for dirty, base in ((" M source.cpp", "1" * 40), ("", "2" * 40)):
            with self.subTest(dirty=dirty, base=base), \
                    mock.patch.object(qualification, "run_git", side_effect=lambda repo, *args: dirty if args[0] == "status" else ("1" * 40 if args == ("rev-parse", "HEAD") else base)), \
                    mock.patch.object(qualification, "safe_file", return_value=Path("/unused")), \
                    mock.patch.dict("os.environ", {}, clear=True):
                report = qualification.inspect_branch(ROOT, Path("/unused"), "branch-4.0", base, "coupled", "selected-ref")
                codes = {item["code"] for item in report["blockers"]}
                self.assertIn("REPOSITORY_DIRTY" if dirty else "BRANCH_BASELINE_MISMATCH", codes)
                self.assertTrue(all(item["repository_checked"] == "pending" for item in report["domains"].values()))

    def test_scenario_is_repeatable_new_run_and_preserves_clean_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            repo = directory / "repo"
            repo.mkdir()
            commit = self.repository(repo)
            pack_dir = directory / "pack"
            pack_dir.mkdir()
            sql = pack_dir / "repro.sql"
            sql.write_text("select 1;\n")
            value = {"schema_version": "cirrodata.replay-scenario/v1", "scenario_id": "semantic-sql", "purpose": "branch_qualification", "branch": "branch-4.0", "domain": "be_scalar", "baseline_commit": commit,
                     "files": [{"path": "repro.sql", "sha256": hashlib.sha256(sql.read_bytes()).hexdigest(), "kind": "input"}],
                     "expected_result": "1", "parameters": {}, "execution_steps": ["review and run repro.sql"], "cleanup_steps": ["no objects created"], "export_paths": ["test-runs/test-execution-report.json"]}
            pack = pack_dir / "pack.yaml"
            pack.write_text(yaml.safe_dump(value))
            for run in ("run-001", "run-002"):
                result = qualification.prepare_scenario(ROOT, pack, repo, directory / "workspace", run)
                self.assertTrue(result.is_file())
                self.assertEqual(sql.read_bytes(), (result.parent / "repro.sql").read_bytes())
            self.assertEqual("", subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True))
            with self.assertRaisesRegex(qualification.QualificationError, "already exists"):
                qualification.prepare_scenario(ROOT, pack, repo, directory / "workspace", "run-001")
            sql.write_text("changed")
            with self.assertRaisesRegex(qualification.QualificationError, "checksum mismatch"):
                qualification.prepare_scenario(ROOT, pack, repo, directory / "workspace", "run-003")
            self.assertFalse((directory / "workspace/inputs/run-003").exists())

    def test_missing_run_gates_never_promote_execution_or_closure(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            repo = directory / "repo"
            repo.mkdir()
            commit = self.repository(repo)
            workspace = directory / "workspace"
            input_path = workspace / "inputs/run-001/input.md"
            input_path.parent.mkdir(parents=True)
            input_path.write_text("mod semantics")
            create_contract(workspace_value=str(workspace), run_id="run-001", repo_value=str(repo),
                            base_ref=commit, query="mod semantics", evidence_values=[str(input_path)], control_root_value=str(ROOT))
            plan = workspace / "runs/run-001/patch-plan.json"
            plan.write_text(json.dumps({"task": {"target_branch": "branch-4.0"}, "candidate_root_causes": [{"id": "be_integer_modulo_boundary"}]}))
            original = qualification.validate_document
            def catalog(root, path, schema):
                value = original(root, path, schema)
                if schema == "branch-capabilities.schema.json":
                    value["branches"]["branch-4.0"]["source_commit"] = commit
                return value
            with mock.patch.object(qualification, "validate_document", side_effect=catalog):
                report = qualification.assess_run(ROOT, workspace, "run-001", "branch-4.0", "be_scalar")
                self.assertEqual("pending", report["levels"]["manifest_validated"])
                self.assertEqual("pending", report["levels"]["tests_executed"])
                self.assertEqual("pending", report["levels"]["repair_closed"])
                with self.assertRaisesRegex(qualification.QualificationError, "branch/domain"):
                    qualification.assess_run(ROOT, workspace, "run-001", "branch-3.1", "be_scalar")

    def test_planning_failure_is_bound_visible_and_does_not_request_unchanged_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            repo = directory / "repo"
            repo.mkdir()
            commit = self.repository(repo)
            workspace = directory / "workspace"
            source = workspace / "inputs/run-001/issue.yaml"
            source.parent.mkdir(parents=True)
            source.write_text("description: view analysis\n")
            create_contract(workspace_value=str(workspace), run_id="run-001", repo_value=str(repo),
                            base_ref=commit, query="view analysis", evidence_values=[str(source)], control_root_value=str(ROOT))
            run = workspace / "runs/run-001"
            (run / "run-manifest.json").write_text(json.dumps({"run_id": "run-001", "workflow": "patch_ready"}))
            (run / "evidence.yaml").write_text("evidence: {}\n")
            with mock.patch.dict("os.environ", {"RUN_ID": "run-001", "RUN_DIR": str(run)}), \
                    mock.patch.object(patch_planner, "build_plan", side_effect=ValueError("BRANCH_PATH_MISSING: old-test.groovy")):
                self.assertEqual(2, patch_planner.main(["--repo-dir", str(repo), "--base-ref", commit,
                    "--evidence-file", str(source), "--output-json", str(run / "patch-plan.json")]))
            failure_path = run / "patch-planning-failure.json"
            failure = json.loads(failure_path.read_text())
            self.assertEqual("BRANCH_PATH_MISSING", failure["code"])
            self.assertEqual("bound", failure["artifact_metadata"]["lineage_status"])
            self.assertEqual("pass", validate_artifact_contract.validate_path(failure_path, ROOT / "schemas")["status"])
            report = build_status(workspace, "run-001")
            self.assertEqual("blocked", report["status"])
            self.assertEqual("", report["next_command"])
            self.assertFalse(report["worktree_mutation_allowed"])
            self.assertTrue(report['investigation_guidance']['read_only'])
            self.assertFalse(report['investigation_guidance']['automatic_execution'])
            self.assertIn('investigation-status', report['investigation_guidance']['command'])
            failure['code'] = 'INPUT_LINEAGE_DRIFT'
            failure_path.write_text(json.dumps(failure))
            self.assertNotIn('investigation_guidance',build_status(workspace,'run-001'))
            failure["artifact_metadata"]["lineage_status"] = "unbound"
            failure_path.write_text(json.dumps(failure))
            self.assertEqual("ready", build_status(workspace, "run-001")["status"])
            self.assertEqual("", subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True))

    def test_portable_evidence_redacts_and_verifies_without_original_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            run = directory / "run"
            run.mkdir()
            (run / "report.log").write_text(f"source={run} password=topsecret hostname=private-node\n" + '"password": "quoted secret value"\nAuthorization: Bearer bearer-token\n')
            output = directory / "evidence.tar.gz"
            result = qualification.export_evidence(run, output, ["report.log"], ["private-node"])
            self.assertFalse(result["authoritative"])
            with tarfile.open(output) as archive:
                text = archive.extractfile("evidence/000.txt").read().decode()
                self.assertNotIn("topsecret", text)
                self.assertNotIn(str(run), text)
                self.assertNotIn("private-node", text)
                self.assertNotIn("quoted secret value", text)
                self.assertNotIn("bearer-token", text)
            shutil.rmtree(run)
            self.assertEqual("passed", qualification.verify_archive(output)["status"])
            with self.assertRaises(qualification.QualificationError):
                qualification.export_evidence(directory, output, ["missing"], [])

    def test_evidence_tampering_traversal_and_symlink_are_blocked(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            run = directory / "run"
            run.mkdir()
            (run / "report.log").write_text("passed")
            (run / "link").symlink_to(run / "report.log")
            for path in ("../outside", "link"):
                with self.assertRaises(qualification.QualificationError):
                    qualification.export_evidence(run, directory / "bad.tgz", [path], [])
            output = directory / "good.tgz"
            qualification.export_evidence(run, output, ["report.log"], [])
            with tarfile.open(output) as archive:
                manifest = archive.extractfile("archive-manifest.json").read()
            corrupted = directory / "corrupted.tgz"
            with tarfile.open(corrupted, "w:gz") as archive:
                for name, data in (("archive-manifest.json", manifest), ("evidence/000.txt", b"failed")):
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            with self.assertRaisesRegex(qualification.QualificationError, "checksum mismatch"):
                qualification.verify_archive(corrupted)

    def test_cli_exposes_explicit_scope(self):
        parser = cli.build_parser()
        args = parser.parse_args(["branch", "inspect", "--repo", "/repo", "--branch", "branch-4.0", "--base-ref", "4.0.8", "--deployment-mode", "coupled"])
        self.assertEqual(cli.command_branch_inspect, args.handler)
        args = parser.parse_args(["evidence", "verify", "--archive", "/archive.tgz"])
        self.assertEqual(cli.command_evidence_verify, args.handler)

    def test_real_exact_test_result_is_distinct_from_dry_run_and_extra_tests(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            log = directory / "test.log"
            log.write_text("passed")
            report = {"repo_dir": str(directory), "dry_run": False, "preflight_only": False,
                      "summary": {"status": "passed"}, "results": [{"path": "suite.groovy", "status": "passed", "returncode": 0, "command": "run suite", "log_file": str(log)}]}
            manifest = {"required_tests": ["suite.groovy"]}
            self.assertTrue(qualification.executed_tests_passed(report, manifest, directory, directory))
            report["dry_run"] = True
            self.assertFalse(qualification.executed_tests_passed(report, manifest, directory, directory))
            report["dry_run"] = False
            report["results"].append({**report["results"][0], "path": "extra.groovy"})
            self.assertFalse(qualification.executed_tests_passed(report, manifest, directory, directory))


if __name__ == "__main__":
    unittest.main()
