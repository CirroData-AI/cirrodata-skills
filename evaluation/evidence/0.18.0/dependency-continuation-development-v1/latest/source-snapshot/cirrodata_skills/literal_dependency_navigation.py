"""Bounded literal build/test/protocol references, not compiler or RPC resolution."""
from __future__ import annotations

from pathlib import PurePosixPath
import posixpath
import re

from .source_clues import TOKENS


def protocol_code(path: str, text: str) -> str:
    tokens = re.compile(TOKENS.pattern + r'|#[^\n]*') if path.endswith('.thrift') else TOKENS
    return tokens.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)


def relative_file(source: str, literal: str) -> str | None:
    """Resolve only an explicit local path, never guess include/search roots."""
    if (not literal or literal.startswith('/') or '\\' in literal
            or any(char in literal for char in '$;{}*?<>')):
        return None
    result = posixpath.normpath(posixpath.join(posixpath.dirname(source), literal))
    return result if result != '..' and not result.startswith('../') else None


def protocol_declarations(path: str, text: str) -> list[dict]:
    """Name explicit declaration scopes; never infer generated-language names."""
    code = protocol_code(path, text)
    package = re.search(r'\bpackage\s+([\w.]+)\s*;', code) if path.endswith('.proto') else None
    prefix = package[1] if package else ''
    stack, ends = [], {}
    for offset, char in enumerate(code):
        if char == '{':
            stack.append(offset)
        elif char == '}' and stack:
            ends[stack.pop()] = offset
    scopes, declarations = [], []
    for match in re.finditer(r'\b(message|struct|service|enum|union|exception)\s+(\w+)\s*\{', code):
        scopes = [scope for scope in scopes if scope[0] > match.start()]
        # An incomplete outer scope cannot support a reliable qualified name.
        if match.end()-1 not in ends:
            continue
        names = [scope[1] for scope in scopes] + [match[2]]
        qualified = '.'.join(([prefix] if prefix else []) + names)
        declarations.append({'kind':'protocol_declaration', 'key':match[2],
            'symbol':match[2], 'offset':match.start(), 'qualified_name':qualified,
            'protocol_package':prefix, 'protocol_scope':'.'.join(names[:-1])})
        scopes.append((ends[match.end()-1], match[2]))
    return declarations


