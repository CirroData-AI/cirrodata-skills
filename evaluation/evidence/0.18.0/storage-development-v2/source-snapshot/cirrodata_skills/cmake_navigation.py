"""Bounded CMake source-list provenance, not a CMake/configuration evaluator."""
from __future__ import annotations

import fnmatch
from pathlib import PurePosixPath
import posixpath
import re

TOKENS=re.compile(r'#\[(?P<comment_eq>=*)\[[\s\S]*?\](?P=comment_eq)\]|#[^\n]*'
                  r'|"(?:\\.|[^"\\])*"|\[(?P<string_eq>=*)\[[\s\S]*?\](?P=string_eq)\]')
SOURCE_SUFFIXES=('.cpp','.cc','.c','.h','.hpp','.java','.proto','.thrift')
GLOB_PATTERN_LIMIT=64
GLOB_FILE_LIMIT=256


def command_spans(code):
    """Balanced command parentheses in already-masked text, no evaluation."""
    cursor=0
    for match in re.finditer(r'\b([A-Za-z_]\w*)\s*\(',code):
        if match.start()<cursor:continue
        opening=match.end()-1;depth=1;end=opening+1
        while end<len(code) and depth:
            depth+=(code[end]=='(')-(code[end]==')');end+=1
        if depth:break
        cursor=end
        yield match[1].lower(),match.start(),opening+1,end-1


def cmake_anchors(path,text):
    code=TOKENS.sub(lambda m:re.sub(r'[^\n]',' ',m.group())
                    if m.group().startswith(('#','[')) else m.group(),text)
    commands=TOKENS.sub(lambda m:re.sub(r'[^\n]',' ',m.group()),text)
    records=[];conditions=[];opaque=[]

    def emit(kind,key,offset,**extra):
        records.append({'kind':kind,'key':key,'symbol':key,'offset':offset,
            'build_conditions':list(conditions),
            'configuration_status':'not_evaluated','link_basis':'explicit_cmake_provenance_not_configured_membership',**extra})

    def gap(target,offset,reason):
        emit('build_mapping_gap',target if target.isidentifier() else 'cmake_target',offset,reason=reason)

    def values(owner,values,offset,*,kind='build_file_reference',recursive=False):
        for value in values:
            if value in ('STATIC','SHARED','MODULE','OBJECT','INTERFACE','IMPORTED','GLOBAL','EXCLUDE_FROM_ALL',
                         'PUBLIC','PRIVATE','ALIAS','CONFIGURE_DEPENDS'):
                continue
            variable=re.fullmatch(r'\$\{(\w+)\}',value)
            if variable:
                emit('build_variable_reference',owner,offset,target_variable=variable[1],
                     reference_role=('source_exclusion' if kind=='build_source_exclusion' else
                                     'link_targets' if kind=='build_target_reference' else 'source_values'))
                continue
            if kind=='build_target_reference':
                if value.isidentifier():emit(kind,owner,offset,target_key=value)
                else:gap(owner,offset,'nonliteral_or_external_link_target')
                continue
            # Only this built-in has an exact meaning without project/toolchain input.
            value=re.sub(r'^\$\{CMAKE_CURRENT_SOURCE_DIR\}/','',value)
            if any(char in value for char in '$;{}<>\\') or value.startswith('/'):
                gap(owner,offset,'nonliteral_build_expression');continue
            if '*' in value or '?' in value or '[' in value:
                if kind=='build_source_pattern':
                    emit(kind,owner,offset,literal_path=value,recursive=recursive)
                else:gap(owner,offset,'pattern_outside_explicit_glob')
            elif PurePosixPath(value).suffix in SOURCE_SUFFIXES:
                emit('build_variable_file_reference' if kind=='build_source_pattern' else kind,
                     owner,offset,literal_path=value)

    for command,offset,start,end in command_spans(commands):
        arguments=code[start:end]
        if end-start>8192:
            gap('cmake_command',offset,'command_argument_budget');continue
        parts=[m.group().strip('"') for m in re.finditer(r'"[^"\n]*"|[^\s]+',arguments)]
        if command in ('endif','endblock'):
            if conditions:conditions.pop()
            continue
        if command in ('if','block'):
            conditions.append((command+' '+arguments.strip())[:256]);continue
        if command in ('else','elseif'):
            if conditions:conditions[-1]=(command+' '+arguments.strip())[:256]
            continue
        if command in ('function','macro','foreach','while'):
            opaque.append(command);continue
        if command in ('endfunction','endmacro','endforeach','endwhile'):
            if opaque:opaque.pop()
            continue
        if not parts:continue
        if opaque:
            if command in ('set','list','file','add_library','add_executable','target_sources','target_link_libraries'):
                gap(parts[0],offset,'function_macro_or_loop_not_evaluated')
            continue
        if command=='set' and parts[0].isidentifier():
            target=parts[0]
            if any(p in ('CACHE','PARENT_SCOPE') for p in parts[1:]):
                emit('build_variable_definition',target,offset,operation='opaque')
                gap(target,offset,'cache_or_parent_scope_not_evaluated');continue
            emit('build_variable_definition',target,offset,operation='set')
            values(target,parts[1:],offset,kind='build_variable_file_reference')
        elif command=='unset' and parts[0].isidentifier():
            emit('build_variable_definition',parts[0],offset,operation='opaque')
            gap(parts[0],offset,'unset_or_external_scope_not_evaluated')
        elif command=='file' and len(parts)>=2 and parts[0].upper() in ('GLOB','GLOB_RECURSE') and parts[1].isidentifier():
            target=parts[1]
            emit('build_variable_definition',target,offset,operation='glob')
            if any(p in ('RELATIVE','LIST_DIRECTORIES','FOLLOW_SYMLINKS') for p in parts[2:]):
                gap(target,offset,'glob_options_not_projected');continue
            values(target,parts[2:],offset,kind='build_source_pattern',recursive=parts[0].upper()=='GLOB_RECURSE')
        elif command=='list' and len(parts)>=2 and parts[1].isidentifier():
            target=parts[1];operation=parts[0].lower()
            emit('build_variable_definition',target,offset,operation=operation if operation in ('append','remove_item') else 'opaque')
            if operation not in ('append','remove_item'):
                gap(target,offset,'unsupported_list_mutation');continue
            values(target,parts[2:],offset,kind='build_source_exclusion' if operation=='remove_item' else 'build_variable_file_reference')
        elif command in ('add_library','add_executable','target_sources','target_link_libraries'):
            target=parts[0]
            if not target.isidentifier():gap(target,offset,'nonidentifier_target');continue
            if command in ('add_library','add_executable'):
                emit('build_target_declaration',target,offset,target_command=command)
            values(target,parts[1:],offset,kind='build_target_reference' if command=='target_link_libraries' else 'build_file_reference')
        elif command=='add_test':
            if parts[0].upper()=='NAME':
                if len(parts)<4 or parts[2].upper()!='COMMAND':gap('add_test',offset,'nonliteral_test_command');continue
                target,executable=parts[1],parts[3]
            elif len(parts)>=2:target,executable=parts[:2]
            else:continue
            if target.isidentifier() and executable.isidentifier():
                emit('build_test_reference',target,offset,target_key=executable)
            else:gap('add_test',offset,'nonliteral_or_external_test_command')
    return records


