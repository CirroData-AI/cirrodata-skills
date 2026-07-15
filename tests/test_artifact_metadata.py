from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import artifact_metadata


class ArtifactMetadataTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.run_dir = self.root / "run-001"
        self.run_dir.mkdir()
        self.manifest = self.run_dir / "run-manifest.json"
        self.manifest.write_text(json.dumps({
            "run_id": "run-001",
            "repo": {"state_sha256": "a" * 64},
        }), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_metadata_binds_to_manifest_and_hashes_parent(self) -> None:
        parent = self.run_dir / "parent.json"
        parent.write_text(json.dumps({"schema_version": "parent/v1"}), encoding="utf-8")
        output = self.run_dir / "child.json"

        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.manifest)}, clear=False):
            payload = artifact_metadata.attach_artifact_metadata(
                {"value": 1},
                schema_version="child/v1",
                artifact_type="child",
                producer_name="test",
                producer_version="1",
                output_path=output,
                parent_paths=[str(parent)],
            )

        self.assertEqual(payload["schema_version"], "child/v1")
        metadata = payload["artifact_metadata"]
        self.assertEqual(metadata["run_id"], "run-001")
        self.assertEqual(metadata["lineage_status"], "bound")
        self.assertEqual(metadata["repo_state_sha256"], "a" * 64)
        self.assertEqual(metadata["parent_artifacts"][0]["schema_version"], "parent/v1")
        self.assertEqual(len(metadata["parent_artifacts"][0]["sha256"]), 64)

    def test_conflicting_environment_run_id_is_rejected(self) -> None:
        with mock.patch.dict(os.environ, {"RUN_ID": "other", "RUN_MANIFEST": str(self.manifest)}, clear=False):
            with self.assertRaises(artifact_metadata.ArtifactMetadataError):
                artifact_metadata.build_artifact_metadata(
                    artifact_type="child",
                    producer_name="test",
                    producer_version="1",
                    output_path=self.run_dir / "child.json",
                )

    def test_unscoped_legacy_artifact_is_explicit(self) -> None:
        with mock.patch.dict(os.environ, {"RUN_ID": "", "RUN_MANIFEST": ""}, clear=False):
            metadata = artifact_metadata.build_artifact_metadata(
                artifact_type="legacy",
                producer_name="test",
                producer_version="1",
                output_path=self.root / "elsewhere" / "legacy.json",
            )

        self.assertEqual(metadata["run_id"], "legacy-unscoped")
        self.assertEqual(metadata["lineage_status"], "unbound")

    def test_lineage_validation_detects_parent_tampering(self) -> None:
        parent = self.run_dir / "parent.json"
        parent.write_text('{"value": 1}', encoding="utf-8")
        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.manifest)}, clear=False):
            metadata = artifact_metadata.build_artifact_metadata(
                artifact_type="child",
                producer_name="test",
                producer_version="1",
                output_path=self.run_dir / "child.json",
                parent_paths=[str(parent)],
            )

        parent.write_text('{"value": 2}', encoding="utf-8")

        errors = artifact_metadata.validate_artifact_lineage(metadata)
        self.assertTrue(any("sha256 mismatch" in error for error in errors), errors)

    def test_yaml_parent_run_id_is_recorded(self) -> None:
        import yaml

        parent = self.run_dir / "evidence.yaml"
        parent.write_text(yaml.safe_dump({
            "schema_version": "cirrodata.evidence/v1",
            "artifact_metadata": {"run_id": "run-001"},
        }), encoding="utf-8")

        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.manifest)}, clear=False):
            metadata = artifact_metadata.build_artifact_metadata(
                artifact_type="child",
                producer_name="test",
                producer_version="1",
                output_path=self.run_dir / "child.json",
                parent_paths=[str(parent)],
            )

        self.assertEqual(metadata["parent_artifacts"][0]["run_id"], "run-001")

    def test_parent_created_by_later_stage_does_not_rewrite_recorded_absence(self) -> None:
        future_parent = self.run_dir / "future.json"
        with mock.patch.dict(os.environ, {"RUN_ID": "run-001", "RUN_MANIFEST": str(self.manifest)}, clear=False):
            metadata = artifact_metadata.build_artifact_metadata(
                artifact_type="child",
                producer_name="test",
                producer_version="1",
                output_path=self.run_dir / "child.json",
                parent_paths=[str(future_parent)],
            )

        future_parent.write_text('{"created": true}', encoding="utf-8")

        self.assertEqual(artifact_metadata.validate_artifact_lineage(metadata), [])


if __name__ == "__main__":
    unittest.main()
