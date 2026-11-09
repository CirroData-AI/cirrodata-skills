"""Bounded lexical helper declarations for index navigation, never coverage."""
import re

from .sql_assertion_evidence import TOKENS as GROOVY_TOKENS

CPP_EXTENSIONS = {'.cpp', '.cc', '.c', '.cxx', '.h', '.hpp', '.hh'}
CPP_TOKENS = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|'
    r'(?P<raw>(?:u8|u|U|L)?R"(?P<delimiter>[^ ()\\\t\r\n]{0,16})\([\s\S]*?\)(?P=delimiter)")|'
    r'(?P<unfinished_raw>(?:u8|u|U|L)?R"[^ ()\\\t\r\n]{0,16}\([\s\S]*\Z)|'
    r'(?P<string>"(?:\\[\s\S]|[^"\\])*"|\x27(?:\\[\s\S]|[^\x27\\])*\x27)')
TYPE = r'[A-Za-z_][\w.:]*(?:<[^\n;{}()]{1,256}>)?(?:[\[\]*&]+)?'
GROOVY_METHOD = re.compile(
    r'(?m)^[ \t]*(?:(?:public|private|protected|static|final|synchronized|abstract)\s+)*'
    + TYPE + r'[ \t]+(?P<name>[A-Za-z_]\w*)\s*\([^;{}]{0,1024}\)\s*'
    r'(?:throws\s+[\w., \t]{1,256})?\s*\{')
GROOVY_CLOSURE = re.compile(
    r'(?m)^[ \t]*(?:def|' + TYPE + r')[ \t]+(?P<name>[A-Za-z_]\w*)[ \t]*=[ \t]*\{'
    r'[^;{}()]{0,256}?->')
CPP_METHOD = re.compile(
    r'(?m)^[ \t]*(?:(?:static|inline|constexpr|virtual|explicit|friend)\s+)*'
    + TYPE + r'[ \t]+(?P<name>(?:[A-Za-z_]\w*::)*[A-Za-z_]\w*)\s*'
    r'\([^;{}]{0,1024}\)\s*(?:(?:const|noexcept|override|final)\s*)*\{')
RESERVED = {'return', 'throw', 'new', 'if', 'else', 'for', 'while', 'switch', 'catch', 'case', 'assert', 'class', 'interface'}


def masked_code(text, extension):
    tokens = GROOVY_TOKENS if extension == '.groovy' else CPP_TOKENS
    code = tokens.sub(lambda m: m.group() if m.lastgroup == 'qt' else re.sub(r'[^\n]', ' ', m.group()), text)
    if extension in CPP_EXTENSIONS:
        lines, continuation = [], False
        for line in code.splitlines(keepends=True):
            directive = continuation or line.lstrip().startswith('#')
            continuation = directive and line.rstrip('\r\n').rstrip().endswith('\\')
            lines.append(re.sub(r'[^\n]', ' ', line) if directive else line)
        code = ''.join(lines)
    return code


def declarations(text, extension, *, limit=200):
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError('helper declarations require a 1..200 record limit')
    if extension != '.groovy' and extension not in CPP_EXTENSIONS:
        return []
    code = masked_code(text, extension)
    patterns = (GROOVY_METHOD, GROOVY_CLOSURE) if extension == '.groovy' else (CPP_METHOD,)
    rows, seen = [], set()
    for pattern in patterns:
        for match in pattern.finditer(code):
            header = code[match.start():match.end()]
            if (match['name'].rsplit('::', 1)[-1] in RESERVED or header.lstrip().split()[0] in RESERVED
                    or extension in CPP_EXTENSIONS and '\n' not in header.rstrip()):
                continue
            line = code.count('\n', 0, match.start('name')) + 1
            key = (match['name'], line)
            if key in seen:
                continue
            seen.add(key)
            rows.append({'name': match['name'], 'kind': 'method' if extension == '.groovy' else 'function',
                'line': line, 'line_end': code.count('\n', 0, match.end() - 1) + 1,
                'signature': ' '.join(header.split())[:300]})
    return sorted(rows, key=lambda row: (row['line'], row['name']))[:limit]