class BuildTargets:
    """Project literal glob patterns onto the bound Git tree, with hard caps."""
    def __init__(self,by_path,files):
        self.by_path=by_path;self.files=files;self.projected={}

    def resolve(self,record):
        kind=record['kind'];local=self.by_path.get(record['path'],[])
        if kind=='build_variable_reference':
            definitions=[r for r in local if r['kind']=='build_variable_definition'
                         and r['symbol']==record['target_variable'] and r['byte_offset']<record['byte_offset']]
            resets=[r['byte_offset'] for r in definitions if r.get('operation') in ('set','glob','opaque')
                    and not r.get('build_conditions')]
            definitions=[r for r in definitions if r['byte_offset']>=max(resets,default=-1)]
            if not definitions or any(r.get('operation')=='opaque' for r in definitions):
                record['target_gap']='variable_unavailable_or_opaque'
                return []
            return definitions
        if kind!='build_source_pattern':return None
        literal=record['literal_path']
        pattern=posixpath.normpath(posixpath.join(posixpath.dirname(record['path']),literal))
        parent,_,name=pattern.rpartition('/')
        if (pattern.startswith('../') or pattern.startswith('/') or any(c in parent for c in '*?[')
                or any(c in pattern for c in '$;{}\\<>')):
            record['target_gap']='glob_root_not_literal';return []
        matches=[]
        for path,blob in sorted(self.files.items()):
            source=PurePosixPath(path)
            under=path.startswith(parent+'/') if parent else True
            if (under and (record['recursive'] or str(source.parent)==(parent or '.'))
                    and fnmatch.fnmatchcase(source.name,name) and source.suffix in SOURCE_SUFFIXES):
                matches.append((path,blob))
                if len(matches)>GLOB_PATTERN_LIMIT:
                    record['target_gap']='glob_pattern_exceeds_64_candidates';return []
        charged=self.projected.setdefault(record['path'],set())
        if len(charged | {path for path,_ in matches})>GLOB_FILE_LIMIT:
            record['target_gap']='glob_file_exceeds_256_candidates';return []
        charged.update(path for path,_ in matches)
        return [{'path':path,'blob_id':blob,'line':1,'byte_offset':0,'kind':'glob_source_candidate',
                 'symbol':PurePosixPath(path).stem if PurePosixPath(path).stem.isidentifier() else ''}
                for path,blob in matches]
