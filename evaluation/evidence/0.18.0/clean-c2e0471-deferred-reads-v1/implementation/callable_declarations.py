"""Lexical SQL-name declarations, not function registration or dispatch proof."""
import re

from .source_clues import TOKENS


def declaration_pattern(name):
    literal = '"' + re.escape(name) + '"'
    return (r'\b(constexpr|const)\b[^;{}]{0,160}=[ \t]*' + literal
            + r'|\breturn[ \t]+' + literal + r'|@\w+\([ \t]*' + literal)


def declaration_lookup_pattern(name):
    """Portable Git POSIX ERE; macOS Git does not implement Python's \\b."""
    literal = '"' + re.escape(name) + '"'
    return (r'(^|[^A-Za-z0-9_])(constexpr|const)[^A-Za-z0-9_][^;{}]{0,160}=[[:blank:]]*' + literal
            + r'|(^|[^A-Za-z0-9_])return[[:blank:]]+' + literal
            + r'|@[A-Za-z0-9_]+\([[:blank:]]*' + literal)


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
