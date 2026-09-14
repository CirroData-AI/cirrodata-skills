import tempfile
import unittest
import zipfile
import json
from pathlib import Path

from scripts import build_release_manifest, validate_release_bundle


class ReleaseBundleTest(unittest.TestCase):
    def write_wheel(
        self,
        wheel: Path,
        *,
        forbidden_path: str | None = None,
        metadata_version: str = "1.2.3",
    ) -> None:
        prefix = "pkg.data/data/share/cirrodata-skills/"
        with zipfile.ZipFile(wheel, "w") as archive:
            for path in validate_release_bundle.required_bundle_paths("1.2.3"):
                content = "1.2.3\n" if path == "VERSION" else "x"
                archive.writestr(prefix + path, content)
            archive.writestr("cirrodata_skills/cli.py", "")
            archive.writestr("pkg.dist-info/entry_points.txt", "")
            archive.writestr(
                "pkg.dist-info/METADATA",
                f"Name: cirrodata-skills\nVersion: {metadata_version}\n",
            )
            if forbidden_path:
                archive.writestr(prefix + forbidden_path, "")

    def test_rejects_embedded_virtual_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            self.write_wheel(wheel, forbidden_path="scripts/.venv/lib/site-packages/yaml.py")
            errors, _ = validate_release_bundle.validate_wheel(wheel)
            self.assertTrue(any("forbidden paths" in error for error in errors))

    def test_rejects_evaluator_labels_in_control_plane_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            self.write_wheel(wheel, forbidden_path="evaluation/datasets/held-out/labels/case.yaml")
            errors, _ = validate_release_bundle.validate_wheel(wheel)
            self.assertTrue(any("forbidden paths" in error for error in errors))

    def test_accepts_minimal_complete_wheel_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            prefix = "pkg.data/data/share/cirrodata-skills/"
            self.write_wheel(wheel)
            errors, details = validate_release_bundle.validate_wheel(wheel)
            self.assertEqual([], errors)
            self.assertEqual(prefix, details["bundle_prefix"])
            self.assertEqual("1.2.3", details["product_version"])

    def test_derived_team_trial_report_is_not_required_in_source_wheel(self):
        required = validate_release_bundle.required_bundle_paths("1.2.3")
        self.assertNotIn(
            "release/evidence/1.2.3/team-trial-release-gate-report.json",
            required,
        )

    def test_manifest_binds_wheel_hash_size_name_and_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel = root / "test.whl"
            version_file = root / "VERSION"
            version_file.write_text("1.2.3\n", encoding="utf-8")
            self.write_wheel(wheel)
            manifest = build_release_manifest.build_manifest(wheel, version_file, root)
            manifest_path = root / "release-manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual([], validate_release_bundle.validate_manifest(manifest_path, wheel, "1.2.3"))
            manifest["artifacts"][0]["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            errors = validate_release_bundle.validate_manifest(manifest_path, wheel, "1.2.3")
            self.assertIn("release manifest artifact sha256 does not match wheel", errors)

    def test_rejects_wheel_and_bundled_version_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            self.write_wheel(wheel, metadata_version="1.2.4")
            errors, _ = validate_release_bundle.validate_wheel(wheel)
            self.assertTrue(any("does not match bundled VERSION" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
