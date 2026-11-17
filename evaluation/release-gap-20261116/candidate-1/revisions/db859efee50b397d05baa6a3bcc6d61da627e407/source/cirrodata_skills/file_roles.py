"""Versioned path roles for discovery; never test coverage or edit authority."""
from pathlib import PurePosixPath
import re

ROLE_POLICY = 'repository-file-roles/v2'


def file_role(path: str) -> str:
    parts = PurePosixPath(path).parts
    lower = tuple(part.lower() for part in parts)
    name = parts[-1] if parts else ''
    if lower[:2] == ('regression-test', 'framework') or lower[:2] == ('pytest', 'lib'):
        return 'test_framework'
    if lower[:2] == ('regression-test', 'data'):
        return 'test_golden'
    if lower[:1] == ('regression-test',) and lower[:2] != ('regression-test', 'suites'):
        return 'test_framework'
    in_tests = bool({'test', 'tests', 'pytest'} & set(lower)) or lower[:2] == ('regression-test', 'suites')
    named_test = bool(re.search(r'(^|[_-])test([_.-]|$)', name, re.I)
                      or re.search(r'Test\.(java|cpp|cc|py)$', name))
    if in_tests or named_test:
        return 'test_golden' if name.endswith('.out') else 'test'
    return 'source'


def is_test_path(path: str) -> bool:
    """Compatibility projection: support artifacts must never rank as production."""
    return file_role(path) != 'source'
