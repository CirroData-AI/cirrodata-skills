from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.replay_localization_cohort import control_plane_state


class ReplayLocalizationCohortTest(unittest.TestCase):
    def git(self, root: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)

    def test_control_plane_state_distinguishes_clean_and_dirty_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.git(root, "init")
            self.git(root, "config", "user.name", "Test User")
            self.git(root, "config", "user.email", "test@example.com")
            tracked = root / "tracked.txt"
            tracked.write_text("clean\n", encoding="utf-8")
            self.git(root, "add", "tracked.txt")
            self.git(root, "commit", "-m", "initial")

            clean = control_plane_state(root)
            self.assertTrue(clean["worktree_clean"])
            self.assertEqual([], clean["status"])

            tracked.write_text("dirty\n", encoding="utf-8")
            (root / "untracked.txt").write_text("new\n", encoding="utf-8")
            dirty = control_plane_state(root)
            self.assertFalse(dirty["worktree_clean"])
            self.assertNotEqual(clean["state_sha256"], dirty["state_sha256"])
            self.assertIn("untracked.txt", dirty["untracked_files"])


if __name__ == "__main__":
    unittest.main()
