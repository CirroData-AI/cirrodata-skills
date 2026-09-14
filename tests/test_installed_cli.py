import argparse
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import cirrodata_skills
from cirrodata_skills import cli
from scripts import smoke_installed_release


class InstalledCliTest(unittest.TestCase):
    def test_bootstrap_check_rejects_schema_failure_before_binding_check(self):
        args = argparse.Namespace(workspace="/tmp/workspace", run_id="run-123", repo="/tmp/repo", base_ref="HEAD")
        with mock.patch.object(cli, "control_plane_root", return_value=Path("/bundle")), \
                mock.patch.object(cli, "run_command", return_value=1):
            with self.assertRaisesRegex(cli.CliError, "failed schema validation"):
                cli.command_bootstrap_check(args)

    def test_source_checkout_version_comes_from_version_file(self):
        expected = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(expected, cirrodata_skills.__version__)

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

    def test_control_plane_root_finds_pip_user_data_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            user_base = Path(tmp) / ".local"
            package_cli = user_base / "lib/python3.12/site-packages/cirrodata_skills/cli.py"
            package_cli.parent.mkdir(parents=True)
            root = user_base / "share/cirrodata-skills"
            for marker in cli.ROOT_MARKERS:
                path = root / marker
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x", encoding="utf-8")

            with mock.patch.object(cli, "__file__", str(package_cli)), \
                    mock.patch.object(cli.site, "getuserbase", return_value=str(user_base)), \
                    mock.patch.object(cli.sys, "prefix", "/usr"), \
                    mock.patch.object(cli.sys, "base_prefix", "/usr"), \
                    mock.patch.dict(cli.os.environ, {}, clear=True):
                self.assertEqual(root.resolve(), cli.control_plane_root())

    def test_smoke_resolves_bare_python_command_from_path(self):
        with mock.patch.object(smoke_installed_release.shutil, "which", return_value="/usr/bin/python3"):
            self.assertEqual(
                "/usr/bin/python3",
                smoke_installed_release.resolve_python("python3", Path("/workspace")),
            )

    def test_smoke_resolves_relative_python_path_from_caller_directory(self):
        self.assertEqual(
            "/workspace/.venv/bin/python",
            smoke_installed_release.resolve_python(".venv/bin/python", Path("/workspace")),
        )

    def test_smoke_rejects_missing_bare_python_command(self):
        with mock.patch.object(smoke_installed_release.shutil, "which", return_value=None):
            with self.assertRaises(SystemExit):
                smoke_installed_release.resolve_python("missing-python", Path("/workspace"))

    def test_release_smoke_preserves_valid_java_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            java_home = Path(tmp) / "jdk17"
            (java_home / "bin").mkdir(parents=True)
            (java_home / "bin/java").write_text("", encoding="utf-8")
            env = smoke_installed_release.release_smoke_environment({"JAVA_HOME": str(java_home)})
            self.assertEqual(str(java_home), env["JAVA_HOME"])

    def test_release_smoke_detects_jdk17_without_mutating_input(self):
        base = {"PATH": "/usr/bin"}
        completed = mock.Mock(returncode=0, stdout="/opt/jdk17\n")
        with mock.patch.object(smoke_installed_release.Path, "is_file", return_value=True), \
                mock.patch.object(smoke_installed_release.subprocess, "run", return_value=completed):
            env = smoke_installed_release.release_smoke_environment(base)
        self.assertNotIn("JAVA_HOME", base)
        self.assertEqual("/opt/jdk17", env["JAVA_HOME"])
        self.assertTrue(env["PATH"].startswith("/opt/jdk17/bin"))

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

    def test_make_command_activates_bootstrap_gate_for_bound_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            root.mkdir()
            workspace = base / "workspace"
            run_id = "issue-1-hermes-v1"
            contract = workspace / "runs" / run_id / "repair-cycle-input.json"
            contract.parent.mkdir(parents=True)
            contract.write_text("{}\n", encoding="utf-8")
            args = argparse.Namespace(
                workspace=str(workspace),
                make_args=["candidate-cycle", f"RUN_ID={run_id}"],
            )
            with mock.patch.object(cli, "control_plane_root", return_value=root):
                with mock.patch.object(cli, "run_command", return_value=0) as run_command:
                    self.assertEqual(0, cli.command_make(args))
            command = run_command.call_args.args[0]
            self.assertIn("REQUIRE_REPAIR_BOOTSTRAP=1", command)
            self.assertIn(f"CIRRODATA_WORKSPACE={workspace.resolve()}", command)

    def test_hermes_profile_copies_detached_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            skill = root / "skills" / "test-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: test-skill\ndescription: test\n---\n", encoding="utf-8")
            target = base / "hermes-skills"
            args = argparse.Namespace(
                runtime="hermes",
                target=str(target),
                mode="auto",
                force=False,
            )
            with mock.patch.object(cli, "control_plane_root", return_value=root):
                with mock.patch.object(cli, "published_skill_names", return_value=["test-skill"]):
                    with redirect_stdout(io.StringIO()):
                        self.assertEqual(0, cli.command_install_skills(args))
            installed = target / "test-skill"
            self.assertTrue((installed / "SKILL.md").is_file())
            marker = json.loads((installed / ".cirrodata-install.json").read_text(encoding="utf-8"))
            self.assertEqual(cirrodata_skills.__version__, marker["product_version"])
            self.assertEqual("hermes", marker["runtime"])
            self.assertFalse(installed.is_symlink())
            import yaml
            text = (installed / "SKILL.md").read_text(encoding="utf-8")
            metadata = yaml.safe_load(text.split("---", 2)[1])
            self.assertEqual(
                ["terminal", "file", "skills"],
                metadata["metadata"]["hermes"]["requires_toolsets"],
            )

    def test_codex_profile_keeps_symlink_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            skill = root / "skills" / "test-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: test-skill\ndescription: test\n---\n", encoding="utf-8")
            target = base / "codex-skills"
            args = argparse.Namespace(
                runtime="codex",
                target=str(target),
                mode="auto",
                force=False,
            )
            with mock.patch.object(cli, "control_plane_root", return_value=root):
                with mock.patch.object(cli, "published_skill_names", return_value=["test-skill"]):
                    with redirect_stdout(io.StringIO()):
                        self.assertEqual(0, cli.command_install_skills(args))
            self.assertTrue((target / "test-skill").is_symlink())

    def test_generic_profile_requires_target_and_copies_standard_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            skill = root / "skills" / "test-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: test-skill\ndescription: test\n---\n", encoding="utf-8")
            target = base / "other-agent-skills"
            args = argparse.Namespace(
                runtime="generic",
                target=str(target),
                mode="auto",
                force=False,
            )
            with mock.patch.object(cli, "control_plane_root", return_value=root), \
                    mock.patch.object(cli, "published_skill_names", return_value=["test-skill"]), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(0, cli.command_install_skills(args))

            installed = target / "test-skill"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertFalse(installed.is_symlink())
            marker = json.loads((installed / ".cirrodata-install.json").read_text(encoding="utf-8"))
            self.assertEqual("generic", marker["runtime"])
            self.assertEqual("copy", marker["mode"])

            args.target = None
            with mock.patch.object(cli, "control_plane_root", return_value=root):
                with self.assertRaisesRegex(cli.CliError, "--target is required"):
                    cli.command_install_skills(args)

    def test_install_parser_exposes_hermes_profile(self):
        args = cli.build_parser().parse_args(["install-skills", "--runtime", "hermes"])
        self.assertEqual("hermes", args.runtime)
        self.assertIsNone(args.target)
        self.assertEqual("auto", args.mode)

    def test_claude_code_profile_copies_to_native_skill_directory(self):
        args = cli.build_parser().parse_args(["install-skills", "--runtime", "claude-code"])
        self.assertEqual("claude-code", args.runtime)
        self.assertEqual("copy", cli.INSTALL_PROFILES["claude-code"][1])
        self.assertEqual(Path.home() / ".claude" / "skills", cli.INSTALL_PROFILES["claude-code"][0])

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root = base / "bundle"
            skill = root / "skills" / "test-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: test-skill\ndescription: test\n---\n", encoding="utf-8")
            target = base / "claude-skills"
            install_args = argparse.Namespace(runtime="claude-code", target=str(target), mode="auto", force=False)
            with mock.patch.object(cli, "control_plane_root", return_value=root), \
                    mock.patch.object(cli, "published_skill_names", return_value=["test-skill"]), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(0, cli.command_install_skills(install_args))
            installed = target / "test-skill"
            self.assertTrue((installed / "SKILL.md").is_file())
            self.assertFalse(installed.is_symlink())
            marker = json.loads((installed / ".cirrodata-install.json").read_text(encoding="utf-8"))
            self.assertEqual("claude-code", marker["runtime"])

        doctor = cli.build_parser().parse_args(["doctor", "--agent-runtime", "claude-code"])
        self.assertEqual("claude-code", doctor.agent_runtime)
        self.assertIsNone(doctor.claude_code_skills_root)

    def test_install_and_doctor_parsers_expose_explicit_generic_profile(self):
        install = cli.build_parser().parse_args([
            "install-skills", "--runtime", "generic", "--target", "/agent/skills",
        ])
        self.assertEqual("generic", install.runtime)
        self.assertEqual("/agent/skills", install.target)

        doctor = cli.build_parser().parse_args([
            "doctor", "--agent-runtime", "generic", "--generic-skills-root", "/agent/skills",
        ])
        self.assertEqual("generic", doctor.agent_runtime)
        self.assertEqual("/agent/skills", doctor.generic_skills_root)


if __name__ == "__main__":
    unittest.main()
