"""Explicit Git submodule boundaries, never silently inferred dependency source."""
from pathlib import PurePosixPath
import re


def describe_gitlinks(tree: bytes, *, max_entries: int = 16) -> dict:
    if type(max_entries) is not int or not 1 <= max_entries <= 32:
        raise ValueError('dependency metadata requires a 1..32 entry bound')
    if len(tree) > 16 * 1024 * 1024:
        raise ValueError('dependency tree metadata exceeds 16 MiB')
    rows = []
    for record in tree.split(b'\0'):
        if not record:
            continue
        metadata, separator, raw_path = record.partition(b'\t')
        fields = metadata.split()
        if not separator or len(fields) != 3:
            raise ValueError('invalid Git tree metadata')
        if fields[0] != b'160000':
            continue
        path = raw_path.decode('utf-8')
        pure = PurePosixPath(path)
        if (fields[1] != b'commit' or not re.fullmatch(rb'[a-f0-9]{40}', fields[2])
                or pure.is_absolute() or '..' in pure.parts or '\\' in path or str(pure) != path):
            raise ValueError('invalid submodule commit/path boundary')
        rows.append({'path': path, 'commit': fields[2].decode(),
            'source_status': 'gitlink_only_not_present_in_superproject_tree',
            'dependency_source_read': False, 'relevance': 'not_evaluated',
            'ownership': 'not_evaluated', 'automatic_fetch': False, 'editable': False})
    if len({row['path'] for row in rows}) != len(rows):
        raise ValueError('duplicate submodule boundary')
    rows.sort(key=lambda row: row['path'])
    return {'format': 'gitlink-boundaries/v1', 'entries': rows[:max_entries],
        'total_gitlinks': len(rows), 'truncated': len(rows) > max_entries,
        'metadata_bytes_read': len(tree), 'metadata_commands': 1,
        'dependency_blob_read_bytes': 0, 'automatic_fetch_authorized': False,
        'inspection_limit': 'Gitlink names and commits are not dependency implementation or runtime evidence'}