def dependency_anchors(path: str, text: str) -> list[dict]:
    records = []

    def emit(kind, key, symbol, offset, **extra):
        records.append({'kind':kind, 'key':key, 'symbol':symbol, 'offset':offset, **extra})

    if path.endswith(('.cpp', '.cc', '.h', '.hpp')):
        # Strings must remain literal, comments must not manufacture directives.
        raw_strings = re.compile(r'\b(?:u8|u|U|L)?R"([^\s()\\]{0,16})\([\s\S]*?\)\1"')
        preprocessed = raw_strings.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
        code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                          if m.lastgroup == 'comment' else m.group(), preprocessed)
        visible = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), preprocessed)
        is_test = bool({'test', 'tests'} & set(PurePosixPath(path).parts)) or '_test.' in path
        for match in re.finditer(r'(?m)^[ \t]*#\s*include\s*"([^"\n]+)"', code):
            directive = code.index('#', match.start(), match.end())
            if visible[directive] != '#':
                continue
            stem = PurePosixPath(match[1]).stem
            if stem.isidentifier():
                emit('test_include' if is_test else 'source_include', stem, stem, match.start(),
                     literal_path=match[1], link_basis='literal_local_include_only')

    if path.endswith('.cmake') or PurePosixPath(path).name == 'CMakeLists.txt':
        tokens_pattern = re.compile(r'#\[(?P<comment_eq>=*)\[[\s\S]*?\](?P=comment_eq)\]'
                                    r'|#[^\n]*|"(?:\\.|[^"\\])*"'
                                    r'|\[(?P<string_eq>=*)\[[\s\S]*?\](?P=string_eq)\]')
        code = tokens_pattern.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                  if m.group().startswith(('#','[')) else m.group(), text)
        commands = tokens_pattern.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
        for match in re.finditer(r'\b(add_library|add_executable|target_sources|target_link_libraries|add_test)'
                                 r'\s*\(([^()]{1,8192})\)', commands, re.I):
            arguments = code[match.start(2):match.end(2)]
            tokens = list(re.finditer(r'"[^"\n]*"|[^\s]+', arguments))
            if not tokens:
                continue
            target = tokens[0].group().strip('"')
            command = match[1].lower()
            if command == 'add_test':
                values = [token.group().strip('"') for token in tokens]
                if values[0].upper() == 'NAME':
                    if len(values)<4 or values[2].upper()!='COMMAND':
                        emit('build_mapping_gap', 'add_test', 'add_test', match.start(),
                             reason='nonliteral_test_command', link_basis='unresolved_build_expression')
                        continue
                    target, executable = values[1], values[3]
                elif len(values)>=2:
                    target, executable = values[:2]
                else:
                    continue
                if target.isidentifier() and executable.isidentifier():
                    emit('build_test_reference', target, target, match.start(), target_key=executable,
                         link_basis='literal_same_file_test_target_not_test_coverage')
                else:
                    emit('build_mapping_gap', 'add_test', 'add_test', match.start(),
                         reason='nonliteral_or_external_test_command', link_basis='unresolved_build_expression')
                continue
            if not target.isidentifier():
                continue
            if command in ('add_library','add_executable'):
                emit('build_target_declaration', target, target, match.start(),
                     link_basis='literal_build_target_not_evaluated_configuration')
            if command == 'target_link_libraries':
                for token in tokens[1:]:
                    value = token.group().strip('"')
                    if value in ('PUBLIC','PRIVATE','INTERFACE','debug','optimized','general'):
                        continue
                    if value.isidentifier():
                        emit('build_target_reference', target, target, match.start(), target_key=value,
                             link_basis='literal_same_file_link_target_not_runtime_dispatch')
                    else:
                        emit('build_mapping_gap', target, target, match.start(),
                             reason='nonliteral_or_external_link_target', link_basis='unresolved_build_expression')
                continue
            # Variables/generators remain gaps, even when literal neighbors exist.
            for token in tokens[1:]:
                value = token.group().strip('"')
                if any(char in value for char in '$;{}*?<>'):
                    emit('build_mapping_gap', target, target, match.start(),
                         reason='nonliteral_build_source', link_basis='unresolved_build_expression')
                elif PurePosixPath(value).suffix in ('.cpp','.cc','.c','.h','.hpp','.java','.proto','.thrift'):
                    emit('build_file_reference', target, target, match.start(),
                         literal_path=value, link_basis='literal_target_source_not_build_evaluation')

    if path.endswith(('.proto', '.thrift')):
        code = protocol_code(path, text)
        # Keep literal import text, but mask comments and ignore text in strings.
        tokens_pattern = re.compile(TOKENS.pattern + r'|#[^\n]*') if path.endswith('.thrift') else TOKENS
        imports = tokens_pattern.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                    if m.lastgroup == 'comment' or m.group().startswith('#') else m.group(), text)
        pattern = (r'(?m)^[ \t]*import\s+(?:(?:public|weak)\s+)?"([^"\n]+)"\s*;'
                   if path.endswith('.proto') else r'(?m)^[ \t]*include\s+"([^"\n]+)"')
        for match in re.finditer(pattern, imports):
            if not code[match.start():match.end()].strip():
                continue
            alias = PurePosixPath(match[1]).stem
            if alias.isidentifier():
                emit('protocol_import', alias, alias, match.start(), literal_path=match[1],
                     link_basis='literal_local_import_navigation_no_include_root_guess')
        records.extend(protocol_declarations(path, text))
        stack, ends = [], {}
        for offset, char in enumerate(code):
            if char == '{':
                stack.append(offset)
            elif char == '}' and stack:
                ends[stack.pop()] = offset
        for service in re.finditer(r'\bservice\s+(\w+)\s*\{', code):
            opening = service.end()-1
            if opening not in ends:
                emit('protocol_mapping_gap', service[1], service[1], service.start(),
                     reason='incomplete_service_body')
                continue
            start, end = opening+1, ends[opening]
            body = code[start:end]
            if path.endswith('.proto'):
                for rpc in re.finditer(r'\brpc\s+(\w+)\s*\(\s*(?:stream\s+)?([\w.]+)\s*\)'
                                       r'\s*returns\s*\(\s*(?:stream\s+)?([\w.]+)\s*\)', body):
                    for role, name in (('request',rpc[2]), ('response',rpc[3])):
                        emit('protocol_type_reference', rpc[1], rpc[1], start+rpc.start(),
                             referenced_type=name, signature_role=role,
                             link_basis='literal_rpc_signature_explicit_local_imports_only')
            else:
                if re.search(r'(?m)^[^\n;{}]*[<>][^\n;{}]*\(', body):
                    emit('protocol_mapping_gap', service[1], service[1], service.start(),
                         reason='generic_signature_not_resolved')
                for method in re.finditer(r'(?m)^\s*([\w.]+)\s+(\w+)\s*\(([^()<>]{0,2048})\)', body):
                    names = [('response',method[1])]
                    names.extend(('request',argument[1]) for argument in re.finditer(
                        r'\b\d+\s*:\s*(?:required\s+|optional\s+)?([\w.]+)\s+\w+', method[3]))
                    for role, name in names:
                        if name not in ('void','bool','byte','i16','i32','i64','double','string','binary'):
                            emit('protocol_type_reference', method[2], method[2], start+method.start(),
                                 referenced_type=name, signature_role=role,
                                 link_basis='literal_rpc_signature_explicit_local_imports_only')
    return records


