"""Lexical SQL-name declarations, not function registration or dispatch proof."""
import re

from .source_clues import TOKENS


EXEC_FUNCTION = r'@([A-Za-z_][A-Za-z0-9_]*\.)*ExecFunction'
JAVA_TOKENS = re.compile(r'(?P<text_block>"""(?:\\[\s\S]|(?!""")[^\\])*(?:"""|\Z))|' + TOKENS.pattern)
EXECUTABLE_METHOD = re.compile(
    rf'(?m)^[ \t]*(?P<annotation>{EXEC_FUNCTION})[ \t]*\(\s*name\s*=\s*'
    r'"(?P<name>[A-Za-z][A-Za-z0-9_]{0,79})"\s*\)'
)
METHOD_AFTER_ANNOTATION = re.compile(
    r'\s*(?:public\s+static|static\s+public)\s+(?:final\s+)?'
    r'[\w.$<>?,\[\] \t]+\s+(?P<symbol>[A-Za-z_][A-Za-z0-9_]*)\s*'
    r'\([^;{}]{0,400}\)\s*(?:throws\s+[\w.$, \t]+)?\s*\{'
)


def declaration_pattern(name):
    literal = '"' + re.escape(name) + '"'
    return (r'\b(constexpr|const)\b[^;{}]{0,160}=[ \t]*' + literal
            + r'|\breturn[ \t]+' + literal + r'|@\w+\([ \t]*' + literal)


def declaration_lookup_pattern(name, *, executable_annotations=False):
    """Portable Git POSIX ERE; macOS Git does not implement Python's \\b."""
    literal = '"' + re.escape(name) + '"'
    pattern = (r'(^|[^A-Za-z0-9_])(constexpr|const)[^A-Za-z0-9_][^;{}]{0,160}=[[:blank:]]*' + literal
            + r'|(^|[^A-Za-z0-9_])return[[:blank:]]+' + literal
            + r'|@[A-Za-z0-9_]+\([[:blank:]]*' + literal)
    if executable_annotations:
        pattern += (rf'|^[[:blank:]]*{EXEC_FUNCTION}[[:blank:]]*\('
                    rf'[[:blank:]]*name[[:blank:]]*=[[:blank:]]*{literal}[[:blank:]]*\)')
    return pattern


def executable_method_declarations(text, names):
    """Bind a written SQL name to the immediately following Java method declaration."""
    names = {name.lower() for name in names}
    code = JAVA_TOKENS.sub(lambda match: re.sub(r'[^\n]', ' ', match.group()), text)
    methods = []
    for annotation in EXECUTABLE_METHOD.finditer(text):
        name = annotation['name'].lower()
        if name not in names or code[annotation.start('annotation')] != '@':
            continue
        method = METHOD_AFTER_ANNOTATION.match(code, annotation.end(), annotation.end() + 1024)
        if method:
            methods.append({'name': name, 'symbol': method['symbol'],
                            'line': text.count('\n', 0, method.start('symbol')) + 1})
    return methods[:16]


def declaration_symbols(text, names):
    """Only a written constant/return/annotation string inside a declaration.

    Comments are masked. Identifiers are retrieved for source inspection, never
    asserted as the callable implementation or as necessary companions.
    """
    comments_masked = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                if m.lastgroup == 'comment' else m.group(), text)
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
    result = []
    for name in names:
        for match in re.finditer(declaration_pattern(name), comments_masked, re.I):
            # A pattern embedded in a larger string is not a declaration.
            if not code[match.start():match.start() + 1].strip():
                continue
            before = code[:match.start()]
            declarations = list(re.finditer(r'\b(?:class|struct)\s+(\w+)\b[^;{}]{0,512}\{', before))
            if declarations:
                declaration = declarations[-1]
                scope = before[declaration.end():]
                if scope.count('{') >= scope.count('}'):
                    result.append(declaration[1])
            # Return-name methods and annotations can supply a local method
            # identifier without guessing a project-specific registration API.
            methods = list(re.finditer(r'\b(\w+)\s*\([^;{}]{0,400}\)\s*'
                                      r'(?:(?:const|override|final)\s*)*\{', before))
            if methods:
                method = methods[-1]
                scope = before[method.end():]
                if scope.count('{') >= scope.count('}'):
                    result.append(method[1])
    return sorted(set(result))[:16]
