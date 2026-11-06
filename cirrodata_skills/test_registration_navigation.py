"""Bounded literal gtest registration anchors, never assertion coverage."""
import re
from .source_clues import TOKENS


def registrations(text):
    raw = re.compile(r'\b(?:u8|u|U|L)?R"([^\s()\\]{0,16})\([\s\S]*?\)\1"')
    code = raw.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), code)
    result = []
    for match in re.finditer(r'\b(TEST|TEST_F|TEST_P|TYPED_TEST|TYPED_TEST_P)\s*\(\s*'
                            r'([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*\)\s*\{', code):
        result.append({'suite': match[2], 'name': match[3], 'macro': match[1],
            'line': text.count('\n', 0, match.start(3)) + 1,
            'byte_offset': len(text[:match.start(3)].encode()),
            'filter_candidate': match[2] + '.' + match[3] if match[1] in ('TEST', 'TEST_F') else None,
            'status': 'lexical_registration_not_runtime_or_assertion_coverage'})
        if len(result) == 8:
            break
    return result
