"""Read/write peers and written C++ dependencies behind an observed switch."""
from collections import defaultdict
from pathlib import PurePosixPath
import re

from .file_roles import is_test_path
from .helper_declarations import CPP_METHOD, CPP_TOKENS
from .test_assertion_links import body_at
from .sql_problem_features import identifier_parts

IMPLEMENTATION = ('.cpp', '.cc')
HEADER = ('.h', '.hpp', '.hh')


# First-pass reads can end mid-token. Keep this lexer local to switch navigation
# so old fragment-session producer bindings and replay behavior stay identical.
NATIVE_TOKENS = re.compile(
    r"(?P<number>\b[0-9][0-9A-Za-z_.]*(?:\x27[0-9A-Za-z_]+)+)|"
    + CPP_TOKENS.pattern.replace(r'/\*[\s\S]*?\*/', r'/\*[\s\S]*?(?:\*/|\Z)')
      .replace(r'//[^\n]*', r'//(?:\\\r?\n|[^\n])*')
    + r'|(?P<unfinished_quote>"(?:\\[\s\S]|[^"\\])*\Z)'
)


def native_code(text):
    return NATIVE_TOKENS.sub(lambda m: m.group() if m.lastgroup == 'number'
                             else re.sub(r'[^\n]', ' ', m.group()), text)


def unambiguous_native_code(text):
    code = native_code(text)
    if re.search(r'(?m)^[ \t]*(?:#|%:)\s*(?:if|ifdef|ifndef|elif|elifdef|elifndef|else|endif)\b', code):
        return ''
    lines, continuation = [], False
    for line in code.splitlines(keepends=True):
        directive = continuation or line.lstrip().startswith('#')
        splice = line.rstrip('\r\n').endswith('\\')
        if splice and not directive:
            return ''
        continuation = directive and splice
        lines.append(re.sub(r'[^\n]', ' ', line) if directive else line)
    return ''.join(lines)


def include_names(text):
    spans = list(NATIVE_TOKENS.finditer(text))
    return {m[2] for m in re.finditer(r'(?m)^[ \t]*(#[ \t]*include)[ \t]+"([^"\n]+)"', text)
            if not any(s.start() <= m.start(1) < s.end() for s in spans)}


def pair(switch_paths, paths):
    candidates = set()
    for seed in switch_paths:
        entry = PurePosixPath(seed)
        stem, _, role = entry.stem.rpartition('_')
        if entry.suffix in IMPLEMENTATION and role in ('reader', 'writer') and '_' in stem:
            peer = 'writer' if role == 'reader' else 'reader'
            other = str(entry.with_name(f'{stem}_{peer}{entry.suffix}'))
            if other in paths:
                candidates.add((seed, other))
    return next(iter(candidates)) if len(candidates) == 1 else ()


def symbols(declarations, path):
    return {r['name'].rsplit('::', 1)[-1] for r in declarations.get(path, [])
            if r['name'].rsplit('::', 1)[-1].isidentifier()}


def proposal(symbols, confidence):
    return {'operation_id': 'observed_switch_native_dependency',
            'operation_tokens': sorted(symbols)[:16], 'retrieval_priority': 0,
            'score': 0, 'confidence': confidence}


def evidence(seed_text, peer_text, parent, paths, declarations):
    """Require written includes and uses before scheduling indexed bodies."""
    seed_code, peer_code = unambiguous_native_code(seed_text), unambiguous_native_code(peer_text)
    if not seed_code.strip() or not peer_code.strip():
        return {}
    seed_includes, peer_includes = include_names(seed_text), include_names(peer_text)
    seed_names = set(re.findall(r'\b[A-Za-z_]\w*\b', seed_code))
    peer_names = set(re.findall(r'\b[A-Za-z_]\w*\b', peer_code))
    by_name = defaultdict(list)
    for path in paths:
        by_name[PurePosixPath(path).name].append(path)

    def resolve(name):
        if '..' in PurePosixPath(name).parts or name.startswith('/') or '\\' in name:
            return None
        local = str(parent / name)
        if local in paths:
            return local
        matching = [p for p in by_name[PurePosixPath(name).name]
                    if p == name or p.endswith('/' + name)]
        return matching[0] if len(matching) == 1 else None

    # A shared written type use anchors a header outside the endpoint package.
    # Require compound names to leave generic support headers to later reads.
    shared = []
    for name in sorted(seed_includes & peer_includes):
        header = resolve(name)
        if not header:
            continue
        entry = PurePosixPath(header)
        parts = identifier_parts(entry.stem)
        if entry.suffix not in HEADER or entry.parent == parent or len(parts) < 2:
            continue
        declared = {s for s in symbols(declarations, header) if parts == identifier_parts(s)}
        if (declared & (seed_names | peer_names)
                and all(any(parts <= identifier_parts(n) for n in names) for names in (seed_names, peer_names))):
            shared.append((header, declared, name))

    # A using-declaration plus a written call can lead to a sibling source
    # implementation of an included header, if the exact definition is indexed.
    imported = {s for s in re.findall(r'(?m)^\s*using\s+(?:\w+::)+(\w+)\s*;', seed_code)
                if re.search(r'\b' + re.escape(s) + r'\s*\(', seed_code)}
    definitions = []
    for name in sorted(seed_includes):
        header = resolve(name)
        if not header or PurePosixPath(header).suffix not in HEADER:
            continue
        for suffix in IMPLEMENTATION:
            target = str(PurePosixPath(header).with_suffix(suffix))
            matched = imported & symbols(declarations, target)
            if matched and target in paths:
                definitions.append((target, matched, name))
    dependencies = {}
    if len(definitions) == 1:
        target, matched, include = definitions[0]
        dependencies[target] = {**proposal(matched, 'written_import_call_and_indexed_definition'),
            'written_include': include}
    if len(shared) == 1:
        header, declared, include = shared[0]
        methods = {s for s in symbols(declarations, header) & (seed_names | peer_names)
                   if re.search(r'(?:->|\.)\s*' + re.escape(s) + r'\s*\(', seed_code + '\n' + peer_code)}
        dependencies[header] = {**proposal(declared | methods, 'shared_written_include_and_symbol_use'),
            'written_include': include, 'assertion_names': sorted(methods)[:8]}
    return dependencies


