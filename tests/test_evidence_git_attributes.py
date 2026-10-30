from pathlib import Path
import hashlib
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def inventory_errors(repo: Path, inventories: list[Path]) -> list[str]:
    errors = []
    members = []
    for inventory in inventories:
        for line in inventory.read_text().splitlines():
            digest, relative = line.split("  ", 1)
            path = inventory.parent / relative
            if not path.resolve().is_relative_to(inventory.parent.resolve()) or path.is_symlink() or not path.is_file():
                errors.append(f"missing or unsafe inventory member: {relative}")
                continue
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                errors.append(f"inventory hash mismatch: {relative}")
            members.append(path.relative_to(repo).as_posix())
    if members:
        result = subprocess.run(["git", "-C", str(repo), "check-ignore", "--no-index", "--stdin", "-z"],
                                input=("\0".join(members) + "\0").encode(), capture_output=True)
        if result.returncode not in (0, 1):
            errors.append("cannot validate inventory ignore policy")
        for ignored in result.stdout.decode().split("\0"):
            if ignored:
                errors.append(f"inventory member ignored by git: {ignored}")
    return errors


class EvidenceGitAttributesTest(unittest.TestCase):
    def fixture(self, directory: str) -> Path:
        repo = Path(directory)
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        (repo / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
        (repo / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
        return repo

    def test_audit_build_proofs_and_raw_logs_are_not_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            for relative in ("runtime/build/build-proof.json", "runtime/fe/log/fe.log", "runtime/be/log/be.INFO"):
                path = "evaluation/evidence/example/" + relative
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("frozen audit metadata\n")
                result = subprocess.run(["git", "-C", str(repo), "check-ignore", "--no-index", "-q", path])
                self.assertEqual(1, result.returncode, path)
                subprocess.run(["git", "-C", str(repo), "add", "--", path], check=True, capture_output=True)
                self.assertEqual(target.read_bytes(), subprocess.check_output(["git", "-C", str(repo), "show", ":" + path]))

    def test_audit_metadata_exception_does_not_admit_build_or_runtime_binaries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            for path in ("build/build-proof.json", "log/fe.log", "evaluation/evidence/example/runtime/build/lib.a",
                         "evaluation/evidence/example/runtime/build/nested/server.o",
                         "evaluation/evidence/example/runtime/be/log/server.bin"):
                result = subprocess.run(["git", "-C", str(repo), "check-ignore", "--no-index", "-q", path])
                self.assertEqual(0, result.returncode, path)

    def test_frozen_source_evidence_inventory_members_exist_match_and_are_not_ignored(self) -> None:
        inventories = sorted(path for version in ("0.16.0", "0.16.1", "0.17.0")
                             for path in (ROOT / "evaluation/evidence" / version).glob("*/SHA256SUMS"))
        self.assertTrue(inventories)
        self.assertEqual([], inventory_errors(ROOT, inventories))

    def test_only_exact_frozen_v5_extra_logs_are_admitted(self) -> None:
        prefix = 'evaluation/evidence/0.17.0/runtime-v5-golden-order-blocked-v1/runtime/'
        admitted = ('fe/log/fe.out', 'be/log/be.out', 'be/log/be.WARNING',
                    'be/log/be.WARNING.log.20261028-095733', 'be/log/be.gc.log.20261028-095724',
                    'be/log/be.INFO.log.20261028-095732')
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            original = b'original frozen log \r\n\r\n'
            for name in admitted:
                path = prefix + name
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(original)
                result = subprocess.run(['git', '-C', str(repo), 'check-ignore', '--no-index', '-q', path])
                self.assertEqual(1, result.returncode, path)
                subprocess.run(['git', '-C', str(repo), '-c', 'core.autocrlf=true', 'add', '--', path],
                               check=True, capture_output=True)
                self.assertEqual(original, subprocess.check_output(['git', '-C', str(repo), 'show', ':' + path]))
            for path in (prefix + 'be/log/server.bin', prefix + 'be/log/be.INFO.log.20990101-000000',
                         prefix + 'be/log/nested/be.out', prefix.replace('v1/', 'v2/') + 'fe/log/fe.out',
                         'evaluation/evidence/other/runtime/be/log/be.WARNING'):
                result = subprocess.run(['git', '-C', str(repo), 'check-ignore', '--no-index', '-q', path])
                self.assertEqual(0, result.returncode, path)

    def test_inventory_guard_rejects_missing_changed_and_ignored_members(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            directory = repo / "evaluation/evidence/example"
            directory.mkdir(parents=True)
            changed = directory / "changed.log"
            changed.write_text("changed")
            ignored = directory / "runtime/build/lib.a"
            ignored.parent.mkdir(parents=True)
            ignored.write_bytes(b"not a real binary")
            inventory = directory / "SHA256SUMS"
            inventory.write_text("0" * 64 + "  missing.log\n" + "0" * 64 + "  changed.log\n" +
                                 hashlib.sha256(ignored.read_bytes()).hexdigest() + "  runtime/build/lib.a\n")
            errors = inventory_errors(repo, [inventory])
            self.assertTrue(any("missing or unsafe" in error for error in errors), errors)
            self.assertTrue(any("hash mismatch" in error for error in errors), errors)
            self.assertTrue(any("ignored by git" in error for error in errors), errors)

    def test_frozen_evidence_preserves_crlf_and_original_whitespace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            original = b"original log with trailing space \r\n\r\n"
            for path in ("evaluation/evidence/example/trace.log", "release/evidence/example/trace.log"):
                with self.subTest(path=path):
                    target = repo / path
                    target.parent.mkdir(parents=True)
                    target.write_bytes(original)
                    subprocess.run(
                        ["git", "-C", str(repo), "-c", "core.autocrlf=true", "add", "--", path],
                        check=True, capture_output=True,
                    )
                    indexed = subprocess.check_output(["git", "-C", str(repo), "show", ":" + path])
                    self.assertEqual(original, indexed)
            result = subprocess.run(
                ["git", "-C", str(repo), "-c", "core.whitespace=blank-at-eol", "diff", "--cached", "--check"],
                capture_output=True, text=True,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_source_whitespace_is_not_exempted_by_evidence_policy(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            path = "scripts/example.py"
            target = repo / path
            target.parent.mkdir()
            target.write_text("value = 1 \n")
            subprocess.run(["git", "-C", str(repo), "add", "--", path], check=True, capture_output=True)
            result = subprocess.run(
                ["git", "-C", str(repo), "-c", "core.whitespace=blank-at-eol", "diff", "--cached", "--check"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, result.returncode)
            self.assertIn("scripts/example.py:1: trailing whitespace", result.stdout)


if __name__ == "__main__":
    unittest.main()
