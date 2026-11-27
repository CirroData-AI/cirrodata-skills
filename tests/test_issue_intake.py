from __future__ import annotations

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cirrodata_skills import cli
from scripts import validate_artifact_contract


def invoke(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue(), err.getvalue()


class IssueIntakeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.repo = root / "doris"
        self.workspace = root / "workspace"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "config", "user.email", "test@example.com"], check=True)
        (self.repo / "source.cpp").write_text("int value = 1;\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.repo), "add", "source.cpp"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "commit", "-qm", "base"], check=True)
        self.run_id = "issue-51001-intake-v1"

    def configure(self) -> None:
        code, _, err = invoke("project", "configure", "--workspace", str(self.workspace),
                              "--repo", str(self.repo), "--base-ref", "HEAD")
        self.assertEqual(0, code, err)

    def draft(self, *, complete: bool) -> None:
        args = ["issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
                "--description", "add_months returns date for null offset"]
        if complete:
            args += ["--reproduction", "select add_months(date '2010-04-08', null)",
                     "--actual", "2010-04-08", "--expected", "NULL", "--doris-version", "3.1"]
        code, _, err = invoke(*args)
        self.assertEqual(0, code, err)

    def test_complete_draft_bind_list_and_resume(self) -> None:
        self.configure()
        self.draft(complete=True)
        code, output, _ = invoke("issue", "check", "--workspace", str(self.workspace),
                                  "--run-id", self.run_id, "--json")
        self.assertEqual(0, code)
        self.assertEqual("ready_to_bind", json.loads(output)["status"])
        draft = json.loads((self.workspace / "inputs" / self.run_id / "issue-draft.json").read_text())
        self.assertEqual("cirrodata.issue-draft/v2", draft["schema_version"])
        self.assertEqual("other", draft["problem_type"])
        self.assertEqual("real_issue", draft["validation_purpose"])
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(0, code, err)
        contract = json.loads((self.workspace / "runs" / self.run_id / "repair-cycle-input.json").read_text())
        self.assertEqual(str(self.repo.resolve()), contract["repository"]["path"])
        self.assertEqual(1, len(contract["evidence"]))
        code, output, _ = invoke("tasks", "list", "--workspace", str(self.workspace), "--json")
        self.assertEqual(0, code)
        listed = json.loads(output)[0]
        self.assertEqual(self.run_id, listed["run_id"])
        self.assertEqual("add_months returns date for null offset", listed["summary"])
        self.assertEqual("inputs_bound", listed["stage"])
        self.assertTrue(listed["next_action"])
        code, output, err = invoke("tasks", "resume", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id, "--json")
        self.assertEqual(0, code, err)
        self.assertEqual("inputs_bound", json.loads(output)["authoritative_stage"])
        self.assertEqual("", subprocess.check_output(
            ["git", "-C", str(self.repo), "status", "--porcelain"], text=True).strip())

    def test_handoff_reports_saved_first_pass_and_preserves_drift(self):
        import hashlib
        import shlex
        self.configure()
        self.draft(complete=True)
        select = ["--workspace", str(self.workspace), "--run-id", self.run_id]
        self.assertEqual(0, invoke("issue", "bind", *select)[0])
        resume = ["tasks", "resume", *select]
        original_json = invoke(*resume, "--json")
        code, output, err = invoke(*resume)
        self.assertEqual(0, code, err)
        self.assertIn("No saved first-pass", output)
        self.assertIn("replay investigate-v2", output)
        contract = self.workspace / "runs" / self.run_id / "repair-cycle-input.json"
        directory = self.workspace / "inputs" / self.run_id
        source = directory / "first-pass.json"
        raw = json.dumps({"schema_version": "cirrodata.localization-investigation/v2",
                          "baseline_commit": json.loads(contract.read_bytes())["repository"]["base_sha"],
                          "run_id": self.run_id, "input_sha256": hashlib.sha256(contract.read_bytes()).hexdigest()}).encode()
        source.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        receipt = directory / "first-pass.sha256"
        self.assertEqual(2, invoke(*resume)[0])
        receipt.write_text(f"{digest}  first-pass.json\n")
        code, output, err = invoke(*resume)
        self.assertEqual(0, code, err)
        command, = [line for line in output.splitlines() if line.startswith("cirrodata-skills replay investigation-status")]
        self.assertEqual(shlex.split(command)[-5:], ["--source-report", str(source.resolve()), "--source-sha256",
                                                     digest, "--summary-only"])
        self.assertNotIn("replay investigate-v2", output)
        self.assertIn("fragment parent", output)
        source.write_bytes(raw + b" ")
        code, output, _ = invoke(*resume)
        self.assertEqual(2, code)
        self.assertNotIn("--source-sha256", output)
        self.assertNotIn("replay investigate-v2", output)
        self.assertEqual(raw + b" ", source.read_bytes())
        self.assertEqual(original_json, invoke(*resume, "--json"))

    def test_missing_fields_are_visible_and_require_explicit_confirmation(self) -> None:
        self.configure()
        self.draft(complete=False)
        code, output, _ = invoke("issue", "check", "--workspace", str(self.workspace),
                                  "--run-id", self.run_id, "--json")
        self.assertEqual(2, code)
        self.assertEqual(["reproduction", "actual", "expected", "version"], json.loads(output)["missing_fields"])
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("missing issue fields", err)
        self.assertFalse((self.workspace / "runs" / self.run_id).exists())
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace),
                               "--run-id", self.run_id, "--allow-incomplete")
        self.assertEqual(0, code, err)

    def test_problem_and_validation_types_drive_evidence_gaps(self) -> None:
        self.configure()
        code, output, err = invoke(
            "issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
            "--description", "stream load truncates data", "--reproduction", "LOAD DATA INFILE ...",
            "--actual", "short value", "--expected", "full value", "--doris-version", "3.1",
            "--problem-type", "load", "--validation-purpose", "historical_replay", "--json",
        )
        self.assertEqual(0, code, err)
        report = json.loads(output)
        self.assertEqual("needs_information", report["status"])
        self.assertEqual(["execution_command or reproduction_sql", "baseline_commit"], report["missing_evidence"])
        code, output, err = invoke(
            "issue", "update", "--workspace", str(self.workspace), "--run-id", self.run_id,
            "--evidence-kind", "reproduction_sql", "--evidence-kind", "baseline_commit", "--json",
        )
        self.assertEqual(0, code, err)
        report = json.loads(output)
        self.assertEqual("ready_to_bind", report["status"])
        self.assertIn("not independent held-out", report["claim_boundary"])
        code, output, err = invoke(
            "issue", "update", "--workspace", str(self.workspace), "--run-id", self.run_id,
            "--replace-evidence-kinds", "--evidence-kind", "baseline_commit", "--json",
        )
        self.assertEqual(0, code, err)
        self.assertEqual(["execution_command or reproduction_sql"], json.loads(output)["missing_evidence"])

    def test_v1_draft_remains_readable(self) -> None:
        self.configure()
        root = self.workspace / "inputs" / self.run_id
        root.mkdir(parents=True)
        draft = {
            "schema_version": "cirrodata.issue-draft/v1", "run_id": self.run_id,
            "created_at": "2026-09-23T00:00:00Z", "updated_at": "2026-09-23T00:00:00Z",
            "issue_ref": "legacy", "fields": {
                "description": "wrong result", "reproduction": "select 1", "actual": "1",
                "expected": "0", "version": "3.1",
            }, "attachments": [],
        }
        (root / "issue-draft.json").write_text(json.dumps(draft), encoding="utf-8")
        (root / "issue.md").write_text(
            "# Issue legacy\n\n## Problem\n\nwrong result\n\n## Doris version\n\n3.1\n\n"
            "## Reproduction\n\nselect 1\n\n## Actual\n\n1\n\n## Expected\n\n0\n",
            encoding="utf-8",
        )
        code, output, err = invoke("issue", "check", "--workspace", str(self.workspace),
                                   "--run-id", self.run_id, "--json")
        self.assertEqual(0, code, err)
        self.assertEqual("legacy_unclassified", json.loads(output)["validation_purpose"])

    def test_redacted_diagnostic_reports_progress_without_issue_content(self) -> None:
        self.configure()
        self.draft(complete=True)
        self.assertEqual(0, invoke("issue", "update", "--workspace", str(self.workspace),
                                   "--run-id", self.run_id, "--expected", "still NULL")[0])
        self.assertEqual(0, invoke("issue", "bind", "--workspace", str(self.workspace),
                                   "--run-id", self.run_id)[0])
        code, output, err = invoke("tasks", "diagnose", "--workspace", str(self.workspace),
                                   "--run-id", self.run_id)
        self.assertEqual(0, code, err)
        report = json.loads(output)
        self.assertEqual("cirrodata.task-diagnostic/v1", report["schema_version"])
        self.assertEqual(1, report["input"]["revision_count"])
        self.assertTrue(report["progress"]["bound"])
        self.assertIsNotNone(report["timing"]["draft_to_bind_seconds"])
        self.assertNotIn("add_months", output)
        self.assertNotIn(str(self.repo), output)
        self.assertTrue(all(value is False for value in report["redaction"].values()))
        diagnostic = Path(self.temp.name) / "task-diagnostic.json"
        diagnostic.write_text(output, encoding="utf-8")
        result = validate_artifact_contract.validate_path(
            diagnostic, Path(__file__).resolve().parents[1] / "schemas",
        )
        self.assertEqual("pass", result["status"], result)

    def test_tampering_and_bound_update_are_rejected(self) -> None:
        self.configure()
        self.draft(complete=True)
        issue = self.workspace / "inputs" / self.run_id / "issue.md"
        issue.write_text("changed", encoding="utf-8")
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("drifted", err)
        code, _, err = invoke("issue", "update", "--workspace", str(self.workspace),
                               "--run-id", self.run_id, "--actual", "changed")
        self.assertEqual(0, code, err)
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(0, code, err)
        code, _, err = invoke("issue", "update", "--workspace", str(self.workspace),
                               "--run-id", self.run_id, "--actual", "later")
        self.assertEqual(2, code)
        self.assertIn("already bound", err)
        issue.write_text("changed again", encoding="utf-8")
        code, _, err = invoke("tasks", "resume", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("hash or size drifted", err)

    def test_dirty_repository_cannot_bind_and_other_workspace_is_not_listed(self) -> None:
        self.configure()
        self.draft(complete=True)
        code, output, _ = invoke("tasks", "list", "--workspace", str(self.workspace), "--json")
        self.assertEqual("ready_to_bind", json.loads(output)[0]["status"])
        code, output, _ = invoke("tasks", "list", "--workspace", str(self.workspace.parent / "other"), "--json")
        self.assertEqual(0, code)
        self.assertEqual([], json.loads(output))
        (self.repo / "source.cpp").write_text("int value = 2;\n", encoding="utf-8")
        code, _, err = invoke("issue", "bind", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("must be clean", err)

    def test_explicit_attachment_is_copied_and_checked(self) -> None:
        self.configure()
        attachment = Path(self.temp.name) / "repro.sql"
        attachment.write_text("select 1;\n", encoding="utf-8")
        args = ["issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
                "--description", "wrong result", "--reproduction", "run attached SQL",
                "--actual", "1", "--expected", "NULL", "--doris-version", "3.1",
                "--attachment", str(attachment)]
        self.assertEqual(0, invoke(*args)[0])
        attachment.write_text("source changed", encoding="utf-8")
        self.assertEqual(0, invoke("issue", "bind", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id)[0])
        contract = json.loads((self.workspace / "runs" / self.run_id / "repair-cycle-input.json").read_text())
        self.assertEqual(2, len(contract["evidence"]))
        copied = Path(contract["evidence"][1]["path"])
        self.assertEqual("select 1;\n", copied.read_text(encoding="utf-8"))
        copied.write_text("tampered", encoding="utf-8")
        code, _, err = invoke("tasks", "resume", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("hash or size drifted", err)

    def test_frozen_issue_draft_uses_attachment_bytes_independent_of_basename(self):
        from cirrodata_skills.bound_issue_source import (
            frozen_input_matches,
            declared_task_type,
        )
        from cirrodata_skills.repair_cycle_bootstrap import sha256_file

        self.configure()
        base = subprocess.check_output(
            ["git", "-C", self.repo, "rev-parse", "HEAD"], text=True
        ).strip()
        source = {
            "schema_version": "cirrodata.localization-input/v1",
            "source_policy": {
                "labels_available": False,
                "historical_patch_available": False,
            },
            "task_type": "wrong_result_bugfix",
            "issue_ref": "apache/doris#42",
            "description": "Numeric column mismatch",
            "reproduction": {"sql": "SELECT 1", "actual": "0", "expected": "1"},
        }
        path = Path(self.temp.name) / "issue.yaml"
        path.write_text(json.dumps(source))
        digest = sha256_file(path)
        code, _, err = invoke(
            "issue",
            "draft",
            "--workspace",
            str(self.workspace),
            "--run-id",
            self.run_id,
            "--issue-ref",
            source["issue_ref"],
            "--description",
            source["description"],
            "--problem-type",
            "wrong_result",
            "--validation-purpose",
            "historical_replay",
            "--evidence-kind",
            "baseline_commit",
            "--doris-version",
            base,
            "--reproduction",
            "SELECT 1",
            "--actual",
            "0",
            "--expected",
            "1",
            "--attachment",
            str(path),
            "--bind",
        )
        self.assertEqual(0, code, err)
        contract = json.loads(
            (
                self.workspace / "runs" / self.run_id / "repair-cycle-input.json"
            ).read_bytes()
        )
        attachment = Path(contract["evidence"][1]["path"])
        self.assertEqual("attachment-01-issue.yaml", attachment.name)
        self.assertTrue(
            frozen_input_matches(self.workspace.resolve(), contract, digest)
        )
        self.assertEqual(
            "wrong_result_bugfix",
            declared_task_type(self.workspace.resolve(), contract),
        )
        for rows in (
            list(reversed(contract["evidence"])),
            contract["evidence"] * 2,
            [contract["evidence"][0], {**contract["evidence"][1], "size": 0}],
        ):
            self.assertFalse(
                frozen_input_matches(
                    self.workspace.resolve(), {**contract, "evidence": rows}, digest
                )
            )
        attachment.write_text(json.dumps({**source, "description": "Changed input"}))
        self.assertFalse(
            frozen_input_matches(self.workspace.resolve(), contract, digest)
        )

    def test_attachment_preflight_does_not_leave_partial_draft(self) -> None:
        self.configure()
        valid = Path(self.temp.name) / "repro.sql"
        valid.write_text("select 1;\n", encoding="utf-8")
        missing = Path(self.temp.name) / "missing.log"
        code, _, err = invoke(
            "issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
            "--description", "wrong result", "--attachment", str(valid), "--attachment", str(missing),
        )
        self.assertEqual(2, code)
        self.assertIn("attachment must be a regular file", err)
        self.assertFalse((self.workspace / "inputs" / self.run_id).exists())

    def test_attachment_copy_failure_rolls_back_staged_files(self) -> None:
        self.configure()
        attachment = Path(self.temp.name) / "repro.sql"
        attachment.write_text("select 1;\n", encoding="utf-8")
        with patch("cirrodata_skills.issue_intake.shutil.copyfileobj", side_effect=OSError("copy failed")):
            code, _, err = invoke(
                "issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
                "--description", "wrong result", "--attachment", str(attachment),
            )
        self.assertEqual(2, code)
        self.assertIn("failed to save issue draft atomically", err)
        self.assertFalse((self.workspace / "inputs" / self.run_id).exists())

    def test_draft_bind_shortcut_keeps_same_contract_gate(self) -> None:
        self.configure()
        code, _, err = invoke(
            "issue", "draft", "--workspace", str(self.workspace), "--run-id", self.run_id,
            "--description", "wrong result", "--reproduction", "select 1",
            "--actual", "1", "--expected", "NULL", "--doris-version", "3.1", "--bind",
        )
        self.assertEqual(0, code, err)
        self.assertTrue((self.workspace / "runs" / self.run_id / "repair-cycle-input.json").is_file())

    def test_project_reconfiguration_does_not_retarget_bound_run(self) -> None:
        self.configure()
        self.draft(complete=True)
        self.assertEqual(0, invoke("issue", "bind", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id)[0])
        code, _, err = invoke("project", "configure", "--workspace", str(self.workspace),
                               "--repo", str(self.repo), "--base-ref", "HEAD")
        self.assertEqual(2, code)
        self.assertIn("already exists", err)
        self.assertEqual(0, invoke("project", "configure", "--workspace", str(self.workspace),
                                    "--repo", str(self.repo), "--base-ref", "HEAD~0", "--replace")[0])
        code, output, err = invoke("tasks", "resume", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id, "--json")
        self.assertEqual(0, code, err)
        self.assertEqual("HEAD", json.loads(output)["repository"]["base_ref"])

    def test_symlinked_input_root_and_invalid_run_selection_are_rejected(self) -> None:
        self.configure()
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.workspace / "inputs").symlink_to(outside, target_is_directory=True)
        code, _, err = invoke("issue", "draft", "--workspace", str(self.workspace),
                               "--run-id", self.run_id, "--description", "problem")
        self.assertEqual(2, code)
        self.assertIn("must not be symlinks", err)
        self.assertEqual([], list(outside.iterdir()))
        code, _, err = invoke("tasks", "resume", "--workspace", str(self.workspace), "--run-id", "../other")
        self.assertEqual(2, code)
        self.assertIn("RUN_ID", err)

    def test_post_executor_resume_is_read_only_and_checks_original_baseline(self) -> None:
        self.configure()
        base_sha = subprocess.check_output(["git", "-C", str(self.repo), "rev-parse", "HEAD"], text=True).strip()
        self.assertEqual(0, invoke("project", "configure", "--workspace", str(self.workspace),
                                    "--repo", str(self.repo), "--base-ref", base_sha, "--replace")[0])
        self.draft(complete=True)
        self.assertEqual(0, invoke("issue", "bind", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id)[0])
        execution = self.workspace / "runs" / self.run_id / "patch-execution" / "patch-execution-report.json"
        execution.parent.mkdir(parents=True)
        execution.write_text('{"status":"applied"}', encoding="utf-8")
        (self.repo / "source.cpp").write_text("int value = 2;\n", encoding="utf-8")
        code, output, err = invoke("tasks", "resume", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id, "--json")
        self.assertEqual(0, code, err)
        self.assertEqual("post_execution_read_only", json.loads(output)["binding_check"])
        self.assertEqual("patch_applied", json.loads(output)["authoritative_stage"])
        subprocess.run(["git", "-C", str(self.repo), "add", "source.cpp"], check=True)
        subprocess.run(["git", "-C", str(self.repo), "commit", "-qm", "applied"], check=True)
        code, _, err = invoke("tasks", "resume", "--workspace", str(self.workspace), "--run-id", self.run_id)
        self.assertEqual(2, code)
        self.assertIn("HEAD drifted", err)
        commit = self.workspace / "runs" / self.run_id / "commit-plan" / "commit-plan.json"
        commit.parent.mkdir(parents=True)
        commit.write_text('{"status":"committed"}', encoding="utf-8")
        code, output, err = invoke("tasks", "resume", "--workspace", str(self.workspace),
                                    "--run-id", self.run_id, "--json")
        self.assertEqual(0, code, err)
        self.assertEqual("commit_complete", json.loads(output)["authoritative_stage"])

    def test_control_plane_directory_cannot_be_used_as_runtime_workspace(self) -> None:
        root = cli.control_plane_root()
        code, _, err = invoke("project", "configure", "--workspace", str(root / ".intake-test"),
                               "--repo", str(self.repo), "--base-ref", "HEAD")
        self.assertEqual(2, code)
        self.assertIn("read-only control-plane root", err)
        self.assertFalse((root / ".intake-test").exists())

    def test_explicit_environment_values_remove_repeated_scope_flags(self) -> None:
        environment = {
            "CIRRODATA_WORKSPACE": str(self.workspace), "CIRRODATA_REPO": str(self.repo),
            "BASE_REF": "HEAD", "RUN_ID": self.run_id,
        }
        with patch.dict("os.environ", environment, clear=False):
            self.assertEqual(0, invoke("project", "configure")[0])
            code, _, err = invoke(
                "issue", "draft", "--description", "wrong result", "--reproduction", "select 1",
                "--actual", "1", "--expected", "NULL", "--doris-version", "3.1", "--bind",
            )
            self.assertEqual(0, code, err)
            code, output, err = invoke("tasks", "list", "--json")
            self.assertEqual(0, code, err)
            self.assertEqual(self.run_id, json.loads(output)[0]["run_id"])
            code, output, err = invoke("tasks", "resume", "--json")
            self.assertEqual(0, code, err)
            self.assertEqual("inputs_bound", json.loads(output)["authoritative_stage"])


if __name__ == "__main__":
    unittest.main()
