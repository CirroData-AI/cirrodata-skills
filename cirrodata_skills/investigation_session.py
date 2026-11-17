"""Append-only v2 fragment investigation. This is never edit authorization."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

from .localization_investigation import git_output, is_test
from .qualification import QualificationError
from .repair_cycle_bootstrap import verify_contract, sha256_file
from .replay_workflow import run_directory
from .source_clues import source_clues
from .fragment_requests import validate_request, line_offset, match_offset, MATCH_VERSION


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def publish_report(output: Path, encoded: bytes) -> None:
    """Publish only complete bytes, without replacing a prior report.

    Interrupted staging files are not report history; the charged read ledger is
    retained. Lock recovery remains an explicit operator decision.
    """
    fd, name = tempfile.mkstemp(prefix='.pending-', dir=output.parent)
    pending = Path(name)
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(pending, output)  # Atomic, exclusive publication on the same filesystem.
    finally:
        pending.unlink(missing_ok=True)


def inspect_next(workspace: Path, run_id: str, request_path: Path, *, parent_sha256: str | None = None,
                 control_root: Path | None = None) -> dict:
    run = run_directory(workspace, run_id)
    lock = run / 'investigation-v2.lock'
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise QualificationError('investigation is active or interrupted; inspect stale lock before recovery') from exc
    try:
        return _inspect_next(workspace, run_id, request_path, parent_sha256=parent_sha256, control_root=control_root)
    finally:
        lock.rmdir()


def fragment_status(workspace: Path, run_id: str, *, control_root: Path | None = None) -> dict:
    """Verify the resumable chain without reading source blobs or changing state."""
    run = run_directory(workspace, run_id)
    if (run / 'investigation-v2.lock').exists() or (run / 'investigation-v2.lock').is_symlink():
        raise QualificationError('investigation active or interrupted; operator must inspect lock before recovery')
    result = _inspect_next(workspace, run_id, None, control_root=control_root, status_only=True)
    if (run / 'investigation-v2.lock').exists():
        raise QualificationError('investigation started during status inspection; retry when idle')
    return result


def _inspect_next(workspace: Path, run_id: str, request_path: Path | None, *, parent_sha256: str | None = None,
                 control_root: Path | None = None, status_only: bool = False) -> dict:
    try:
        import jsonschema
    except ImportError as exc:
        raise QualificationError('fragment investigation requires jsonschema') from exc
    root = control_root or Path(__file__).resolve().parents[1]
    schema_bytes = (root / 'schemas/fragment-investigation.schema.json').read_bytes()
    validator = jsonschema.Draft202012Validator(json.loads(schema_bytes))
    producer_hash = digest(Path(__file__).read_bytes() + (Path(__file__).parent/'source_clues.py').read_bytes()
                           + Path(__file__).with_name('fragment_requests.py').read_bytes()
                           + Path(__file__).with_name('groovy_body_navigation.py').read_bytes()
                           + Path(__file__).with_name('java_written_types.py').read_bytes()
                           + Path(__file__).with_name('helper_declarations.py').read_bytes()
                           + Path(__file__).with_name('helper_call_evidence.py').read_bytes()
                           + Path(__file__).with_name('sql_assertion_evidence.py').read_bytes() + schema_bytes)
    run = run_directory(workspace, run_id)
    contract_path = run / 'repair-cycle-input.json'
    contract = json.loads(contract_path.read_bytes())
    binding = contract['repository']
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=binding['path'], base_ref=binding['base_ref'])
    input_hash = sha256_file(contract_path)
    history_dir = run / 'investigation-v2'
    if history_dir.is_symlink():
        raise QualificationError('investigation history cannot be a symlink')
    previous = None
    cache = {}
    total = 0
    history_hashes = {}
    history = sorted(history_dir.glob('*.json')) if history_dir.exists() else []
    for index, path in enumerate(history, 1):
        if path.is_symlink() or path.name != f'{index:04d}.json':
            raise QualificationError('investigation history sequence invalid')
        raw = path.read_bytes()
        history_hashes[path] = digest(raw)
        value = json.loads(raw)
        try:
            validator.validate(value)
        except jsonschema.ValidationError as exc:
            raise QualificationError('investigation history schema invalid') from exc
        if (value['sequence'] != index or value['parent_sha256'] != previous or value['input_sha256'] != input_hash
                or value['producer_sha256'] != producer_hash
                or value['baseline_commit'] != binding['base_sha'] or value['run_id'] != run_id
                or value['automatic_mutation_authorized'] is not False or value['allowed_files'] != []):
            raise QualificationError('investigation history binding drift')
        if (value['cumulative_read_bytes'] < total + value['round_read_bytes']
                or value['cumulative_read_bytes'] > 16777216 or value['round_read_bytes'] > 4194304):
            raise QualificationError('investigation report read accounting drift')
        for fragment in value['fragments']:
            if digest(fragment['text'].encode('utf-8')) != fragment['excerpt_sha256']:
                raise QualificationError('cached fragment hash drift')
            cache[(fragment['path'], fragment['offset'], fragment['length'], tuple(fragment['terms']))] = fragment
        total = value['cumulative_read_bytes']
        previous = digest(raw)
    if not status_only and parent_sha256 != previous:
        raise QualificationError('resume requires the exact last report hash')
    ledger = history_dir / 'reads.jsonl'
    if ledger.is_symlink():
        raise QualificationError('read ledger cannot be a symlink')
    charged = 0
    cache_charged = 0
    charged_blobs = set()
    ledger_raw = ledger.read_bytes() if ledger.exists() else None
    if ledger.exists():
        for line in ledger_raw.splitlines():
            item = json.loads(line)
            if (type(item['bytes']) is not int or type(item['total']) is not int
                    or item['input_sha256'] != input_hash or item['total'] != charged + item['bytes']
                    or not 0 <= item['bytes'] <= 1048576 or item['total'] > 16777216):
                raise QualificationError('read ledger binding drift')
            charged = item['total']
            cached_cost = item.get('cache_bytes', 0)
            if type(cached_cost) is not int or not 0 <= cached_cost <= 1048576:
                raise QualificationError('cache read accounting drift')
            cache_charged += cached_cost
            if item.get('blob_id') and item['bytes'] > 0:
                charged_blobs.add(item['blob_id'])
    if charged < total:
        raise QualificationError('read ledger lost previously charged reads')
    if status_only:
        verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=binding['path'], base_ref=binding['base_ref'])
        if sha256_file(contract_path) != input_hash:
            raise QualificationError('input changed during status inspection')
        if (sorted(history_dir.glob('*.json')) != history
                or any(path.is_symlink() or sha256_file(path) != value for path, value in history_hashes.items())
                or (ledger.read_bytes() if ledger.exists() else None) != ledger_raw):
            raise QualificationError('investigation history changed during status inspection')
        exhausted = charged >= 16777216
        return {'run_id': run_id, 'status': 'budget_exhausted' if exhausted else 'awaiting_explicit_fragment_request',
                'completed_rounds': len(history), 'parent_sha256': previous,
                'charged_read_bytes': charged, 'unreported_read_bytes': charged-total,
                'charged_cache_read_bytes': cache_charged,
                'remaining_read_bytes': max(0, 16777216-charged),
                'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False,
                'next_action': 'review_existing_evidence_no_new_reads' if exhausted else 'select_bounded_request_and_pass_exact_parent_hash',
                'pending_publications': len(list(history_dir.glob('.pending-*'))) if history_dir.exists() else 0}
    total = charged
    if request_path is None:
        raise QualificationError('explicit fragment request required')
    request_path = request_path.absolute()
    if (request_path.is_symlink() or not request_path.resolve().is_relative_to(Path(contract['input_root']).resolve())
            or request_path.stat().st_size > 32768):
        raise QualificationError('fragment request must be a bounded caller input file')
    request_raw = request_path.read_bytes()
    request = json.loads(request_raw)
    line_mode = validate_request(request)
    match_mode = request.get('schema_version') == MATCH_VERSION
    bound_mode = line_mode or match_mode
    history_dir.mkdir(exist_ok=True)
    repo, commit = Path(binding['path']), binding['base_sha']
    fragments = []
    round_bytes = 0
    cache_read_bytes = 0
    blob_directory = history_dir/'blobs'
    if blob_directory.is_symlink():
        raise QualificationError('blob cache cannot be a symlink')
    for item in request['fragments']:
        path, offset, length, terms = item['path'], item.get('offset'), item['length'], item['terms']
        entry = git_output(repo, 'ls-tree', '-z', commit, '--', path).split(b'\0')[0]
        metadata, separator, name = entry.partition(b'\t')
        fields = metadata.split()
        if not separator or len(fields) != 3 or fields[0] not in (b'100644', b'100755') or name.decode() != path:
            raise QualificationError('fragment requires an exact regular tree file')
        blob = fields[2].decode()
        if bound_mode and item['blob_id'] != blob:
            raise QualificationError('line anchor source tree/blob mismatch')
        key = (path, offset, length, tuple(terms))
        if not bound_mode and key in cache:
            fragment = dict(cache[key])
            if fragment['blob_id'] != blob:
                raise QualificationError('cached blob mismatch')
            fragment['reused'] = True
        else:
            size = int(git_output(repo, 'cat-file', '-s', blob))
            cached = blob_directory/blob
            if cached.is_symlink():
                raise QualificationError('cached blob cannot be a symlink')
            if size > 1048576:
                raise QualificationError('fragment physical-read budget exhausted; no report appended')
            if round_bytes + cache_read_bytes + size > 4194304:
                raise QualificationError('combined source/cache round read budget exhausted')
            cache_hit = cached.exists()
            if cache_hit:
                if blob not in charged_blobs or cached.stat().st_size != size:
                    raise QualificationError('blob cache lacks bound read accounting or size matches')
                with ledger.open('ab') as handle:
                    handle.write((json.dumps({'input_sha256': input_hash, 'bytes': 0, 'cache_bytes': size,
                        'total': total + round_bytes, 'blob_id': blob, 'request_sha256': digest(request_raw)})+'\n').encode())
                    handle.flush()
                    os.fsync(handle.fileno())
                raw = cached.read_bytes()
                cache_read_bytes += len(raw)
            else:
                if round_bytes + size > 4194304 or total + round_bytes + size > 16777216:
                    raise QualificationError('fragment physical-read budget exhausted; no report appended')
                # Charge before reading; aborted attempts cannot reset the budget.
                with ledger.open('ab') as handle:
                    handle.write((json.dumps({'input_sha256': input_hash, 'bytes': size,
                        'total': total + round_bytes + size, 'blob_id': blob, 'request_sha256': digest(request_raw)})+'\n').encode())
                    handle.flush()
                    os.fsync(handle.fileno())
                raw = git_output(repo, 'cat-file', 'blob', blob)
                round_bytes += len(raw)
                charged_blobs.add(blob)
            algorithm = 'sha1' if len(blob) == 40 else 'sha256'
            if hashlib.new(algorithm, b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() != blob:
                raise QualificationError('blob cache/content hash mismatch')
            locator = {}
            if line_mode:
                offset = line_offset(raw, item)
                key = (path, offset, length, tuple(terms))
            elif match_mode:
                offset = match_offset(raw, item, diagnostics=locator)
                key = (path, offset, length, tuple(terms))
            if offset >= len(raw):
                raise QualificationError('fragment offset beyond blob')
            try:
                excerpt = raw[offset:offset+length].decode('utf-8')
            except UnicodeDecodeError as exc:
                raise QualificationError('fragment must align with UTF-8 boundaries') from exc
            if not cache_hit:
                blob_directory.mkdir(exist_ok=True)
                publish_report(cached, raw)
            fragment = {'path': path, 'blob_id': blob, 'offset': offset, 'length': length,
                        'terms': terms, 'text': excerpt, 'excerpt_sha256': digest(excerpt.encode()),
                        'line_start': raw[:offset].count(b'\n') + 1,
                        'symbols': source_clues(excerpt, terms, test=is_test(path)), 'reused': False}
            if locator:
                fragment['locator'] = locator
            if bound_mode and key in cache:
                if cache[key]['blob_id'] != blob or cache[key]['excerpt_sha256'] != fragment['excerpt_sha256']:
                    raise QualificationError('cached line fragment mismatch')
                fragment['reused'] = True
        fragments.append(fragment)
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=binding['path'], base_ref=binding['base_ref'])
    if sha256_file(contract_path) != input_hash or request_path.read_bytes() != request_raw:
        raise QualificationError('investigation input changed during read')
    definitions = {}
    for fragment in fragments:
        for symbol in fragment['symbols']:
            if symbol['kind'] in {'function_definition', 'class_definition'}:
                definitions.setdefault(symbol['term'], set()).add(fragment['path'])
    relations = []
    for fragment in fragments:
        for symbol in fragment['symbols']:
            if symbol['kind'] == 'code_reference':
                targets = sorted(definitions.get(symbol['term'], set()))
                relations.append({'source': fragment['path'], 'term': symbol['term'],
                                  'candidate_targets': targets, 'confidence': 'fragment_lexical_only'})
    report = {'schema_version': 'cirrodata.fragment-investigation/v1', 'run_id': run_id,
              'baseline_commit': commit, 'input_sha256': input_hash, 'parent_sha256': previous,
              'request_sha256': digest(request_raw), 'sequence': len(history)+1, 'fragments': fragments,
              'producer_sha256': producer_hash,
              'round_read_bytes': round_bytes, 'cumulative_read_bytes': total+round_bytes,
              'cache_read_bytes': cache_read_bytes,
              'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False,
              'semantic_correctness': 'not_evaluated', 'selection_source': 'explicit_caller_request',
              'symbol_relations': relations}
    validator.validate(report)
    history_dir.mkdir(exist_ok=True)
    output = history_dir / f'{len(history)+1:04d}.json'
    encoded = (json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode()
    # Exclusive create prevents two concurrent resumptions from replacing a report.
    publish_report(output, encoded)
    return {'report_path': str(output), 'sha256': digest(encoded), 'report': report}
