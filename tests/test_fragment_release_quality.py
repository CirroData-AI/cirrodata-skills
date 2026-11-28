"""Focused release-policy and archived-evidence negative controls for 0.19.1."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluation import fragment_release_quality as quality


class FragmentReleaseQualityTest(unittest.TestCase):
    def test_handoff_candidate_rejects_prior_wheel_and_approvals(self):
        from scripts.release_readiness import approval_matches_patch

        old = {"candidate_binding_sha256": "prior-commit", "trial_sha256": "prior-trial",
               "release_artifact_set_sha256": "prior-artifacts"}
        for role in ("release_owner", "pilot_operator"):
            self.assertFalse(approval_matches_patch({**old, "role": role, "status": "approved"},
                                                    "current-commit", "current-trial", "current-artifacts"))
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "VERSION").write_text("0.19.2")
            manifest = root / "manifest"
            quality.write(manifest, {"source_commit": "abc", "source_dirty": False})
            with patch.object(quality, "candidate_binding", return_value={"candidate_commit": "abc"}), \
                    patch.object(quality, "validate_manifest", return_value=[]), \
                    patch.object(quality, "validate_wheel", return_value=([], {"product_version": "0.19.1"})):
                with self.assertRaisesRegex(ValueError, "exact clean 0.19.2 candidate"):
                    quality.candidate(root, {"manifest": manifest, "wheel": root / "wheel"}, {}, [])

    def test_locked_policy_matches_git_and_covers_the_fixed_matrix(self):
        root = Path(__file__).resolve().parents[1]
        # Use only the raw policy here so the CI suite can run during development.
        self.assertEqual(quality.digest((root / quality.LOCK).read_bytes()), quality.LOCK_SHA)
        cases = quality.load(root / quality.LOCK)["cases"]
        self.assertEqual({k for k, v in cases.items() if v["kind"] == "fragments"},
                         {"68716", "token-tail-back", "token-tail-forward", "helper-dispatch"})
        nine = [v for v in cases.values() if v["kind"] == "nine"]
        self.assertEqual((len(nine), sum(v["complete_hit"] for v in nine),
                          sum(v["unrelated"] for v in nine), sum(v["files"] for v in nine)),
                         (9, 8, 33, 84))

    def test_tampered_policy_and_old_plan_cannot_select_evidence(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / quality.LOCK).parent.mkdir()
            (root / quality.LOCK).write_text("{}")
            with self.assertRaisesRegex(ValueError, "case and budget policy differs"):
                quality.locked_cases(root)
            (root / "VERSION").write_text("0.19.1")
            plan = root / "plan.yaml"
            quality.write(plan, {"product_version": "0.19.1", "fragment_quality_policy": "0.19.0-reviewed-scope/v1"})
            self.assertIn("frozen fragment quality policy", quality.verify(root, plan, {})["errors"][0])
            row = {"product_version": "0.19.1", "fragment_quality_policy": quality.PROFILE,
                   "fragment_quality": {"path": "proof.json", "sha256": "0" * 64}}
            quality.write(plan, row)
            (root / "proof.json").write_text("{}")
            self.assertIn("proof hash differs", quality.verify(root, plan, {})["errors"][0])
            row["fragment_quality"]["sha256"] = quality.sha256(root / "proof.json")
            quality.write(plan, row)
            quality.write(root / "proof.json", {"profile": "old", "policy_sha256": quality.LOCK_SHA})
            row["fragment_quality"]["sha256"] = quality.sha256(root / "proof.json")
            quality.write(plan, row)
            self.assertIn("different policy", quality.verify(root, plan, {})["errors"][0])

    def test_ci_job_from_other_attempt_is_ineligible(self):
        sha = "f" * 40
        run = {"repository": {"full_name": "CirroData-AI/cirrodata-skills"}, "path": ".github/workflows/ci.yml",
               "head_sha": sha, "id": 123, "run_attempt": 2, "status": "completed", "conclusion": "success"}
        names = ["test (" + version + ")" for version in ("3.10", "3.11", "3.12", "3.13", "3.14")]
        jobs = {"total_count": 6, "jobs": [
            dict(name=name, id=i, run_id=123, run_attempt=2, head_sha=sha, status="completed", conclusion="success")
            for i, name in enumerate([*names, "release-package"])]}
        quality.ci_run(run, jobs, sha)
        for field, value in (("run_attempt", 1), ("head_sha", "a" * 40), ("run_id", 321)):
            mixed = copy.deepcopy(jobs)
            mixed["jobs"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "same candidate run and attempt"):
                quality.ci_run(run, mixed, sha)

    def test_archived_command_and_stdout_are_hash_bound(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            case = root / "case"
            case.mkdir()
            output = case / "investigation-status.json"
            stderr = case / "investigation-status.stderr"
            command = case / "investigation-status-command.json"
            quality.write(output, {"read_only": True})
            stderr.touch()
            quality.write(command, {"argv": ["mock"], "exit": 0})
            labels = {"stdout_sha256": quality.sha256(output), "stderr_sha256": quality.sha256(stderr),
                      "command_sha256": quality.sha256(command)}
            saved = {"investigation-status": labels}
            archived = quality.Calls("case", {}, root, refs=saved)
            self.assertTrue(archived("investigation-status", [])["read_only"])
            quality.write(output, {"read_only": False})
            with self.assertRaisesRegex(ValueError, "stream digest mismatch"):
                archived("investigation-status", [])
            quality.write(command, {"argv": ["mock"], "exit": 1})
            with self.assertRaisesRegex(ValueError, "did not succeed"):
                archived("investigation-status", [])
