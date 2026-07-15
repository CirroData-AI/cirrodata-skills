from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import collect_regression_evidence


class RegressionEvidenceContractTest(unittest.TestCase):
    def test_no_candidate_dry_run_preserves_existing_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            context = root / "context-pack.json"
            context.write_text(json.dumps({"selected_tests": {}}), encoding="utf-8")
            evidence = root / "evidence.yaml"
            original = "evidence:\n  reproduction:\n    status: imported_from_issue\n"
            evidence.write_text(original, encoding="utf-8")
            output_dir = root / "reports"

            status = collect_regression_evidence.main([
                "--repo-dir", str(root),
                "--context-pack", str(context),
                "--output-dir", str(output_dir),
                "--output-evidence", str(evidence),
                "--dry-run",
                "--allow-no-candidates",
            ])

            report = json.loads((output_dir / "regression-batch-execution-report.json").read_text(encoding="utf-8"))
            evidence_after = evidence.read_text(encoding="utf-8")

        self.assertEqual(status, 0)
        self.assertEqual(evidence_after, original)
        self.assertEqual(report["schema_version"], "cirrodata.regression-evidence-report/v1")
        self.assertEqual(report["artifact_metadata"]["artifact_type"], "regression_evidence_report")


if __name__ == "__main__":
    unittest.main()
