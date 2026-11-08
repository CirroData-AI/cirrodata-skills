import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_repo_index import write_jsonl
from scripts.build_repo_index import build_index
from cirrodata_skills.index_binding import IndexBindingError, sha256
from cirrodata_skills.relation_index import query_relations
from tests import test_localization_investigation as fixtures


class CompactIndexRecordsTest(unittest.TestCase):
    def test_compaction_preserves_every_record_and_unicode_without_raising_limits(self):
        values = [{'kind': 'type', 'name': '测试类型', 'nested': {'items': [1, 2], 'resolved': False}},
                  {'path': 'src/a.java', 'empty': None}]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'records.jsonl'
            write_jsonl(path, values)
            lines = path.read_text().splitlines()
            self.assertEqual(values, [json.loads(line) for line in lines])
            self.assertEqual([json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(',', ':')) for r in values], lines)
            previous_size = sum(len((json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n').encode()) for r in values)
            self.assertLess(path.stat().st_size, previous_size)

    def test_validly_bound_oversized_relation_index_still_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'widget_fn')
            index = root / 'index'
            build_index(repo, index, 512, False, [], True)
            path = index / 'relations.jsonl'
            with path.open('wb') as handle:
                handle.truncate(32 * 1024 * 1024 + 1)
            summary = json.loads((index / 'summary.json').read_text())
            binding = summary['repository_binding']
            binding['index_files_sha256']['relations.jsonl'] = sha256(path)
            (index / 'summary.json').write_text(json.dumps(summary))
            with self.assertRaisesRegex(IndexBindingError, 'RELATION_INDEX_BUDGET'):
                query_relations(repo, index, binding['head_sha'], ['widget_fn'])
