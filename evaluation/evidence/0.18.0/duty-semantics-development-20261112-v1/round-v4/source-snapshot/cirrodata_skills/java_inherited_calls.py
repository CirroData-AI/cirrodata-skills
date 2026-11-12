"""Written unresolved this/bare calls in read bodies, not inherited dispatch."""
import re

from .java_call_arity import argument_count


CONTROL = {'if', 'for', 'while', 'switch', 'catch', 'synchronized', 'return',
           'throw', 'new', 'assert', 'this', 'super', 'try', 'do'}


def inherited_call_candidates(layout, owner, bodies, local_names, *, limit=8):
    """Only inspected bodies and declared parents may seed these questions.

    A bare name can also be statically imported. Such names remain unknown,
    rather than being silently attributed to a parent. Nested class bodies are
    excluded; lambdas/method references retain an explicit execution limit.
    """
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('inherited calls require a 1..8 limit')
    code, text = layout['code'], layout['text']
    imports = set(re.findall(r'\bimport\s+static\s+[\w.]+\.(\w+|\*)\s*;', code))
    rows, gaps = [], []
    for method in bodies:
        start, end = method['opening'] + 1, method['end']
        body = code[start:end]
        nested = [(match.start(), layout['ends'].get(start + match.end() - 1, end) - start)
                  for match in re.finditer(r'\b(?:class|interface|enum|record)\s+\w+[^;{}]*\{|'
                                           r'\bnew\s+[\w.<>?, ]+\([^;{}]*\)\s*\{', body)]
        for call in re.finditer(r'(?<![\w.$])(?:(this)\s*\.\s*)?(\w+)\s*\(', body):
            name, offset = call[2], start + call.start(2)
            if (name in CONTROL or name in local_names or any(a <= call.start() < b for a, b in nested)
                    or re.search(r'\bnew\s*$', body[:call.start()])):
                continue
            if not call[1] and (name in imports or '*' in imports):
                gaps.append('bare_call_static_import_ambiguous:' + name)
                continue
            rows.append({'member': name, 'source_method': method['symbol'],
                         'line': text.count('\n', 0, offset) + 1,
                         'written_argument_count': argument_count(text, start + call.end() - 1),
                         'receiver': 'explicit_this' if call[1] else 'unqualified',
                         'binding': 'written_call_missing_local_declaration_not_parent_resolution',
                         'execution_verified': False, 'necessary_companion': False})
    if len(rows) > limit:
        gaps.append('inherited_call_candidate_limit')
    return rows[:limit], sorted(set(gaps))
