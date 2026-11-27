"""Check approved literal SQL/golden authoring in scratch, never in the Doris tree."""
from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

from .localization_review import tree_text, validate_consumed_review
from .qualification import QualificationError
from .sql_assertion_evidence import MARKER, TOKENS, literal_queries


def check_golden_order(source: str, output: str) -> dict:
    """Model native forward tag consumption for bounded, straight-line qt calls.

    This is static reachability, not execution or Groovy control-flow analysis.
    Unknown calls/control flow must not be silently omitted from the sequence.
    Existing repeated tags consume separate blocks, just like OutputUtils.
    """
    queries = literal_queries(source, max_queries=4096)
    if queries['queries_truncated'] or queries['unresolved_calls']:
        raise QualificationError('candidate golden order unresolved: dynamic/nonliteral qt call or query budget')
    # Mask strings/comments using the same lexer as literal_queries, so SQL,
    # comments and quoted examples cannot manufacture control-flow blockers.
    masked = TOKENS.sub(lambda token: (token.group() if token.lastgroup == 'qt'
                                     else re.sub(r'[^\n]', ' ', token.group())), source)
    # An apparently standalone call on the next line can be the right-hand
    # side of a short-circuit/ternary expression. Inspect before stripping the
    # suite header too: it must not conceal conditional or dynamic dispatch.
    if re.search(r'\?|&&|\|\||\*\.', masked):
        raise QualificationError('candidate golden order unresolved: conditional Groovy requires explicit review')
    # Only the normal outer suite closure is supported. Nested closures, loops,
    # branches and early exits need explicit execution-order review, not a guess.
    masked = re.sub(r'\bsuite\s*\([^{}]*\)\s*\{', '', masked, count=1)
    masked = re.sub(r'}\s*$', '', masked, count=1)
    if re.search(r'[{}]|\b(?:if|else|for|while|switch|try|catch|finally|return|throw)\b', masked):
        raise QualificationError('candidate golden order unresolved: non-straight-line Groovy requires explicit review')
    markers = list(MARKER.finditer(output))
    if len(markers) > 8192:
        raise QualificationError('candidate golden order exceeds block inspection budget')
    cursor = 0
    matches = []
    for query in queries['queries']:
        while cursor < len(markers) and markers[cursor].group(1).strip() != query['tag']:
            cursor += 1
        if cursor == len(markers):
            raise QualificationError('candidate golden tag not reachable in forward execution order: '
                                     + query['tag'] + ' (suite line ' + str(query['line']) + ')')
        matches.append({'tag': query['tag'], 'suite_line': query['line'], 'block_index': cursor})
        cursor += 1
    return {'status': 'static_forward_reachable', 'calls': matches, 'runtime_verified': False}


def check_reviewed_assertions(root: Path, manifest: dict, patch_path: Path, repo: Path) -> dict:
    plans = validate_consumed_review(root, manifest)
    exceptions = manifest.get('reviewed_exceptions', [])
    if not plans and not exceptions:
        return {'status': 'not_applicable', 'assertions': [], 'runtime_verified': False}
    # validate_consumed_review already checked exact contract/baseline binding.
    import json
    receipt = json.loads(Path(manifest['inputs']['localization_review']).read_text())
    baseline = receipt['payload']['baseline_commit']
    paths = sorted({path for plan in plans for path in (plan['test_path'], plan['path'])})
    if patch_path.stat().st_size > 8 * 1024 * 1024:
        raise QualificationError('reviewed assertion patch exceeds 8 MiB inspection budget')
    paths = sorted(set(paths) | {item['test_path'] for item in exceptions})
    results = []
    order_checks = {}
    with tempfile.TemporaryDirectory(prefix='cirrodata-assertion-check-') as temporary:
        scratch = Path(temporary)
        for path in paths:
            _, text = tree_text(repo, baseline, path)
            target = scratch / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode('utf-8'))
        applied = subprocess.run(['git', 'apply', *['--include=' + path for path in paths], '--', str(patch_path.resolve())],
                                 cwd=scratch, capture_output=True, text=True)
        if applied.returncode:
            raise QualificationError('reviewed test/golden patch cannot apply to exact baseline in scratch')
        if exceptions:
            from .scope_ddl import check_patch
            for item in exceptions:
                test = item['test_path']
                _, before = tree_text(repo,baseline,test)
                check_patch(item,before,(scratch/test).read_text())
                results.append({'test_path':test,'status':'exact_ddl_error_and_control_match'})
        for plan in plans:
            source = (scratch / plan['test_path']).read_bytes().decode('utf-8')
            output = (scratch / plan['path']).read_bytes().decode('utf-8')
            pair = (plan['test_path'], plan['path'])
            if pair not in order_checks:
                order_checks[pair] = check_golden_order(source, output)
            parity = manifest.get('reviewed_parity')
            if parity and parity['suite'] == plan['test_path']:
                from .scope_parity import check_setup
                check_setup(source,parity)
            query = literal_queries(source, max_queries=4096)
            matching = [item for item in query['queries'] if item['tag'] == plan['tag']]
            if (query['queries_truncated'] or len(matching) != 1 or not matching[0]['tag_unique_in_source']
                    or matching[0]['query_sha256'] != plan['sql_sha256']):
                raise QualificationError('candidate omitted or changed the approved literal SQL/tag: ' + plan['tag'])
            markers = list(MARKER.finditer(output))
            indices = [i for i, marker in enumerate(markers) if marker.group(1).strip() == plan['tag']]
            if len(indices) != 1:
                raise QualificationError('candidate golden tag missing or duplicated: ' + plan['tag'])
            for row in plan['expected_rows']:
                if any(value is not None and re.search(r'[\\\t\r\n]', value) for value in row):
                    raise QualificationError('reviewed golden uses unsupported cell escaping; explicit format review required')
            expected = ''.join('\t'.join('\\N' if value is None else value for value in row) + '\n'
                               for row in plan['expected_rows'])
            i = indices[0]
            end = markers[i + 1].start() if i + 1 < len(markers) else len(output)
            body = output[markers[i].end():end]
            # Require the harness separator. Zero rows and one empty-string row
            # must not collapse into the same payload.
            body = body.removeprefix('\n')
            if body != expected + '\n':
                raise QualificationError('candidate golden rows differ from approved expectations: ' + plan['tag'])
            results.append({'test_path': plan['test_path'], 'tag': plan['tag'],
                            'sql_sha256': plan['sql_sha256'], 'status': 'literal_and_golden_match',
                            'expected_rows_sha256': hashlib.sha256(expected.encode()).hexdigest()})
    return {'status': 'passed', 'assertions': results, 'runtime_verified': False,
            'golden_order_checks': [{'test_path': suite, 'path': golden, **value}
                                    for (suite, golden), value in order_checks.items()]}
