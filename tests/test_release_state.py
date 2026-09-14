from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import validate_release_state


class ReleaseStateTest(unittest.TestCase):
    def root(self, directory: str) -> Path:
        root = Path(directory)
        (root / "scripts").mkdir()
        (root / "docs").mkdir()
        (root / "VERSION").write_text("0.8.0\n", encoding="utf-8")
        (root / "README.md").write_text("当前稳定版本为 **0.8.0**。\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("VERSION (currently `0.8.0`)\n", encoding="utf-8")
        (root / "docs/acceptance.md").write_text("状态：`released`\n`v0.8.0@abc`\n", encoding="utf-8")
        return root

    @mock.patch("scripts.validate_release_state.validate_script_versions", return_value=[])
    @mock.patch("scripts.validate_release_state.git")
    def test_tagged_release_is_consistent(self, git: mock.Mock, _versions: mock.Mock) -> None:
        git.side_effect = [(0, "abc"), (0, "")]
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual([], validate_release_state.validate(self.root(tmp), require_tag=True))

    @mock.patch("scripts.validate_release_state.validate_script_versions", return_value=[])
    @mock.patch("scripts.validate_release_state.git", return_value=(1, ""))
    def test_untagged_state_is_allowed_unless_tag_required(self, _git: mock.Mock, _versions: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self.root(tmp)
            self.assertEqual([], validate_release_state.validate(root))
            self.assertEqual(["release tag is missing: v0.8.0"], validate_release_state.validate(root, require_tag=True))

    @mock.patch("scripts.validate_release_state.validate_script_versions", return_value=[])
    @mock.patch("scripts.validate_release_state.git")
    def test_rejects_document_and_tag_commit_drift(self, git: mock.Mock, _versions: mock.Mock) -> None:
        git.side_effect = [(0, "abc"), (1, "")]
        with tempfile.TemporaryDirectory() as tmp:
            root = self.root(tmp)
            (root / "README.md").write_text("当前稳定版本为 **0.7.0**。\n", encoding="utf-8")
            errors = validate_release_state.validate(root, require_tag=True)
        self.assertIn("release tag v0.8.0 is not an ancestor of current HEAD", errors)
        self.assertIn("README current stable version does not match VERSION", errors)


if __name__ == "__main__":
    unittest.main()
