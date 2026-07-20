from __future__ import annotations

import unittest

from scripts import build_repo_index


class BuildRepoIndexIdentifierTest(unittest.TestCase):
    def test_extracts_compound_calls_from_embedded_sql(self) -> None:
        source = '''
            testFoldConst("select split_by_string('', ',')")
            FunctionSplitByString(value);
        '''

        identifiers = build_repo_index.extract_callable_identifiers(source)

        self.assertIn("test_fold_const", identifiers)
        self.assertIn("split_by_string", identifiers)
        self.assertIn("function_split_by_string", identifiers)


if __name__ == "__main__":
    unittest.main()
