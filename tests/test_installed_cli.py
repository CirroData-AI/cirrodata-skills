import argparse
import io
import json
import os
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

            self.assertIn(f"cirrodata-skills {cirrodata_skills.__version__}", text.split("---", 2)[2])

    def test_linked_hermes_entries_check_their_source_version_first(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            target = Path(tmp) / "hermes skills"
            args = cli.build_parser().parse_args([
                "install-skills", "--runtime", "hermes", "--target", str(target), "--mode", "symlink",
            ])
            self.assertEqual(0, cli.command_install_skills(args))
            for name in cli.published_skill_names(cli.control_plane_root()):
                link = target / name
                self.assertTrue(link.is_symlink())
                self.assertEqual(cli.__version__, (link.resolve() / "../../VERSION").read_text().strip())
                body = (link / "SKILL.md").read_text().split("---", 2)[2]
                preflight = body.split("cirrodata-skills --version", 1)[0]
                self.assertIn("skill_dir", preflight)
                self.assertIn("physical directory", preflight)
                self.assertIn("../../VERSION", preflight)
                self.assertNotIn("cirrodata-skills ", preflight)
                self.assertIn("Stop if either check fails", body)
                self.assertIn("--agent-runtime", body)

    def test_hermes_home_is_resolved_when_command_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            custom_home = Path(tmp) / "custom profile"
            args = cli.build_parser().parse_args(["install-skills", "--runtime", "hermes"])
            with mock.patch.dict(os.environ, {"HERMES_HOME": str(custom_home)}), redirect_stdout(io.StringIO()):
                self.assertEqual(0, cli.command_install_skills(args))
                self.assertTrue((custom_home / "skills/doris-repair-cycle/SKILL.md").is_file())
                args = cli.build_parser().parse_args(["doctor", "--agent-runtime", "hermes"])
                with mock.patch.object(cli, "build_doctor_report", return_value={"status": "ready"}) as report:
                    cli.command_doctor(args)
                    self.assertEqual(custom_home / "skills", report.call_args.kwargs["install_profiles"]["hermes"][0])
                    args.hermes_skills_root = str(Path(tmp) / "override")
                    cli.command_doctor(args)
                    self.assertEqual(Path(tmp) / "override", report.call_args.kwargs["install_profiles"]["hermes"][0])

    def test_hermes_doctor_checks_executable_on_terminal_path(self):
        from cirrodata_skills import doctor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            target = root / "skills"
            skill = target / "example"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").touch()
            (skill / ".cirrodata-install.json").write_text(json.dumps({"runtime": "hermes", "product_version": "2"}))
            exe = bin_dir / "cirrodata-skills"
            with mock.patch.dict(os.environ, {"PATH": str(bin_dir), "HERMES_HOME": str(root)}), \
                    mock.patch.object(doctor, "inspect_repository", return_value=({}, [])), \
                    mock.patch.object(doctor, "inspect_runtime", return_value=({}, [])):
                for response, cli_status in [(None, "missing"), ("exit 1", "failed"),
                                             ("echo cirrodata-skills 1", "version_mismatch"),
                                             ("echo cirrodata-skills 2", "ready")]:
                    if response:
                        exe.write_text("#!/bin/sh\n" + response + "\n")
                        exe.chmod(0o755)
                    for runtime in ("auto", "hermes", "all"):
                        report = doctor.build_report(
                            root=root, version="2", skill_names=["example"], agent_runtime=runtime,
                            install_profiles={"hermes": (target, "copy")},
                            repo=root, base_ref="HEAD", runtime_root=None, regression_jar=None,
                        )
                        self.assertEqual(cli_status, report["agent_skills"]["hermes"]["cli"]["status"])
                        self.assertEqual("ready" if cli_status == "ready" else "product_installation_blocked",
                                         report["status"])

    def test_active_roots_and_explicit_targets_for_copied_entries(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            base = Path(tmp)
            configured = {env: str(base / f"{runtime} profile") for runtime, env in cli.PROFILE_HOME_VARIABLES.items()}
            with mock.patch.dict(os.environ, configured):
                for runtime in cli.INSTALL_RUNTIMES:
                    target = base / f"{runtime} explicit"
                    args = cli.build_parser().parse_args(["install-skills", "--runtime", runtime, "--mode", "copy",
                                                          "--target", str(target)])
                    self.assertEqual(0, cli.command_install_skills(args))
                    if runtime != "generic":
                        profile = Path(configured[cli.PROFILE_HOME_VARIABLES[runtime]]) / "skills"
                        self.assertFalse(profile.exists())
                        args.target = None
                        self.assertEqual(0, cli.command_install_skills(args))
                        self.assertTrue((profile / "doris-repair-cycle/SKILL.md").exists())
                    for name in cli.published_skill_names(cli.control_plane_root()):
                        body = (target / name / "SKILL.md").read_text().split("---", 2)[2]
                        self.assertIn(f"cirrodata-skills {cli.__version__}", body)
                        self.assertIn(f"--agent-runtime {runtime}", body)
                        self.assertIn(f"--{runtime}-skills-root", body)

    def test_doctor_runs_one_probe_per_terminal_and_honors_auto_profiles(self):
        from cirrodata_skills import doctor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profiles = {name: (root / name, "copy") for name in cli.INSTALL_RUNTIMES}
            for name, (path, _) in profiles.items():
                if name == "hermes":
                    continue
                dest = path / "example"
                dest.mkdir(parents=True)
                (dest / "SKILL.md").touch()
                (dest / ".cirrodata-install.json").write_text(json.dumps({"runtime": name, "product_version": "2"}))
            def report(runtime):
                return doctor.build_report(root=root, version="2", skill_names=["example"], agent_runtime=runtime,
                                           install_profiles=profiles, repo=root, base_ref="HEAD",
                                           runtime_root=None, regression_jar=None)
            with mock.patch.object(doctor, "inspect_agent_cli", return_value=({"status": "ready"}, "")) as probe, \
                    mock.patch.object(doctor, "inspect_repository", return_value=({}, [])), \
                    mock.patch.object(doctor, "inspect_runtime", return_value=({}, [])), \
                    mock.patch.dict(os.environ, {"HERMES_HOME": tmp, "CODEX_HOME": "", "CLAUDE_CONFIG_DIR": ""}):
                self.assertEqual("product_installation_blocked", report("auto")["status"])
                with mock.patch.dict(os.environ, {"CODEX_HOME": tmp}):
                    self.assertEqual("ready", report("auto")["status"])
                self.assertEqual("ready", report("generic")["status"])
                probe.reset_mock()
                self.assertEqual("product_installation_blocked", report("all")["status"])
                probe.assert_called_once_with("2")
                probe.return_value = ({"status": "version_mismatch"}, "Agent CLI check version_mismatch")
                for runtime in cli.INSTALL_RUNTIMES:
                    self.assertEqual("product_installation_blocked", report(runtime)["status"])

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
        self.assertEqual("copy", cli.install_profiles()["claude-code"][1])
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}):
            self.assertEqual(Path.home() / ".claude" / "skills", cli.install_profiles()["claude-code"][0])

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
