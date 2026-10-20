from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class EvidenceGitAttributesTest(unittest.TestCase):
    def fixture(self, directory: str) -> Path:
        repo = Path(directory)
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        (repo / ".gitattributes").write_bytes((ROOT / ".gitattributes").read_bytes())
        return repo

    def test_frozen_evidence_preserves_crlf_and_original_whitespace(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = self.fixture(temporary)
            path = "evaluation/evidence/example/trace.log"
            target = repo / path
            target.parent.mkdir(parents=True)
            original = b"original log with trailing space \r\n\r\n"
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
