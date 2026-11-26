import copy
import json
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills.issue_intake import DRAFT_SCHEMA, render_issue
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from cirrodata_skills.scope_quality import frozen_input_matches
from evaluation.scope_resume_smoke import exercise


class CaseScopeResumeTest(unittest.TestCase):
    def test_native_failed_planner_to_reviewed_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            result = exercise(Path(__file__).resolve().parents[1], Path(directory))
            self.assertTrue(result["passed"])

    def test_four_parity_tags_need_distinct_inputs_and_actual_column_setups(self):
        from cirrodata_skills.scope_parity import check_pair, check_setup, zero_control
        from cirrodata_skills.qualification import QualificationError

        p = {
            "table": "tiny_probe",
            "column": "v",
            "operand": "CAST('5e-324' AS DOUBLE)",
            "expression": "CAST({operand} AS BOOLEAN)",
            "suite": "test.groovy",
            "literal_tag": "tiny_lit",
            "column_tag": "tiny_col",
            "faulty_rows": [["false"]],
        }
        p["setup_sql"] = "INSERT INTO tiny_probe (v) VALUES (" + p["operand"] + ")"
        c = {
            "table": "zero_probe",
            "operand": "CAST('0' AS DOUBLE)",
            "literal_tag": "zero_lit",
            "column_tag": "zero_col",
            "setup_sql": "INSERT INTO zero_probe (v) VALUES (CAST('0' AS DOUBLE))",
        }
        self.assertFalse(zero_control(p))
        p["control"] = c
        self.assertTrue(zero_control(p))
        self.assertFalse(
            zero_control({**p, "control": {**c, "operand": "CAST('1' AS DOUBLE)"}})
        )
        calls = []
        lines = []
        for case, want in ((p, "true"), ({**p, **c}, "false")):
            lines.append('sql "' + case["setup_sql"] + '"')
            for tag, sql in (
                (
                    case["literal_tag"],
                    "SELECT CAST(" + case["operand"] + " AS BOOLEAN)",
                ),
                (case["column_tag"], "SELECT CAST(v AS BOOLEAN) FROM " + case["table"]),
            ):
                calls.append({"tag": tag, "sql": sql, "expected_rows": [[want]]})
                lines.append("qt_" + tag + ' "' + sql + '"')
        tests = [{"path": "test.groovy", "planned_assertions": calls}]
        self.assertEqual(
            [["false"]], check_pair({**p, **c}, tests, require_contrast=False)
        )
        check_setup("\n".join(lines), p)
        with self.assertRaises(QualificationError):
            check_setup("\n".join(lines[:3] + lines[4:]), p)
        calls.pop()
        with self.assertRaises(QualificationError):
            check_pair({**p, **c}, tests, require_contrast=False)

    def test_public_issue_view_requires_exact_original(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            folder = workspace / "inputs" / "run"
            folder.mkdir(parents=True)
            raw = folder / "attachment-01-42.yaml"
            source = {
                "issue_ref": "apache/doris#42",
                "description": "A decimal value differs.",
                "reproduction": {"sql": "SELECT 1\n", "actual": "2", "expected": "1"},
            }
            raw.write_text(json.dumps(source))
            digest = sha256_file(raw)
            attachment = {
                "name": raw.name,
                "size": raw.stat().st_size,
                "sha256": digest,
            }
            draft = {
                "schema_version": DRAFT_SCHEMA,
                "issue_ref": source["issue_ref"],
                "run_id": "run",
                "fields": {
                    "description": source["description"],
                    "version": "a" * 40,
                    "actual": "2",
                    "expected": "1",
                    "reproduction": "SELECT 1",
                },
                "attachments": [attachment],
                "problem_type": "wrong_result",
                "validation_purpose": "historical_replay",
                "evidence_kinds": ["baseline_commit"],
                "created_at": "2026-11-26T00:00:00Z",
                "updated_at": "2026-11-26T00:00:00Z",
                "revision_count": 0,
            }
            rendered = folder / "issue.md"

            def write(value):
                (folder / "issue-draft.json").write_text(json.dumps(value))
                rendered.write_text(render_issue(value))
                return {
                    "query": source["description"],
                    "input_root": str(folder),
                    "run_id": "run",
                    "repository": {"base_sha": "a" * 40},
                    "evidence": [
                        {"path": str(path), "sha256": sha256_file(path)}
                        for path in (rendered, raw)
                    ],
                }

            contract = write(draft)
            self.assertTrue(frozen_input_matches(workspace, contract, digest))
            self.assertFalse(frozen_input_matches(workspace, contract, "0" * 64))
            contract["evidence"].append(contract["evidence"][-1])
            self.assertFalse(frozen_input_matches(workspace, contract, digest))
            changed = copy.deepcopy(draft)
            changed["fields"]["description"] += " Added answer."
            self.assertFalse(frozen_input_matches(workspace, write(changed), digest))
