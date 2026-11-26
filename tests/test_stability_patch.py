from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cirrodata_skills.skill_install import install
from scripts.validate_team_trial import validate_evidence_archive


class StabilityPatch(unittest.TestCase):
    def test_conflict_interrupt_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target"
            target.mkdir()
            sources = {str(n): root / str(n) for n in range(5)}
            for path in sources.values():
                path.mkdir()
                (path / "version").write_text("new")
            (target / "4").mkdir()
            (target / "4" / "version").write_text("old")
            def run(force):
                install(target, sources, force=force, mode="copy", prepare_copy=lambda dest: None)
            with self.assertRaisesRegex(ValueError, "already exists"):
                run(False)
            self.assertEqual(["4"], [p.name for p in target.iterdir()])
            rename = Path.rename
            def interrupt(path, dest):
                if path.parent.name == "new" and path.name == "4":
                    raise KeyboardInterrupt()
                return rename(path, dest)
            with patch.object(Path, "rename", interrupt), self.assertRaises(KeyboardInterrupt):
                run(True)
            self.assertEqual(["4"], [p.name for p in target.iterdir()])
            self.assertEqual("old", (target / "4/version").read_text())
            run(True)
            self.assertEqual(["new"] * 5, [(target / n / "version").read_text() for n in sources])

    def test_actual_trial_manifest_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'sums').write_text('0' * 64 + '  item\n')
            errors, verified = validate_evidence_archive(root/'trial', {
                'root': '.', 'checksums': 'sums', 'checksums_sha256': '0' * 64}, [], strict=True)
            self.assertFalse(verified)
            self.assertIn("trial evidence checksum manifest digest mismatch", errors)

    def test_future_policy_is_blocked(self):
        from cirrodata_skills.release_investigation_quality import validate_quality
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version in ("0.18.2", "0.19.0", "1.2.3"):
                (root / "VERSION").write_text(version)
                self.assertTrue(validate_quality(root, root / "plan")["errors"])

    def test_hard_stop_and_recover_both_modes(self):
        import os
        import signal
        import subprocess
        import sys
        for mode in ("symlink", "copy"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                target = root / "skills"
                target.mkdir()
                sources = {}
                for i in range(5):
                    name = str(i)
                    old = root / ("old" + name)
                    old.mkdir()
                    (old / "version").write_text("old")
                    if mode == "symlink":
                        (target / name).symlink_to(old)
                    else:
                        (target / name).mkdir()
                        (target / name / "version").write_text("old")
                    sources[name] = root / name
                    sources[name].mkdir()
                    (sources[name] / "version").write_text("new")
                script = """
from pathlib import Path
import os, signal, sys
from cirrodata_skills.skill_install import install
root = Path(sys.argv[1])
rename = Path.rename
def crash(path, dest):
    if path.parent.name == 'new' and path.name == '2':
        os.kill(os.getpid(), signal.SIGKILL)
    return rename(path, dest)
Path.rename = crash
install(root/'skills', {str(i):root/str(i) for i in range(5)}, mode=sys.argv[2], force=True, prepare_copy=lambda _:None)
"""
                result = subprocess.run([sys.executable, "-c", script, tmp, mode])
                self.assertEqual(result.returncode, -signal.SIGKILL)
                for name in sources:
                    self.assertEqual("old", (target/".cirrodata-install-v1/previous"/name/"version").read_text())
                for attempt in range(2):
                    install(target, sources, mode=mode, force=False, prepare_copy=None, recover_only=True)
                    self.assertEqual(["old"]*5, [(target/n/"version").read_text() for n in sources])
