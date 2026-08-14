import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import validate_release_bundle


class ReleaseBundleTest(unittest.TestCase):
    def test_rejects_embedded_virtual_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            prefix = "pkg.data/data/share/cirrodata-skills/"
            with zipfile.ZipFile(wheel, "w") as archive:
                for path in validate_release_bundle.REQUIRED_BUNDLE_PATHS:
                    archive.writestr(prefix + path, "x")
                archive.writestr("cirrodata_skills/cli.py", "")
                archive.writestr("pkg.dist-info/entry_points.txt", "")
                archive.writestr(prefix + "scripts/.venv/lib/site-packages/yaml.py", "")
            errors, _ = validate_release_bundle.validate_wheel(wheel)
            self.assertTrue(any("forbidden paths" in error for error in errors))

    def test_accepts_minimal_complete_wheel_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "test.whl"
            prefix = "pkg.data/data/share/cirrodata-skills/"
            with zipfile.ZipFile(wheel, "w") as archive:
                for path in validate_release_bundle.REQUIRED_BUNDLE_PATHS:
                    archive.writestr(prefix + path, "x")
                archive.writestr("cirrodata_skills/cli.py", "")
                archive.writestr("pkg.dist-info/entry_points.txt", "")
            errors, details = validate_release_bundle.validate_wheel(wheel)
            self.assertEqual([], errors)
            self.assertEqual(prefix, details["bundle_prefix"])


if __name__ == "__main__":
    unittest.main()
