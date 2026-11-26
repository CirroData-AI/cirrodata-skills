from pathlib import Path
import difflib
import json
import tempfile
import unittest

from cirrodata_skills import scope_proposal as scope
from cirrodata_skills.localization_review import (
    narrow_manifest,
    validate_consumed_review,
)
from cirrodata_skills.qualification import QualificationError
from tests import test_localization_review as historical


def native_metadata(run, repo, original):
    import os
    from unittest.mock import patch
    from scripts.artifact_metadata import build_artifact_metadata
    from scripts.run_manifest import collect_repo_state

    state = collect_repo_state(str(repo), "HEAD")
    (run / "run-manifest.json").write_text(
        json.dumps({"run_id": run.name, "repo": state})
    )
    with patch.dict(os.environ, {"RUN_ID": run.name, "RUN_MANIFEST": str(run / "run-manifest.json")}):
        original["artifact_metadata"] = build_artifact_metadata(
            artifact_type="patch_edit_manifest",
            producer_name="apply_patch_plan.py",
            producer_version="fixture",
            output_path=run / "patch-apply/patch-edit-manifest.json",
            parent_paths=original["inputs"].values(),
        )


class NewScopeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (
            self.workspace,
            self.repo,
            self.run,
            self.report,
            self.selection,
            self.original,
        ) = historical.LocalizationReviewTest().fixture(tmp.name, sql=True)
        self.manifest = self.run / "patch-apply/patch-edit-manifest.json"
        self.original.update(
            schema_version="cirrodata.patch-edit-manifest/v2",
            blocked_reasons=[],
            forbidden_files=[],
            path_selection_policy={"max_allowed_files": 4, "max_allowed_test_files": 4},
        )
        self.original.update(
            patch_permission={"status": "patch_allowed"},
            evidence_state={"status": "reproduced"},
        )
        (self.run / "patch-plan.json").write_text(
            json.dumps({"patch_permission": self.original["patch_permission"]})
        )
        (self.run / "evidence.json").write_text(
            json.dumps({"reproduction": self.original["evidence_state"]})
        )
        native_metadata(self.run, self.repo, self.original)
        self.manifest.write_text(json.dumps(self.original))
        self.choice = json.loads(self.selection.read_text())
        self.choice.update(
            proposer="A",
            counterevidence="An independent alternative would disagree on positive input as well.",
        )
        self.choice["source_reviews"][0]["path"] = "be/src/review.cpp"
        t = self.choice["test_reviews"][0]
        t.pop("golden_tag")
        t.update(
            coverage_decision="authoring_required",
            planned_assertions=[
                {
                    "tag": "boundary",
                    "sql": "select decimal_shift(2)",
                    "expected_rows": [["2"]],
                }
            ],
        )
        self.common = (historical.ROOT, self.workspace, "test-run")

    def prepare(self):
        self.selection.write_text(json.dumps(self.choice))
        return scope.prepare(*self.common, self.report, self.selection)["token"]

    def test_proposal_review_and_consumer(self):
        token = self.prepare()
        self.assertEqual(json.loads(self.manifest.read_text()), self.original)
        self.assertEqual(scope.verify(*self.common, token)["allowed_files"], [])
        for candidate, reviewer in [(token, "a"), ("0" * 64, "B")]:
            with self.assertRaises(QualificationError):
                scope.approve(*self.common, candidate, reviewer)
        path = scope.approve(*self.common, token, "B")
        without_metadata = {
            k: v for k, v in self.original.items() if k != "artifact_metadata"
        }
        result = narrow_manifest(
            historical.ROOT,
            dict(without_metadata, schema_version="1.1"),
            path,
            self.repo,
        )
        result.update(
            schema_version=self.original["schema_version"],
            artifact_metadata=self.original["artifact_metadata"].copy(),
        )
        from scripts.artifact_metadata import parent_artifacts

        result["artifact_metadata"]["parent_artifacts"] = parent_artifacts(
            [*self.original["inputs"].values(), str(path)]
        )
        self.assertEqual(["be/src/review.cpp"], result["allowed_files"])
        self.assertEqual(
            "boundary", validate_consumed_review(historical.ROOT, result)[0]["tag"]
        )
        for key in (
            "required_tests",
            "allowed_files",
            "reviewed_assertions",
            "scope_proposal_token",
        ):
            with self.subTest(key=key), self.assertRaises(QualificationError):
                validate_consumed_review(historical.ROOT, {**result, key: []})
        (self.run / "context.json").write_text('{"changed":true}')
        with self.assertRaises(QualificationError):
            scope.verify(*self.common, token)

    def test_before_prepare_drift_and_missing_original_record(self):
        spec = self.run / "spec.json"
        saved = spec.read_bytes()
        spec.write_bytes(saved + b" ")
        with self.assertRaisesRegex(QualificationError, "changed"):
            self.prepare()
        spec.write_bytes(saved)
        self.original["artifact_metadata"]["parent_artifacts"].pop()
        self.manifest.write_text(json.dumps(self.original))
        with self.assertRaisesRegex(QualificationError, "incomplete"):
            self.prepare()

    def test_read_only_intake_before_planner(self):
        self.manifest.unlink()
        self.selection.write_text(json.dumps(self.choice))
        status = scope.intake(*self.common, self.report)
        self.assertEqual([], status["allowed_files"])
        pending = scope.intake(*self.common, self.report, self.selection)
        self.assertFalse(pending["execution_authorized"])
        self.assertTrue(Path(pending["receipt"]).exists())
        self.assertFalse(self.manifest.exists())
        with self.assertRaises((QualificationError, OSError)):
            scope.approve(*self.common, pending["token"], "another reviewer")

    def test_literal_path_comparison_consumed_by_native_assertion_checker(self):
        from cirrodata_skills.reviewed_assertions import check_reviewed_assertions

        tags = []
        for kind in ("float", "double"):
            for mode in ("plain", "scan", "indexed"):
                tags.append(
                    {
                        "tag": kind + "_" + mode,
                        "sql": "SELECT k FROM "
                        + mode
                        + "_"
                        + kind
                        + " WHERE v = 0 ORDER BY k",
                        "expected_rows": [["0"], ["1"]],
                    }
                )
        self.choice["test_reviews"][0]["planned_assertions"] = tags
        token = self.prepare()
        path = scope.approve(*self.common, token, "B")
        manifest = narrow_manifest(historical.ROOT, self.original, path, self.repo)
        from scripts.artifact_metadata import parent_artifacts

        manifest["artifact_metadata"] = {
            **manifest["artifact_metadata"],
            "parent_artifacts": parent_artifacts(
                [*self.original["inputs"].values(), str(path)]
            ),
        }
        test = self.choice["test_reviews"][0]["path"]
        golden = manifest["reviewed_assertions"][0]["path"]
        calls = "".join(f'qt_{item["tag"]} "{item["sql"]}"\n' for item in tags)
        outputs = "".join(f"-- !{item['tag']} --\n0\n1\n\n" for item in tags)
        for change in ("correct", "missing_negative_zero", "dynamic_query"):
            patch = ""
            for name, addition in [(test, calls), (golden, outputs)]:
                old = (self.repo / name).read_text()
                if change == "missing_negative_zero" and name == golden:
                    addition = addition.replace("0\n1\n", "1\n", 1)
                if change == "dynamic_query" and name == test:
                    addition = addition.replace(
                        "plain_float WHERE", "${table} WHERE", 1
                    )
                patch += f"diff --git a/{name} b/{name}\n" + "".join(
                    difflib.unified_diff(
                        old.splitlines(True),
                        (old + addition).splitlines(True),
                        fromfile="a/" + name,
                        tofile="b/" + name,
                    )
                )
            file = self.run / "literal.patch"
            file.write_text(patch)
            with self.subTest(change=change):
                if change == "correct":
                    result = check_reviewed_assertions(
                        historical.ROOT, manifest, file, self.repo
                    )
                    self.assertEqual("passed", result["status"])
                    self.assertFalse(result["runtime_verified"])
                else:
                    with self.assertRaises(QualificationError):
                        check_reviewed_assertions(
                            historical.ROOT, manifest, file, self.repo
                        )

    def test_blocked_scope_and_missing_assertion(self):
        for update in [
            {
                "mode": "investigation_only",
                "blocked_reasons": ["localization_ambiguous"],
            },
            {"forbidden_files": ["be/src"]},
            {"required_tests": ["missing-test"]},
            {
                "path_selection_policy": {
                    "max_allowed_files": 0,
                    "max_allowed_test_files": 4,
                }
            },
        ]:
            with self.subTest(update=update), self.assertRaises(QualificationError):
                self.manifest.write_text(json.dumps({**self.original, **update}))
                self.prepare()
        self.manifest.write_text(json.dumps(self.original))
        self.choice["test_reviews"][0]["planned_assertions"][0]["tag"] = "value"
        with self.assertRaises(QualificationError):
            self.prepare()
        self.assertFalse((self.run / "scope-review/approved.json").exists())
