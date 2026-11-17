"""Bounded written include/type-use candidates, never compiler or ownership proof."""
import json
import re
from pathlib import PurePosixPath

from .source_clues import TOKENS


def code_only(text):
    return TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)


class NativeCompanions:
    def __init__(self, index, *, available_metadata_bytes, files_sha256):
        path = index / 'files.jsonl'
        self.bytes = path.stat().st_size
        self.paths = set()
        self.helper_files = []  # Reuse this same already-budgeted metadata pass.
        self.indexed_files = {}
        self.binding = files_sha256  # Already verified with the entire bound index.
        self.status = 'bound_file_names_only'
        if self.bytes > available_metadata_bytes:
            self.status = 'deferred_shared_metadata_budget'
            self.bytes = 0
            return
        for line in path.read_text().splitlines():
            row = json.loads(line)
            value = row['path']
            if value.endswith(('.cpp', '.cc', '.h', '.hpp', '.groovy')):
                self.indexed_files[value] = {'tokens': row.get('tokens', [])}
            if value.endswith('.groovy'):
                self.helper_files.append(value)
            if value.endswith(('.h', '.hpp', '.hh')) and not row.get('is_test'):
                self.paths.add(value)

    def candidates(self, text, source_path):
        code = code_only(text)
        # Qualified written type/namespace use, not a prose keyword or include
        # alone. The header's declarations are checked only after budgeted read.
        used = {}
        for match in re.finditer(r'\b([A-Z][A-Za-z0-9_]*)::([A-Za-z_][A-Za-z0-9_]*)', code):
            used.setdefault(match[1], set()).add(match[2])
        comments_masked = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group())
                                    if m.lastgroup == 'comment' else m.group(), text)
        rows, gaps = [], []
        for include in re.finditer(r'(?m)^[ \t]*#[ \t]*include[ \t]+"([^"\n]+)"', comments_masked):
            # A directive embedded in a string is not an include.
            if code[include.start():include.start() + 1] == ' ' and not code[include.start():include.end()].lstrip().startswith('#'):
                continue
            name = include[1]
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or '\\' in name:
                continue
            qualifiers = [q for q in used if q.replace('_', '').lower() == path.stem.replace('_', '').lower()]
            if not qualifiers:
                continue
            local = str(PurePosixPath(source_path).parent / path)
            matches = ([local] if local in self.paths else
                       sorted(p for p in self.paths if p == name or p.endswith('/' + name)))
            if len(matches) != 1:
                gaps.append({'include': name, 'status': 'missing_index_target' if not matches else 'ambiguous_index_suffix',
                             'candidate_count': len(matches), 'candidates': matches[:4]})
                continue
            for qualifier in qualifiers:
                rows.append({'path': matches[0], 'symbol': qualifier,
                    'referenced_members': sorted(used[qualifier])[:8],
                    'member_limit_truncated': len(used[qualifier]) > 8,
                    'include': name, 'source_line': text.count('\n', 0, include.start()) + 1,
                    'confidence': 'written_include_qualified_use_candidate',
                    'resolution': 'written_relative_include' if local in self.paths else 'unique_index_suffix_candidate',
                    'compiler_resolution_verified': False, 'necessary_companion': False})
        rows.sort(key=lambda row: (row['source_line'], row['path'], row['symbol']))
        return rows[:4], gaps[:16], (len(rows) > 4 or len(gaps) > 16
                                    or any(row['member_limit_truncated'] for row in rows))

    def stats(self):
        return {'status': self.status, 'files_sha256': self.binding, 'metadata_bytes': self.bytes,
                'candidate_limit_per_source': 4, 'compiler_resolution_verified': False,
                'necessary_companion_inferred': False}


def target_declarations(text, origin):
    code = code_only(text)
    qualifier = re.escape(origin['symbol'])
    namespace = re.search(r'\bnamespace\s+' + qualifier + r'\s*\{', code)
    owner = re.search(r'\b(?:class|struct)\s+' + qualifier + r'\b[^;{}]{0,512}\{', code)
    if not namespace and not owner:
        return False
    # This is declaration co-presence, not template specialization/lookup proof.
    return all(re.search(r'\b(?:struct|class|using|typedef|enum)\s+' + re.escape(member) + r'\b', code)
               for member in origin['referenced_members'])
