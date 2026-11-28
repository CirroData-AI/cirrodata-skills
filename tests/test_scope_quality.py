import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from cirrodata_skills.release_investigation_quality import validate_quality
from cirrodata_skills.scope_quality import check_launch
from evaluation.investigation_arms import BoundReader


class ScopeReleaseQualityTest(unittest.TestCase):
    def test_missing_current_evidence_blocks_normal_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            version = root / "VERSION"
            plan = root / "team-trial-plan.json"
            plan.write_text(json.dumps({"product_version": "0.19.0", "scope_quality_policy": "0.19.0-reviewed-scope/v1"}))
            version.write_text("0.19.0\n")
            result = validate_quality(root, plan)
            self.assertEqual("blocked", result["status"])
            self.assertEqual("0.19.0-reviewed-scope/v1", result["profile"])
            self.assertIn("scope_quality", result["errors"][0])
            version.write_text("0.19.1\n")
            plan.write_text(json.dumps({"product_version": "0.19.1",
                                        "fragment_quality_policy": "0.19.1-fragment-replay/v1"}))
            result = validate_quality(root, plan)
            self.assertEqual("blocked", result["status"])
            self.assertEqual("0.19.1-fragment-replay/v1", result["profile"])
            self.assertIn("fragment_quality proof", result["errors"][0])
            version.write_text("0.19.2\n")
            old = validate_quality(root, plan)
            self.assertEqual("blocked", old["status"])
            self.assertIn("frozen fragment quality policy", old["errors"][0])
            plan.write_text(json.dumps({"product_version": "0.19.2", "fragment_quality_policy": "0.19.2-agent-handoff/v1"}))
            self.assertIn("hash-bound fragment_quality", validate_quality(root, plan)["errors"][0])
            version.write_text("0.19.3\n")
            self.assertEqual({"status": "blocked", "errors": ["no release quality policy for 0.19.3"]},
                             validate_quality(root, plan))

    def test_binding_accepts_identical_deterministic_stdout_rejects_relabel(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            def store(name, data):
                (root / name).write_bytes(data)
                return {"path": name, "sha256": hashlib.sha256(data).hexdigest()}

            contract = "a" * 64
            report = {"run_id": "fixture", "input_sha256": contract}
            stdout = store("stdout.json", json.dumps(report).encode())
            stderr = store("stderr.log", b"")
            commit, wheel = "1" * 40, "2" * 64
            record = {
                "run_id": "fixture",
                "exit": 0,
                "candidate_commit": commit,
                "wheel_sha256": wheel,
                "contract_sha256": contract,
                "stdout_sha256": stdout["sha256"],
                "stderr_sha256": stderr["sha256"],
                "started": "2026-01-02T00:00:00+00:00",
                "finished": "2026-01-02T00:00:01+00:00",
                "argv": [
                    "python",
                    "-I",
                    "-m",
                    "cirrodata_skills.cli",
                    "replay",
                    "investigate-v2",
                    "--workspace",
                    "/fixture",
                    "--run-id",
                    "fixture",
                    "--index-dir",
                    "/index",
                ],
            }
            ref = store("launch.json", json.dumps(record).encode())
            check_launch(BoundReader(root), ref, commit, wheel, report, contract)
            for field, wrong in [
                ("candidate_commit", "9" * 40),
                ("wheel_sha256", "9" * 64),
                ("exit", 1),
                ("run_id", "another"),
                ("contract_sha256", "9" * 64),
                ("argv", []),
            ]:
                ref = store(
                    "launch.json", json.dumps({**record, field: wrong}).encode()
                )
                with self.subTest(field=field), self.assertRaises(ValueError):
                    check_launch(
                        BoundReader(root), ref, commit, wheel, report, contract
                    )
