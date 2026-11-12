"""Bounded written Java formal types, not generic substitution or type inference."""
import re


def formal_types(signature):
    """Return fixed named formals, or None for unsupported/truncated syntax.

    Keep generic spelling as evidence but use only its outer type for lookup.
    Annotations, varargs, initializers and type-use arrays remain unresolved.
    """
    opening = signature.find('(')
    closing = signature.find(')', opening + 1)
    if opening < 0 or closing < 0 or closing - opening > 1024:
        return None
    raw = signature[opening + 1:closing]
    if any(char in raw for char in '@=;{}()') or '...' in raw:
        return None
    if not raw.strip():
        return []
    chunks, start, depth = [], 0, 0
    for offset, char in enumerate(raw):
        if char == '<':
            depth += 1
            if depth > 4:
                return None
        elif char == '>':
            depth -= 1
            if depth < 0:
                return None
        elif char == ',' and depth == 0:
            chunks.append(raw[start:offset]); start = offset + 1
    if depth:
        return None
    chunks.append(raw[start:])
    if len(chunks) > 32:
        return None
    result = []
    for chunk in chunks:
        match = re.fullmatch(r'\s*(?:final\s+)?([\w.]+)(<[^;{}()]+>)?\s+(\w+)\s*', chunk)
        if not match:
            return None
        result.append({'name': match[3], 'outer_type': match[1],
                       'written_type': match[1] + (match[2] or ''),
                       'generic_arguments_resolved': False})
    return result


def signature_users(declarations, type_name, source_path, *, limit=16):
    """Metadata-only reverse formal/return references; imports await a blob read.

    Never rank these as root causes or consider a simple-name match qualified.
    The original signature and line let a controlled read reject the candidate.
    """
    if type(limit) is not int or not 1 <= limit <= 16 or not type_name.isidentifier():
        raise ValueError('signature users require a simple type and 1..16 limit')
    matches, seen = [], set()
    for row in declarations:
        if row['path'] == source_path or not row['path'].endswith('.java'):
            continue
        signature = row.get('signature', '')
        if row.get('kind') in ('class', 'interface'):
            # Mask generic arguments before looking for actual declared bases.
            # "T extends Plan" is a bound, not an inheritance edge to Plan.
            depth, erased = 0, []
            for char in signature:
                if char == '<':
                    depth += 1
                erased.append(' ' if depth or char == '>' else char)
                if char == '>':
                    depth -= 1
                if not 0 <= depth <= 4:
                    break
            else:
                if depth == 0:
                    header = ''.join(erased)
                    declared = re.search(r'\b(?:class|interface)\s+' + re.escape(row['name']) + r'\b(.*)', header)
                    bases = []
                    if declared:
                        for clause in re.finditer(r'\b(extends|implements)\s+(.*?)(?=\b(?:extends|implements)\b|[{}]|$)', declared[1]):
                            raw = clause[2]
                            bases.extend((clause[1], part.strip()) for part in raw.split(','))
                    roles = [{'role': 'declared_base', 'declaration_relation': relation, 'written_type': base}
                             for relation, base in bases if base.rsplit('.', 1)[-1] == type_name]
                    key = (row['path'], row['name'], row['line'])
                    if roles and key not in seen:
                        seen.add(key)
                        matches.append({'path': row['path'], 'symbol': row['name'], 'target_line': row['line'],
                            'signature': signature, 'type_name': type_name, 'reference_roles': roles,
                            'qualified_type_verified': False, 'runtime_dispatch_verified': False,
                            'necessary_companion': False})
            continue
        parameters = formal_types(signature)
        if parameters is None:
            continue
        roles = [{'role': 'formal_parameter', 'parameter': p['name'], 'written_type': p['written_type']}
                 for p in parameters if p['outer_type'].rsplit('.', 1)[-1] == type_name]
        header = signature[:signature.find('(')]
        returned = re.search(r'\b([\w.]+)(?:<[^;{}()]+>)?\s+' + re.escape(row['name']) + r'\s*$', header)
        if returned and returned[1].rsplit('.', 1)[-1] == type_name:
            roles.append({'role': 'declared_return', 'written_type': returned[1]})
        key = (row['path'], row['name'], row['line'])
        if not roles or key in seen:
            continue
        seen.add(key)
        matches.append({'path': row['path'], 'symbol': row['name'], 'target_line': row['line'],
                        'signature': signature, 'type_name': type_name, 'reference_roles': roles,
                        'qualified_type_verified': False, 'runtime_dispatch_verified': False,
                        'necessary_companion': False})
    matches.sort(key=lambda r: (r['path'], r['target_line'], r['symbol']))
    return matches[:limit], len(matches) > limit
