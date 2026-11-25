import tempfile
import unittest
from pathlib import Path

from cirrodata_skills.file_roles import file_role, is_test_path
from cirrodata_skills.localization_investigation import is_test, investigate_run
from cirrodata_skills.business_navigation import test_path
from scripts.build_repo_index import is_test_file
from evaluation.investigation_scoring import score_separated


class FileRolesTest(unittest.TestCase):
    def test_discovery_consumers_share_roles_without_extension_or_substring_false_positives(self):
        roles = {'pytest/sys/check.py': 'test', 'qa/FooTest.java': 'test',
                 'be/test/util.h': 'test', 'qa/test_value.py': 'test',
                 'regression-test/suites/math/value.groovy': 'test',
                 'regression-test/data/math/value.out': 'test_golden',
                 'regression-test/framework/src/Suite.groovy': 'test_framework',
                 'regression-test/java-udf-src/src/main/java/demo/MySum.java': 'test_framework',
                 'regression-test/plugins/fixture.cpp': 'test_framework',
                 'regression-test/tools/generate.py': 'test_framework',
                 'engine/java-udf-src/src/main/java/demo/MySum.java': 'source',
                 'src/regression-test/Fixture.java': 'source',
                 'pytest/lib/client.py': 'test_framework',
                 'src/latest/Value.java': 'source', 'tools/migrate.sql': 'source',
                 'src/pipeline.groovy': 'source', 'src/Contest.java': 'source'}
        for path, role in roles.items():
            with self.subTest(path=path):
                self.assertEqual(role, file_role(path))
                for classifier in (is_test, test_path, is_test_file, is_test_path):
                    self.assertEqual(role != 'source', classifier(path))

    def test_assertion_outside_test_directory_is_not_a_production_responsibility(self):
        from tests.test_localization_investigation import LocalizationInvestigationTest
        with tempfile.TemporaryDirectory() as tmp:
            workspace, _ = LocalizationInvestigationTest().fixture(Path(tmp), 'decimal_shift(0)', {
                'qa/FooTest.java': 'assertEquals(0, decimal_shift(0));\n'})
            report = investigate_run(workspace, 'test-run')
            row = next(r for r in report['files'] if r['path'] == 'qa/FooTest.java')
            self.assertEqual('test', row['kind'])
            self.assertFalse(report['required_tests'])
            label = {'source_blobs': {}, 'responsibility_groups': [{'required_files': ['src/Decimal.cpp'],
                     'required_companions': ['qa/FooTest.java']}], 'unrelated_paths': []}
            arm = {'context': report['files'], 'test_evidence': []}
            with self.assertRaises(ValueError):
                score_separated(label, arm, 5)  # Legacy interpretation remains frozen.
            scored = score_separated(label, arm, 5, role_classifier=is_test_path)
            self.assertTrue(scored['complete_responsibility_hit'])
            self.assertFalse(scored['required_test_authority'])
