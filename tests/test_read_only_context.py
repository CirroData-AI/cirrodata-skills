from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import apply_patch_plan, context_pack, validate_artifact_contract


class ReadOnlyContextTest(unittest.TestCase):
    def fixture(self, temporary, suffix="java"):
        root = Path(temporary).resolve()
        repo, index = root / "repo", root / "index"
        repo.mkdir()
        index.mkdir()
        owner, dependency = f"be/src/Owner.{suffix}", f"be/src/Dependency.{suffix}"
        for path in (owner, dependency):
            target = repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("public class Dependency { public boolean nullable() { return true; } }\n" if suffix == "java" else "struct Dependency { bool nullable() { return true; } };\n")
        for command in (["init", "-q"], ["add", "."], ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.test", "commit", "-qm", "baseline"]):
            subprocess.run(["git", "-C", str(repo), *command], check=True, capture_output=True)
        baseline = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        records = [{"path": path, "tokens": ["nullable"]} for path in (owner, dependency)]
        (index / "files.jsonl").write_text("".join(json.dumps(item) + "\n" for item in records))
        from cirrodata_skills.index_binding import bind_index, repository_identity
        for name in ('symbols.jsonl', 'tests.jsonl'):
            (index / name).write_text('')
        (index / 'summary.json').write_text(json.dumps({'repo_dir': str(repo),
            'repository_binding': bind_index(repo, index, repository_identity(repo), config={'fixture': True}, producer='fixture')}))
        plan = root / "plan.json"
        plan.write_text(json.dumps({"inputs": {"repo_dir": str(repo)}, "task": {"query": "nullable metadata"},
            "patch_permission": {"status": "patch_allowed"}, "context_to_read": {"primary": [
                {"path": owner, "source": "root-cause", "priority": "high", "reason": "implementation owner"}]}}))
        request = root / "request.json"
        request.write_text(json.dumps({"schema_version": "cirrodata.read-only-context-request/v1",
            "baseline_commit": baseline, "read_only": True, "files": [{"path": dependency,
                "reason": "Verify the directly used nullability dependency API without editing it."}]}))
        args = context_pack.parse_args(["--repo-dir", str(repo), "--base-ref", baseline,
            "--index-dir", str(index), "--patch-plan", str(plan), "--output-dir", str(root / "pack"),
            "--read-only-context-request", str(request), "--max-files", "2"])
        return root, repo, owner, dependency, records, args

    def test_two_dependency_families_are_bound_budgeted_and_not_editable(self):
        for suffix in ("java", "h"):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {}, clear=True):
                root, repo, owner, dependency, records, args = self.fixture(temporary, suffix)
                pack = context_pack.build_context_pack(args)
                self.assertEqual([owner, dependency], [item.path for item in pack.context_files])
                binding = pack.read_only_context["files"][0]
                self.assertEqual(hashlib.sha256((repo / dependency).read_bytes()).hexdigest(), binding["sha256"])
                self.assertFalse(pack.read_only_context["execution_authorized"])
                self.assertLessEqual(pack.context_budget["used_total_bytes"], args.max_total_context_bytes)
                payload = asdict(pack)
                # Even forged high ranking/root-cause text cannot promote the dependency.
                payload["context_files"][1].update({"score": 9999, "source": "root-cause"})
                context = root / "context.json"
                context.write_text(json.dumps(payload))
                (root / "spec.json").write_text("{}")
                (root / "evidence.yaml").write_text("evidence:\n  reproduction:\n    status: imported_from_issue\n")
                manifest = apply_patch_plan.build_manifest(SimpleNamespace(
                    patch_plan=args.patch_plan, context_pack=str(context), spec_change=str(root / "spec.json"),
                    evidence=str(root / "evidence.yaml"), candidate_patch=None, max_allowed_files=6,
                    min_allowed_file_score=35, max_allowed_test_files=12, allow_test_only=False,
                    force_allow_manifest=True, required_test=[], ambiguity_score_gap=10, select_localization_group=""))
                self.assertEqual([owner], manifest["allowed_files"])
                self.assertNotIn(dependency, manifest["allowed_files"])
                self.assertNotIn(dependency, manifest["allowed_test_files"])
                self.assertIn(dependency, manifest["review_context_files"])
                path = Path(args.read_only_context_request)
                self.assertFalse(validate_artifact_contract.fallback_validate(json.loads(path.read_text())))
                self.assertIn("cirrodata.read-only-context-request/v1", validate_artifact_contract.SCHEMA_FILES)
                contract = validate_artifact_contract.validate_path(path, Path(__file__).resolve().parents[1] / "schemas")
                self.assertEqual("pass", contract["status"])
                candidate = root / "candidate.patch"
                candidate.write_text(f"diff --git a/{dependency} b/{dependency}\n")
                args_manifest = SimpleNamespace(
                    patch_plan=args.patch_plan, context_pack=str(context), spec_change=str(root / "spec.json"),
                    evidence=str(root / "evidence.yaml"), candidate_patch=str(candidate), max_allowed_files=6,
                    min_allowed_file_score=35, max_allowed_test_files=12, allow_test_only=False,
                    force_allow_manifest=True, required_test=[], ambiguity_score_gap=10, select_localization_group="")
                with self.assertRaisesRegex(ValueError, "MANIFEST_READ_ONLY_CONTEXT_SCOPE_CONFLICT"):
                    apply_patch_plan.build_manifest(args_manifest)

    def test_invalid_requests_and_stale_index_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {}, clear=True):
            root, repo, owner, dependency, records, args = self.fixture(temporary)
            path = Path(args.read_only_context_request)
            original = json.loads(path.read_text())
            variants = [dict(original, baseline_commit="0" * 40), dict(original, read_only=False),
                        dict(original, files=original["files"] * 4), dict(original, files=original["files"] * 2),
                        dict(original, files=[dict(original["files"][0], path="../outside.java")])]
            for value in variants:
                path.write_text(json.dumps(value))
                with self.assertRaisesRegex(ValueError, "READ_ONLY_CONTEXT"):
                    context_pack.load_read_only_context(args, repo, {item["path"]: item for item in records})
            path.write_text(json.dumps(original))
            with self.assertRaisesRegex(ValueError, "READ_ONLY_CONTEXT_INVALID"):
                context_pack.load_read_only_context(args, repo, {})

    def test_source_drift_symlink_and_oversize_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {}, clear=True):
            root, repo, owner, dependency, records, args = self.fixture(temporary)
            source = repo / dependency
            data = source.read_bytes()
            source.write_text("modified source\n")
            with self.assertRaisesRegex(ValueError, "SOURCE_DRIFT"):
                context_pack.load_read_only_context(args, repo, {item['path']: item for item in records})
            source.unlink()
            source.symlink_to(repo / owner)
            with self.assertRaisesRegex(ValueError, "NOT_REGULAR_SOURCE"):
                context_pack.load_read_only_context(args, repo, {item['path']: item for item in records})
            source.unlink()
            source.write_bytes(data)
            args.max_file_bytes = 8
            with self.assertRaisesRegex(ValueError, "SOURCE_EXCEEDS_BUDGET"):
                context_pack.build_context_pack(args)

    def test_budget_and_mandatory_scope_conflicts_block(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {}, clear=True):
            root, repo, owner, dependency, records, args = self.fixture(temporary)
            args.max_files = 1
            with self.assertRaisesRegex(ValueError, "FILE_BUDGET_EXCEEDED"):
                context_pack.build_context_pack(args)
            args.max_files, args.max_total_context_bytes = 2, 1
            with self.assertRaisesRegex(ValueError, "PAYLOAD_BUDGET_EXCEEDED"):
                context_pack.build_context_pack(args)
            request = Path(args.read_only_context_request)
            value = json.loads(request.read_text())
            value["files"][0]["path"] = owner
            request.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, "CONFLICTS_WITH_REQUIRED_SCOPE"):
                context_pack.build_context_pack(args)

    def test_request_outside_bound_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict("os.environ", {}, clear=True):
            root, repo, owner, dependency, records, args = self.fixture(temporary)
            with patch.dict("os.environ", {"RUN_MANIFEST": str(root / "other-run/run-manifest.json")}):
                with self.assertRaisesRegex(ValueError, "OUTSIDE_RUN"):
                    context_pack.build_context_pack(args)
            with patch.dict("os.environ", {"RUN_DIR": str(root / "other-run")}):
                with self.assertRaisesRegex(ValueError, "OUTSIDE_RUN"):
                    context_pack.build_context_pack(args)


if __name__ == "__main__":
    unittest.main()
