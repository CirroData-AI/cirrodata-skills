import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from cirrodata_skills import cli, first_pass_handoff as handoff


class FirstPassHandoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name).resolve()
        self.run = "test-run"
        self.inputs = self.workspace / "inputs" / self.run
        self.inputs.mkdir(parents=True)
        contract = {"input_root": str(self.inputs), "repository": {"base_sha": "abc"}}
        path = self.workspace / "runs" / self.run / "repair-cycle-input.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(contract))
        self.report = {"schema_version": "cirrodata.localization-investigation/v2", "run_id": self.run,
                       "baseline_commit": "abc", "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "observation": "中文"}
        self.raw = (json.dumps(self.report, indent=2, ensure_ascii=False) + "\n").encode()
        self.source = self.inputs / handoff.REPORT
        self.receipt = self.inputs / handoff.RECEIPT
        self.args = ["replay", "investigate-v2", "--workspace", str(self.workspace),
                     "--run-id", self.run, "--index-dir", "/fixture-index"]

    def invoke(self, stdout, report=None):
        err = io.StringIO()
        with patch.object(cli, "investigate_run", return_value=report or self.report), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(err):
            code = cli.main(self.args)
        return code, err.getvalue()

    def test_stdout_export_handoff_and_partial_recovery(self):
        out = io.StringIO()
        code, err = self.invoke(out)
        self.assertEqual(0, code, err)
        self.assertIn("tasks resume", err)
        self.assertEqual(self.raw, out.getvalue().encode())
        self.assertEqual(self.raw, self.source.read_bytes())
        expected_receipt = hashlib.sha256(self.raw).hexdigest() + "  first-pass.json\n"
        self.assertEqual(expected_receipt, self.receipt.read_text())
        for missing in (self.receipt, self.source):
            missing.unlink()
            with (self.workspace / "custom-export.json").open("w") as export:
                self.assertEqual(0, self.invoke(export)[0])
            self.assertEqual(self.raw, (self.workspace / "custom-export.json").read_bytes())
            self.assertEqual(self.raw, self.source.read_bytes())
            self.assertEqual(expected_receipt, self.receipt.read_text())

    def test_shell_redirect_to_canonical_report_and_collision(self):
        for mode in ("w", "w", "a"):
            with self.source.open(mode) as stdout:
                code, err = self.invoke(stdout)
                self.assertEqual(0, code, err)
            self.assertEqual(self.raw, self.source.read_bytes())
        changed = {**self.report, "different_budget": True}
        old_receipt = self.receipt.read_bytes()
        self.assertEqual(2, self.invoke(io.StringIO(), changed)[0])
        self.assertEqual(self.raw, self.source.read_bytes())
        with self.source.open("w") as stdout:
            self.assertEqual(2, self.invoke(stdout, changed)[0])
        self.assertEqual(old_receipt, self.receipt.read_bytes())
        with self.source.open("w") as stdout:
            self.assertEqual(0, self.invoke(stdout)[0])
        self.assertEqual(self.raw, self.source.read_bytes())

    def test_damaged_legacy_files_and_symlinks_are_preserved(self):
        out = io.StringIO()
        for damaged in (b"", b"unrelated"):
            self.source.write_bytes(damaged)
            self.assertEqual(2, self.invoke(out)[0])
            self.assertEqual(damaged, self.source.read_bytes())
            self.assertFalse(self.receipt.exists())
        self.source.unlink()
        self.receipt.symlink_to(self.workspace / "elsewhere")
        self.assertEqual(2, self.invoke(out)[0])
        self.assertTrue(self.receipt.is_symlink())
        self.assertFalse(self.source.exists())

    def test_concurrent_publication_keeps_first_complete_pair(self):
        def attempt(i):
            report = {**self.report, "sample": i % 2}
            raw = json.dumps(report).encode()
            try:
                handoff.save(self.workspace, self.run, report, raw, io.StringIO())
                return raw
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(attempt, range(8)))
        self.assertEqual([self.source.read_bytes()] * 4, [raw for raw in results if raw])
        self.assertEqual(handoff.checksum(self.source.read_bytes()) + b"\n", self.receipt.read_bytes())