def companion_test(path, paths):
    """An unambiguous conventional test name is a probe, never admission."""
    stem = PurePosixPath(path).stem
    names = {stem + '_test.cpp', 'test_' + stem + '.cpp'}
    matches = [p for p in paths if PurePosixPath(p).name in names and is_test_path(p)]
    return matches[0] if len(matches) == 1 else None


NATIVE_TYPE = re.compile(
    r'(?m)^[ \t]*(?:(?P<template>template\s*<[^;{}]{0,512}?>)\s*)?'
    r'(?:class|struct)\s+(?P<owner>[A-Za-z_]\w*)\b'
    r'(?P<specialization>\s*<[^;{}]{1,512}?>)?'
    r'\s*(?:final\s*)?(?::[^;{}]{1,512})?\{'
)


def source_method_owners(text, names):
    """Written in-class definitions, including templated owner spellings."""
    code = unambiguous_native_code(text)
    owners = defaultdict(set)
    for declaration in NATIVE_TYPE.finditer(code):
        opening = declaration.end() - 1
        close = body_at(code, opening)
        if close is None:
            continue
        for method in CPP_METHOD.finditer(code, opening + 1, close):
            name = method['name']
            preceding = code[opening + 1:method.start()]
            if name in names and preceding.count('{') == preceding.count('}'):
                templated = bool(declaration['template'] or declaration['specialization'])
                owners[name].add((declaration['owner'], templated))
    return dict(owners)


def references_local(expression, name):
    for match in re.finditer(r'\b' + re.escape(name) + r'\b', expression):
        if not expression[:match.start()].rstrip().endswith(('.', '->', '::')):
            return True
    return False


def native_output_assertions(text, source_owners, source_read):
    """Find a written helper output used by a local TEST assertion.

    Only the simple local out-variable, return, and assertion chain is checked.
    Receiver resolution and defect coverage still require review.
    """
    code = unambiguous_native_code(text)
    local_types = {declaration['owner'] for declaration in NATIVE_TYPE.finditer(code)}
    helpers, definition_counts = {}, {}
    for match in CPP_METHOD.finditer(code):
        helper = match['name']
        definition_counts[helper] = definition_counts.get(helper, 0) + 1
        opening = code.rfind('{', match.start(), match.end())
        end = body_at(code, opening) if opening >= 0 else None
        if end is None:
            continue
        body = code[opening + 1:end]
        call = re.fullmatch(r'\s*[\w:<>]+\s+(\w+)\s*;\s*'
            r'(?P<owner>[A-Za-z_]\w*)(?P<template>\s*<[^;{}()]{1,120}>)?::(?P<name>[A-Za-z_]\w*)'
            r'\(\s*&\w+\s*,\s*&\1\s*\)\s*;\s*return\s+\1\s*;\s*', body)
        if (call and call['owner'] not in local_types
                and (call['owner'], bool(call['template'])) in source_owners.get(call['name'], ())):
            helpers[helper] = (call['name'], call['owner'])
    result = []
    registrations = re.finditer(r'\bTEST\s*\(\s*[A-Za-z_]\w*\s*,\s*[A-Za-z_]\w*\s*\)\s*\{', code)
    for index, registration in enumerate(registrations):
        if index == 32:
            break
        opening = registration.end() - 1
        end = body_at(code, opening) if opening >= 0 else None
        if end is None:
            continue
        for helper, (name, owner) in helpers.items():
            if definition_counts[helper] != 1:
                continue
            # Statement-local assignment and next statement only; no intervening
            # reassignment or additional forwarding steps. Control flow is
            # outside this lexical link.
            pattern = (r'\b(?:auto|std::string)\s+(\w+)\s*=\s*' + re.escape(helper) +
                       r'(?:\s*<[^;{}()]{1,120}>)?\s*\([^;{}]{1,200}\)\s*;\s*'
                       r'(?P<assertion>\b(?:EXPECT|ASSERT)_[A-Z_]+\s*\((?P<expression>[^;{}]{1,256})\);)')
            body = code[opening + 1:end]
            # Save one actual assertion anchor for each registered body.
            assertion = next((match for match in re.finditer(pattern, body)
                              if references_local(match['expression'], match[1])), None)
            if assertion:
                line = text.count('\n', 0, opening + 1 + assertion.start('assertion')) + 1
                result.append({'kind': 'native_local_output_assertion', 'term': name, 'line': line,
                    'source_owner': owner, 'status': 'static_assertion_link', 'support': [source_read],
                    'runtime_dispatch': 'not_verified', 'defect_coverage': 'unreviewed',
                    'required_test_authority': False})
            if len(result) == 4:
                return result
    return result
