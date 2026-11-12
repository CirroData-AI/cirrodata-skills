import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cirrodata_skills.index_binding import IndexBindingError
from cirrodata_skills.relation_index import read_relation_records


class RelationReadBoundsTest(unittest.TestCase):
    def test_stream_preserves_records_and_unicode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'relations.jsonl'
            rows = [{'kind': 'type', 'key': '类型'}, {'kind': 'inheritance', 'targets': []}]
            path.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n')
            self.assertEqual(rows, read_relation_records(path))

    def test_total_file_budget_rejects_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'relations.jsonl'
            path.write_bytes(b'not-json')
            with patch('cirrodata_skills.relation_index.RELATION_BYTE_LIMIT', 1):
                with self.assertRaisesRegex(IndexBindingError, 'RELATION_INDEX_BUDGET'):
                    read_relation_records(path)

    def test_single_line_and_record_count_budgets_remain_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'relations.jsonl'
            path.write_bytes(b'{"key":"long"}\n')
            with patch('cirrodata_skills.relation_index.RELATION_LINE_LIMIT', 4):
                with self.assertRaisesRegex(IndexBindingError, 'RELATION_INDEX_BUDGET'):
                    read_relation_records(path)
            path.write_bytes(b'{}\n{}\n')
            with patch('cirrodata_skills.relation_index.RELATION_RECORD_LIMIT', 1):
                with self.assertRaisesRegex(IndexBindingError, 'RELATION_INDEX_BUDGET'):
                    read_relation_records(path)

    def test_non_object_cannot_be_treated_as_an_anchor(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'relations.jsonl'
            path.write_bytes(b'[]\n')
            with self.assertRaisesRegex(IndexBindingError, 'RELATION_INDEX_FORMAT'):
                read_relation_records(path)
