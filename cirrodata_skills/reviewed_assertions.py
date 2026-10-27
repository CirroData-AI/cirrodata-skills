"""Check approved literal SQL/golden authoring in scratch, never in the Doris tree."""
from __future__ import annotations

import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

from .localization_review import tree_text, validate_consumed_review
from .qualification import QualificationError
from .sql_assertion_evidence import MARKER, literal_queries


def check_reviewed_assertions(root: Path, manifest: dict, patch_path: Path, repo: Path) -> dict:
    plans = validate_consumed_review(root, manifest)
    if not plans:
        return {'status': 'not_applicable', 'assertions': [], 'runtime_verified': False}
    # validate_consumed_review already checked exact contract/baseline binding.
    import json
    receipt = json.loads(Path(manifest['inputs']['localization_review']).read_text())
    baseline = receipt['payload']['baseline_commit']
    paths = sorted({path for plan in plans for path in (plan['test_path'], plan['path'])})
    if patch_path.stat().st_size > 8 * 1024 * 1024:
        raise QualificationError('reviewed assertion patch exceeds 8 MiB inspection budget')
    results = []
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
        for plan in plans:
            source = (scratch / plan['test_path']).read_bytes().decode('utf-8')
            output = (scratch / plan['path']).read_bytes().decode('utf-8')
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
    return {'status': 'passed', 'assertions': results, 'runtime_verified': False}
