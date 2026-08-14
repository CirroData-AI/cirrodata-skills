import argparse
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cirrodata_skills import cli


class InstalledCliTest(unittest.TestCase):
    def test_control_plane_root_accepts_installed_share_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefix = Path(tmp)
            root = prefix / "share" / "cirrodata-skills"
            for marker in cli.ROOT_MARKERS:
                path = root / marker
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x", encoding="utf-8")
            with mock.patch.object(cli, "candidate_roots", return_value=[prefix, root]):
                self.assertEqual(root.resolve(), cli.control_plane_root())

    def test_make_command_uses_bundle_and_caller_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            root.mkdir()
            workspace = base / "workspace"
            args = argparse.Namespace(workspace=str(workspace), make_args=["help"])
            with mock.patch.object(cli, "control_plane_root", return_value=root):
                with mock.patch.object(cli, "run_command", return_value=0) as run_command:
                    self.assertEqual(0, cli.command_make(args))
            command = run_command.call_args.args[0]
            self.assertEqual(["make", "-C", str(root)], command[:3])
            self.assertIn(f"RUNS_ROOT={workspace.resolve() / 'runs'}", command)
            self.assertIn(f"INDEX_DIR={workspace.resolve() / 'repo-index'}", command)


if __name__ == "__main__":
    unittest.main()