def resolve_dependency(record: dict, records_by_path: dict, indexed_files: dict) -> list[dict] | None:
    """None means another resolver owns this record; [] means unresolved here."""
    if record['kind'] in ('source_include', 'test_include', 'build_file_reference', 'protocol_import'):
        path = relative_file(record['path'], record['literal_path'])
        if path is None or path not in indexed_files:
            return []
        stem = PurePosixPath(path).stem
        return [{'path':path, 'blob_id':indexed_files[path], 'line':1, 'byte_offset':0,
                 'kind':'literal_file_target', 'symbol':stem if stem.isidentifier() else ''}]
    if record['kind'] in ('build_target_reference','build_test_reference'):
        # A target in another directory requires CMake configuration context.
        return [other for other in records_by_path.get(record['path'], [])
                if other['kind']=='build_target_declaration' and other['symbol']==record['target_key']]
    if record['kind'] == 'protocol_type_reference':
        name = record['referenced_type']
        local = records_by_path.get(record['path'], [])
        imports = [(other, relative_file(record['path'],other['literal_path'])) for other in local
                   if other['kind']=='protocol_import']
        # Only explicitly imported, same-language, source-local files. No
        # basename search, public-import closure, include-root or codegen guess.
        imports = [(other,path) for other,path in imports if path in indexed_files
                   and PurePosixPath(path).suffix==PurePosixPath(record['path']).suffix]
        if record['path'].endswith('.thrift'):
            if '.' not in name:
                return [other for other in local if other['kind']=='protocol_declaration'
                        and not other.get('protocol_scope') and other['symbol']==name]
            alias, _, symbol = name.partition('.')
            return [declaration for imported,path in imports if imported['symbol']==alias
                    for declaration in records_by_path.get(path,[]) if declaration['kind']=='protocol_declaration'
                    and not declaration.get('protocol_scope') and declaration['symbol']==symbol]
        package = next((other.get('protocol_package','') for other in local
                        if other['kind']=='protocol_declaration'), '')
        names = {name.lstrip('.')}
        if not name.startswith('.') and package:
            names.add(package+'.'+name)
        visible = [record['path']] + [path for _,path in imports]
        return [other for path in dict.fromkeys(visible) for other in records_by_path.get(path,[])
                if other['kind']=='protocol_declaration' and other.get('qualified_name',other['symbol']) in names]
    return None
