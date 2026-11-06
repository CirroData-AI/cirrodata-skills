"""Bounded declared-symbol navigation, never method ownership or runtime dispatch."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .index_binding import validate_index, IndexBindingError
from .source_clues import TOKENS
from .sql_problem_features import identifier_parts


def parts(value):
    tokens = identifier_parts(value)
    return tokens | {t[:-1] for t in tokens if len(t) > 4 and t.endswith('s') and not t.endswith('ss')}


def test_path(path):
    return bool({'test', 'tests'} & set(Path(path).parts)) or path.endswith(('Test.java', '.groovy', '.sql'))


class BusinessSymbols:
    """Read one already-bound metadata file; source reads keep their old budget."""
    def __init__(self, repo: Path, index: Path, baseline: str, features: dict):
        binding = validate_index(repo, index, baseline)
        path = index / 'symbols.jsonl'
        if path.stat().st_size > 64 * 1024 * 1024:
            raise IndexBindingError('BUSINESS_SYMBOL_BUDGET: symbol metadata exceeds 64 MiB')
        self.binding = binding['index_files_sha256']['symbols.jsonl']
        self.features = features
        self.classes, self.getters, self.candidates = {}, {}, {}
        rows = [json.loads(line) for line in path.read_text().splitlines() if line]
        self.bytes = path.stat().st_size
        self.truncated = False
        for row in rows:
            if row['kind'] in ('class', 'interface'):
                self.classes.setdefault(row['name'], []).append(row)
            elif row['kind'] in ('function', 'method') and row['path'].endswith('.java'):
                # Only a written zero-argument getter return type. The caller's
                # receiver and imported/overridden type are still unproven.
                match = re.search(r'\b([A-Z][\w.]*)\s+' + re.escape(row['name']) + r'\s*\(\s*\)', row.get('signature', ''))
                if match and row['name'].startswith('get'):
                    self.getters.setdefault(row['name'], []).append((row, match[1].rsplit('.', 1)[-1]))
        types = set(features['conversion_target_types'])
        focus = parts(' '.join(features.get('focus_terms', [])))
        for row in rows:
            if row['kind'] not in ('function', 'method') or test_path(row['path']):
                continue
            name = row['name'].rsplit('::', 1)[-1]
            method = parts(name)
            stem = parts(Path(row['path']).stem)
            for operation in features['operations']:
                tokens = set(operation['symbol_tokens'])
                matched = method & tokens
                if not matched or (operation.get('require_all_symbols') and not tokens <= method):
                    continue
                context = stem & set(operation.get('retrieval_context_tokens', operation['context_tokens']))
                # A one-word LOAD/getColumns match is useful only with semantic
                # class context. Explicit multi-word method names stand alone.
                if len(tokens) > 1 and not operation.get('require_all_symbols') and not context and not stem & types:
                    continue
                score = 2 * len(matched) + 2 * len(context) + 3 * len(stem & types)
                if focus & (tokens | set(operation.get('retrieval_context_tokens', operation['context_tokens']))):
                    score += 8
                if name.startswith(('visit', 'parse')):
                    score = max(1, score - 4)
                evidence = {'operation_id': operation['id'], 'operation_tokens': operation['symbol_tokens'],
                    'type_references': sorted(stem & types), 'filename_context': sorted(context),
                    'filename_operation': sorted(stem & tokens), 'score': score,
                    'confidence': 'indexed_method_name_only',
                    'indexed_declarations': [{'symbol': name, 'line': row['line'],
                        'extraction_method': row['extraction_method']}],
                    'runtime_dispatch_resolved': False}
                old = self.candidates.get(row['path'])
                if old is None or old['score'] < score:
                    self.candidates[row['path']] = evidence
                elif old['score'] == score and len(old['indexed_declarations']) < 6:
                    old['indexed_declarations'].extend(evidence['indexed_declarations'])
        ordered = sorted(self.candidates, key=lambda p: (-self.candidates[p]['score'], p))
        self.truncated = len(ordered) > 32
        self.candidates = {p: self.candidates[p] for p in ordered[:32]}
        self.type_keys = sorted({row['name'] for rows in self.classes.values() for row in rows
            if not test_path(row['path']) and parts(row['name']) & types and 'literal' in parts(row['name'])})[:12]
        # Only class names discovered in bound metadata, never generated paths.
        self.roles = {token for operation in features['operations'] for token in
            operation['symbol_tokens'] + operation.get('retrieval_context_tokens', operation['context_tokens'])}

    def getter_companions(self, text: str, source_path: str):
        code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
        result = []
        calls = sorted(set(re.findall(r'\.\s*(get[A-Z]\w*)\s*\(\s*\)', code)))
        for call in calls:
            for declaration, returned in self.getters.get(call, []):
                if not parts(returned) & self.roles:
                    continue
                for target in self.classes.get(returned, []):
                    if target['path'] == source_path:
                        continue
                    result.append({'path': target['path'], 'symbol': returned,
                        'getter': call, 'declaration_path': declaration['path'], 'declaration_line': declaration['line'],
                        'target_line': target['line'], 'confidence': 'declared_getter_return_candidate',
                        'receiver_and_override_resolution': 'not_evaluated'})
        ordered = sorted(result, key=lambda r: (r['path'], r['getter'], r['declaration_path']))
        return ordered[:4], len(ordered) > 4

    def stats(self):
        return {'symbols_sha256': self.binding, 'metadata_bytes': self.bytes, 'metadata_byte_limit': 64 * 1024 * 1024,
            'candidate_limit': 32, 'candidates_truncated': self.truncated, 'type_keys': self.type_keys,
            'source_bytes_read_by_metadata_query': 0, 'runtime_dispatch_resolved': False,
            'automatic_mutation_authorized': False}
