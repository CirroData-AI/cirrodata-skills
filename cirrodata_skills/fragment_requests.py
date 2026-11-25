"""Versioned explicit source addresses, not source reads or scope authorization."""
import re
from pathlib import PurePosixPath

from .qualification import QualificationError

LINE_VERSION = 'cirrodata.fragment-request/v2'
MATCH_VERSION = 'cirrodata.fragment-request/v3'


def validate_request(request):
    if not isinstance(request, dict):
        raise QualificationError('fragment request must be an object')
    line_mode = request.get('schema_version') == LINE_VERSION
    match_mode = request.get('schema_version') == MATCH_VERSION
    fields = {'schema_version', 'fragments'} if line_mode or match_mode else {'fragments'}
    if (set(request) != fields or not isinstance(request.get('fragments'), list)
            or not 1 <= len(request['fragments']) <= 8):
        raise QualificationError('request requires 1..8 explicit fragments and a supported addressing version')
    for item in request['fragments']:
        keys = {'path', 'length', 'terms'} | ({'line_start', 'anchor_symbol', 'blob_id'} if line_mode else
            {'match_term', 'occurrence', 'blob_id'} if match_mode else {'offset'})
        optional = {'match_kind', 'parameter_hints'} if match_mode else set()
        if not isinstance(item, dict) or not keys <= set(item) or set(item) - keys - optional:
            raise QualificationError('invalid fragment fields')
        path, length, terms = item['path'], item['length'], item['terms']
        if not isinstance(path, str) or not path:
            raise QualificationError('unsafe fragment path')
        pure = PurePosixPath(path)
        if (pure.is_absolute() or '..' in pure.parts or '\\' in path or str(pure) != path
                or type(length) is not int or not 1 <= length <= 16384
                or not isinstance(terms, list) or not 1 <= len(terms) <= 8
                or any(not isinstance(t, str) or not t.isidentifier() or len(t) > 80 for t in terms)):
            raise QualificationError('unsafe fragment range or symbol terms')
        if line_mode:
            if (type(item['line_start']) is not int or not 1 <= item['line_start'] <= 1048576
                    or not isinstance(item['anchor_symbol'], str) or item['anchor_symbol'] not in terms
                    or not isinstance(item['blob_id'], str) or not re.fullmatch('[0-9a-f]{40}', item['blob_id'])):
                raise QualificationError('invalid exact line/blob anchor')
        elif match_mode:
            if (not isinstance(item['match_term'], str) or item['match_term'] not in terms
                    or type(item['occurrence']) is not int or not 1 <= item['occurrence'] <= 64
                    or not isinstance(item['blob_id'], str) or not re.fullmatch('[0-9a-f]{40}', item['blob_id'])):
                raise QualificationError('invalid exact blob/text locator')
            if 'match_kind' in item and (item['match_kind'] != 'groovy_declaration'
                                         or pure.suffix != '.groovy'):
                raise QualificationError('unsupported declaration locator kind or language')
            if 'parameter_hints' in item:
                hints = item['parameter_hints']
                if (item.get('match_kind') != 'groovy_declaration' or not isinstance(hints, list)
                        or not 1 <= len(hints) <= 16
                        or any(not isinstance(h, dict) or set(h) != {'index', 'written_type'}
                               or type(h['index']) is not int or not 0 <= h['index'] < 16
                               or not isinstance(h['written_type'], str) or not 1 <= len(h['written_type']) <= 80
                               or any(not p.isidentifier() for p in h['written_type'].split('.')) for h in hints)
                        or len({h['index'] for h in hints}) != len(hints)):
                    raise QualificationError('invalid exact written parameter hints')
        elif type(item['offset']) is not int or item['offset'] < 0:
            raise QualificationError('unsafe fragment range or symbol terms')
    return line_mode


def match_offset(raw, item, *, diagnostics=None):
    """Locate literal text (including SQL strings) in an already charged blob.

    Literal mode excludes comments and requires a bounded occurrence. The
    opt-in Groovy mode selects lexical declarations, retaining ambiguity;
    neither mode proves dispatch, execution or assertion coverage.
    """
    from .source_clues import TOKENS
    if item['path'].endswith(('.groovy', '.sql')):
        from .sql_assertion_evidence import TOKENS
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise QualificationError('text locator requires UTF-8 source') from exc
    if item.get('match_kind') == 'groovy_declaration':
        from .groovy_body_navigation import declaration_locations
        declarations = declaration_locations(text, item['match_term'])
        hints = item.get('parameter_hints', [])
        choices = [c for c in declarations[:64] if all(c['formal_parameters'] is not None
            and h['index'] < len(c['formal_parameters'])
            and c['formal_parameters'][h['index']]['written_type'] == h['written_type'] for h in hints)]
        hint_result = 'exact_written_match' if hints and choices else 'no_hints'
        if hints and not choices:
            choices = declarations[:64]
            hint_result = 'no_exact_written_match_all_candidates_retained'
        if item['occurrence'] > min(64, len(choices)):
            raise QualificationError('declaration locator occurrence absent outside comments/strings')
        selected = choices[item['occurrence'] - 1]
        start = text.rfind('\n', 0, selected['header_start']) + 1
        if len(text[start:selected['symbol_start'] + len(item['match_term'])].encode()) > item['length']:
            raise QualificationError('declaration header outside requested excerpt length')
        if diagnostics is not None:
            diagnostics.update(kind='groovy_declaration', candidate_count=len(choices),
                candidate_count_is_lower_bound=len(declarations) > 64, selected_occurrence=item['occurrence'],
                declaration_count=len(declarations), parameter_hints_applied=hints,
                parameter_hint_resolution='exact_written_types_only_not_type_resolution',
                parameter_hint_result=hint_result,
                header_line=text.count('\n', 0, start) + 1,
                symbol_line=text.count('\n', 0, selected['symbol_start']) + 1,
                overload_resolution='not_verified')
        return len(text[:start].encode())
    masked = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                        if m.lastgroup == 'comment' else m.group(), text)
    matches = re.finditer(r'\b' + re.escape(item['match_term']) + r'\b', masked, re.I)
    for number, match in enumerate(matches, 1):
        if number == item['occurrence']:
            start = text.rfind('\n', 0, match.start()) + 1
            offset = len(text[:start].encode('utf-8'))
            if len(text[start:match.end()].encode('utf-8')) > item['length']:
                raise QualificationError('text match outside requested excerpt length')
            return offset
    raise QualificationError('text locator occurrence absent outside comments')


def line_offset(raw, item):
    """Resolve only bytes already physically read and charged by the reader."""
    from .source_clues import TOKENS, SQL_TOKENS
    if item['path'].endswith('.groovy'):
        from .sql_assertion_evidence import TOKENS
    elif item['path'].endswith('.sql'):
        TOKENS = SQL_TOKENS
    offset = 0
    for _ in range(item['line_start'] - 1):
        offset = raw.find(b'\n', offset)
        if offset < 0:
            raise QualificationError('line anchor beyond blob')
        offset += 1
    if offset >= len(raw):
        raise QualificationError('line anchor beyond blob')
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise QualificationError('line anchor requires UTF-8 source') from exc
    code = TOKENS.sub(lambda match: re.sub(r'[^\n]', ' ', match.group()), text)
    line = code.split('\n')[item['line_start'] - 1]
    if not re.search(r'\b' + re.escape(item['anchor_symbol']) + r'\b', line):
        raise QualificationError('line anchor symbol absent outside comments/strings')
    return offset
