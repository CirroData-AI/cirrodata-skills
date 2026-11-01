from pathlib import Path
import subprocess
import tempfile
import unittest

from cirrodata_skills.repository_structure import repository_structure, investigation_hypotheses
from cirrodata_skills.qualification import QualificationError


class RepositoryStructureTest(unittest.TestCase):
    def fixture(self, directory):
        repo = Path(directory)
        def git(*args):
            return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.DEVNULL).decode().strip()
        git('init', '-q')
        git('config', 'user.name', 'Test')
        git('config', 'user.email', 'test@example.com')
        sources = {'fe/Main.java': 'import protocol.Request;\nclass Main {}\n',
                   'fe/pom.xml': '<project/>', 'be/worker.cpp': '#include "common.h"\n',
                   'be/CMakeLists.txt': 'project(test)', 'be/common.h': 'void execute();',
                   'other/common.h': 'void other();', 'protocol/Request.java': 'class Request {}',
                   'protocol/request.proto': 'message Request {}', 'test/check.sql': 'select 1;',
                   'unknown/data.xyz': 'opaque'}
        for name, text in sources.items():
            path = repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        (repo/'external.h').symlink_to('/does/not/exist')
        git('add', '.')
        git('commit', '-qm', 'fixture')
        return repo, git('rev-parse', 'HEAD'), git

    def test_bound_tree_relations_preserve_ambiguity_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, commit, git = self.fixture(directory)
            (repo/'fe/Main.java').write_text('uncommitted replacement')
            before = git('status', '--porcelain')
            graph = repository_structure(repo, commit)
            self.assertEqual(before, git('status', '--porcelain'))
            java = next(r for r in graph['references'] if r['source'] == 'fe/Main.java')
            self.assertEqual(['protocol/Request.java'], java['candidate_targets'])
            cpp = next(r for r in graph['references'] if r['source'] == 'be/worker.cpp')
            self.assertEqual('ambiguous', cpp['resolution'])
            self.assertEqual(['be/common.h', 'other/common.h'], cpp['candidate_targets'])
            self.assertEqual([{'path': 'external.h', 'reason': 'non_regular_tree_entry'}], graph['skipped'])
            nodes = {n['path']: n for n in graph['nodes']}
            self.assertEqual('protocol', nodes['protocol/request.proto']['role'])
            self.assertEqual('unsupported', nodes['unknown/data.xyz']['language'])
            report = investigation_hypotheses(graph, ['fe/Main.java', 'be/worker.cpp', 'missing/file.cpp'])
            self.assertEqual(['be', 'fe', 'other', 'protocol'], [h['module_hint'] for h in report['hypotheses']])
            self.assertEqual(['missing/file.cpp'], report['unresolved_anchors'])
            self.assertFalse(report['automatic_mutation_authorized'])
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

    def test_budget_and_unknown_inputs_do_not_manufacture_findings(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, commit, _ = self.fixture(directory)
            graph = repository_structure(repo, commit, max_files=1, max_blob_bytes=1, max_bytes=1)
            self.assertEqual([], graph['references'])
            self.assertEqual(0, graph['budget']['read_bytes'])
            self.assertTrue(any(n['inspection'] == 'deferred_budget' for n in graph['nodes']))
            self.assertEqual([], investigation_hypotheses(graph, ['missing'])['hypotheses'])
            with self.assertRaises(QualificationError):
                repository_structure(repo, 'HEAD')
            with self.assertRaises(QualificationError):
                repository_structure(repo, commit, max_files=999)

    def test_module_round_robin_does_not_only_read_first_module(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, commit, _ = self.fixture(directory)
            first = repository_structure(repo, commit, max_files=2)
            second = repository_structure(repo, commit, max_files=2)
            self.assertEqual(first, second)
            modules = {n['module_hint'] for n in first['nodes'] if n['inspection'] == 'lexical_only'}
            self.assertEqual({'be', 'fe'}, modules)
