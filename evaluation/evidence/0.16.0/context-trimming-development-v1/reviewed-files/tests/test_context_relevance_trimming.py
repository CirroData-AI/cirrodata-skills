import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import apply_patch_plan, context_pack


class ContextRelevanceTrimmingTest(unittest.TestCase):
    def fixture(self, root, extra=None):
        contents = {"be/src/functions/kernel.cpp": 'int compute_nullable_value(int x) { return x; }\n',
                    "be/src/comments/example.cpp": '// compute_nullable_value(x)\nint other() { return 1; }\n',
                    **{f"be/src/runtime/worker_{i}/worker.cpp": 'int worker() { return 1; } // wrong result function state\n'
                       for i in range(12)}, **(extra or {})}
        records = []
        for name, content in contents.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
            records.append({"path": name, "tokens": sorted(context_pack.tokenize(content))})
        return records

    def select(self, root, records, query="select compute_nullable_value(1)", entries=None, changed=None, limit=11):
        diagnostics = {}
        plan = {"task": {"query": query, "task_type": "bugfix"}}
        selected = context_pack.select_candidate_files(root, records, entries or [], context_pack.tokenize(query),
                                                       changed or [], {}, plan, limit, 65536, diagnostics)
        return selected, diagnostics

    def test_direct_clue_trims_background_but_retains_complete_index_references(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = self.fixture(root)
            for reverse in (False, True):
                selected, report = self.select(root, records[::-1] if reverse else records)
                self.assertEqual(["be/src/functions/kernel.cpp", "be/src/comments/example.cpp"], [item[0] for item in selected])
                self.assertEqual(12, report["trimmed_files"])
                self.assertTrue(report["active"])
                self.assertFalse(report["authorization_granted"])

    def test_generic_query_does_not_manufacture_a_single_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            selected, report = self.select(root, self.fixture(root), query="wrong result function state")
            self.assertFalse(report["active"])
            self.assertEqual(0, report["trimmed_files"])
            self.assertEqual(11, len(selected))
            self.assertLessEqual(selected[0][2][0] - selected[1][2][0], 10)

    def test_all_direct_matches_survive_even_below_top_score(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            other = "be/src/exprs/other.cpp"
            records = self.fixture(root, {other: 'int compute_nullable_value(int x) { throw Error("invalid nullable state"); }'})
            selected, _report = self.select(root, records, query="compute_nullable_value(1) invalid nullable state")
            self.assertEqual({other, "be/src/functions/kernel.cpp", "be/src/comments/example.cpp"}, {item[0] for item in selected})
            self.assertGreater(selected[0][2][0] - selected[1][2][0], 10)

    def test_weak_competitor_at_or_above_floor_is_retained(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = self.fixture(root)
            original = context_pack.score_file
            reference = self.select(root, records)[0][0][2][0]
            for weak_score, retained in ((500, True), (reference - 10, True), (reference - 11, False)):
                def score(path, *args, **kwargs):
                    value = original(path, *args, **kwargs)
                    return (weak_score, *value[1:]) if path.endswith("/worker_0/worker.cpp") else value
                with self.subTest(score=weak_score), patch.object(context_pack, "score_file", side_effect=score):
                    selected, _report = self.select(root, records)
                    self.assertEqual(retained, "be/src/runtime/worker_0/worker.cpp" in {item[0] for item in selected})
                    if weak_score == 500:
                        self.assertEqual("be/src/runtime/worker_0/worker.cpp", selected[0][0])

    def test_concrete_context_tests_and_changed_files_are_protected_not_directory_hints(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = self.fixture(root, {"be/test/kernel_test.cpp": "int test() { return 0; }"})
            paths = ["be/src/runtime/worker_0/worker.cpp", "be/test/kernel_test.cpp"]
            entries = [{"path": path, "bucket": "tests" if "/test/" in path else "supporting",
                        "source": "rule-test-candidate" if "/test/" in path else "review-context"} for path in paths]
            entries.append({"path": "be/src/runtime/", "source": "module-hint", "bucket": "supporting"})
            changed = "be/src/runtime/worker_1/worker.cpp"
            selected, report = self.select(root, records, entries=entries, changed=[changed])
            self.assertEqual({"be/src/functions/kernel.cpp", "be/src/comments/example.cpp", *paths, changed}, {item[0] for item in selected})
            self.assertGreater(report["trimmed_files"], 0)
            with self.assertRaisesRegex(ValueError, "CONTEXT_MANDATORY_PATH_MISSING"):
                self.select(root, records, entries=[{"path": "be/test/absent_test.cpp", "source": "rule-test-candidate"}])

    def test_equal_direct_candidates_remain_manifest_ambiguous_and_exclusions_are_not_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            other = "be/src/exprs/peer.cpp"
            selected, diagnostics = self.select(root, self.fixture(root, {other: "int compute_nullable_value(int x) { return x; }"}))
            payload = {"context_files": [{"path": path, "score": score[0], "priority": score[2],
                                         "source": score[3], "reason": score[4]} for path, _, score in selected],
                       "context_budget": {"relevance_filter": diagnostics}}
            ranked = apply_patch_plan.collect_ranked_paths({}, payload, {})
            self.assertEqual({other, "be/src/functions/kernel.cpp", "be/src/comments/example.cpp"}, set(ranked))
            allowed, _, decision = apply_patch_plan.resolve_localization(list(ranked), ranked, ambiguity_score_gap=10)
            self.assertEqual([], allowed)
            self.assertEqual("ambiguous", decision["decision"])

    def test_index_reference_survives_manifest_score_saturation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            owner, decoy = "be/src/functions/SharedStateNode.cpp", "be/src/comments/decoy.cpp"
            records = self.fixture(root, {owner: "class SharedStateNode {};", decoy: "// SharedStateNode\nint other() { return 0; }"})
            original = context_pack.score_file
            def score(path, *args, **kwargs):
                result = original(path, *args, **kwargs)
                return (200.0, *result[1:]) if path == decoy else result
            with patch.object(context_pack, "score_file", side_effect=score):
                selected, _ = self.select(root, records, query="SharedStateNode fails")
            self.assertEqual({owner, decoy}, {item[0] for item in selected})
            payload = {"context_files": [{"path": path, "score": value[0], "priority": value[2],
                                         "source": value[3], "reason": value[4]} for path, _, value in selected]}
            ranked = apply_patch_plan.collect_ranked_paths({}, payload, {})
            allowed, _, decision = apply_patch_plan.resolve_localization(list(ranked), ranked, ambiguity_score_gap=10)
            self.assertEqual("ambiguous", decision["decision"])
            self.assertEqual([], allowed)

    def test_companion_expansion_cannot_displace_required_or_competing_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            owner, peer, header = "be/src/functions/kernel.cpp", "be/src/exprs/peer.cpp", "be/src/functions/policy.h"
            records = self.fixture(root, {owner: '#include "policy.h"\nint compute_nullable_value(int x) { return x; }',
                                           peer: "int compute_nullable_value(int x) { return x; }",
                                           header: "enum Policy { Keep };"})
            selected, _ = self.select(root, records, limit=2)
            expanded, metadata = context_pack.expand_direct_cpp_include_companions(
                root, selected, {item["path"]: item for item in records}, 2, 65536, {owner, peer})
            self.assertEqual({owner, peer}, {item[0] for item in expanded})
            self.assertEqual([], metadata)
            expanded, metadata = context_pack.expand_direct_cpp_include_companions(
                root, selected, {item["path"]: item for item in records}, 3, 65536, {owner, peer})
            self.assertEqual({owner, peer, header}, {item[0] for item in expanded})
            self.assertEqual([{"source": owner, "path": header}], metadata)

    def test_full_mandatory_budget_does_not_admit_an_extra_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            owner = "be/src/functions/kernel.cpp"
            selected, _ = self.select(root, self.fixture(root), entries=[{"path": owner, "source": "root-cause"}], limit=1)
            self.assertEqual([owner], [item[0] for item in selected])
            with self.assertRaisesRegex(ValueError, "PROTECTED_PATHS_EXCEED_BUDGET"):
                context_pack.fit_companion_expansion(selected, 0, {owner})

    def test_pack_explains_trimming_and_respects_existing_payload_budget(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo, index = root / "repo", root / "index"
            index.mkdir()
            records = self.fixture(repo)
            (index / "files.jsonl").write_text("".join(json.dumps(item) + "\n" for item in records))
            plan = root / "plan.json"
            plan.write_text(json.dumps({"task": {"query": "select compute_nullable_value(1)"},
                                        "patch_permission": {"status": "investigation_only"}}))
            args = context_pack.parse_args(["--repo-dir", str(repo), "--index-dir", str(index), "--patch-plan", str(plan),
                                            "--output-dir", str(root / "pack"), "--max-files", "11"])
            pack = context_pack.build_context_pack(args)
            self.assertTrue(pack.context_budget["relevance_filter"]["active"])
            self.assertEqual(1, pack.context_budget["relevance_filter"]["direct_evidence_files"])
            self.assertEqual(4, len(pack.context_budget["relevance_filter"]["trimmed_sample"]))
            self.assertTrue(pack.context_budget["relevance_filter"]["trimmed_sample_truncated"])
            self.assertNotIn("direct_evidence_paths", pack.context_budget["relevance_filter"])
            self.assertEqual("investigation_only", pack.patch_permission["status"])
            self.assertEqual(2, pack.context_budget["files_included"])
            self.assertLessEqual(pack.context_budget["used_total_bytes"], args.max_total_context_bytes)
            self.assertIn("weak context trimmed:", context_pack.render_markdown(pack))


if __name__ == "__main__":
    unittest.main()
