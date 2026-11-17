"""Caller-reviewed investigation actions; no repair or root-cause authority."""
from __future__ import annotations

import json
from pathlib import Path
import jsonschema

from .investigation_session import digest, fragment_status, publish_report
from .qualification import QualificationError
from .repair_cycle_bootstrap import sha256_file
from .replay_workflow import run_directory
from .investigation_explanations import validate_assessments
from .fragment_requests import validate_request
from .investigation_selection import selected_proposal


def append_action(workspace: Path, run_id: str, request_path: Path, *, parent_sha256=None,
                  control_root: Path | None = None) -> dict:
    root = control_root or Path(__file__).resolve().parents[1]
    run = run_directory(workspace, run_id)
    lock = run/'investigation-actions.lock'
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise QualificationError('investigation action active or interrupted; inspect lock') from exc
    try:
        return _append(root, workspace, run_id, request_path, parent_sha256)
    except (KeyError, TypeError, ValueError, jsonschema.ValidationError) as exc:
        raise QualificationError('invalid investigation action or history contract') from exc
    finally:
        lock.rmdir()


def action_status(workspace: Path, run_id: str, *, control_root=None) -> dict:
    root = control_root or Path(__file__).resolve().parents[1]
    lock = run_directory(workspace, run_id)/'investigation-actions.lock'
    if lock.exists() or lock.is_symlink():
        raise QualificationError('action active or interrupted; inspect lock')
    try:
        result = _append(root, workspace, run_id, None, None, status_only=True)
    except (KeyError, TypeError, ValueError, jsonschema.ValidationError) as exc:
        raise QualificationError('invalid investigation action history contract') from exc
    if lock.exists():
        raise QualificationError('action started during status inspection')
    return result


def _append(root, workspace, run_id, request_path, parent, status_only=False):
    run = run_directory(workspace, run_id)
    snapshot = fragment_status(workspace, run_id, control_root=root)
    contract_path = run/'repair-cycle-input.json'
    contract = json.loads(contract_path.read_bytes())
    input_hash = sha256_file(contract_path)
    input_root = Path(contract['input_root']).resolve()
    consumed = {}

    def read_input(path):
        path = Path(path).absolute()
        if path.is_symlink() or not path.resolve().is_relative_to(input_root) or path.stat().st_size > 4194304:
            raise QualificationError('action inputs must be bounded files in the current input root')
        raw = path.read_bytes()
        consumed[path] = digest(raw)
        return json.loads(raw), digest(raw)

    request, request_hash = read_input(request_path) if not status_only else ({}, None)
    schema_raw = (root/'schemas/investigation-action.schema.json').read_bytes()
    validator = jsonschema.Draft202012Validator(json.loads(schema_raw))
    producer = digest(Path(__file__).read_bytes() + schema_raw +
                      Path(__file__).with_name('investigation_explanations.py').read_bytes() +
                      Path(__file__).with_name('investigation_selection.py').read_bytes() +
                      Path(__file__).with_name('helper_tree_binding.py').read_bytes() +
                      Path(__file__).with_name('helper_continuations.py').read_bytes() +
                      Path(__file__).with_name('groovy_body_navigation.py').read_bytes() +
                      Path(__file__).with_name('conversion_entry_navigation.py').read_bytes() +
                      Path(__file__).with_name('fragment_requests.py').read_bytes())
    directory = run/'investigation-actions'
    if directory.is_symlink():
        raise QualificationError('action history cannot be a symlink')
    history = sorted(directory.glob('*.json'))
    if len(history) >= 64 and not status_only:
        raise QualificationError('action history budget exhausted; preserve existing evidence')
    history_hashes = {}
    counts = {'awaiting_fragments': 0, 'assessed_unreviewed': 0, 'terminated_blocked': 0}
    evidence_by_hash = {}
    for number in range(1, snapshot['completed_rounds'] + 1):
        evidence_path = run/'investigation-v2'/f'{number:04d}.json'
        evidence_raw = evidence_path.read_bytes()
        evidence_by_hash[digest(evidence_raw)] = json.loads(evidence_raw)
    previous, last = None, None
    for index, path in enumerate(history, 1):
        if path.is_symlink() or path.name != f'{index:04d}.json':
            raise QualificationError('invalid action sequence')
        raw = path.read_bytes(); value = json.loads(raw)
        history_hashes[path] = digest(raw)
        validator.validate(value)
        if (value['sequence'] != index or value['parent_sha256'] != previous
                or value['run_id'] != run_id or value['input_sha256'] != input_hash
                or value['producer_sha256'] != producer or value['baseline_commit'] != contract['repository']['base_sha']):
            raise QualificationError('action history binding drift')
        if value['state'] == 'awaiting_fragments':
            selected_proposal(value['request'], read_input)
            if last and last['state'] == 'awaiting_fragments':
                raise QualificationError('action history replaced an unresolved pending action')
            if value['hypothesis_id'] != value['request']['hypothesis_id']:
                raise QualificationError('action history hypothesis identity drift')
        else:
            if not last or last['state'] != 'awaiting_fragments' or value['hypothesis_id'] != last['hypothesis_id']:
                raise QualificationError('action resolution has no matching pending hypothesis')
            if value['state'] == 'assessed_unreviewed':
                evidence = evidence_by_hash.get(value['request']['fragment_report_sha256'])
                if not evidence or evidence['request_sha256'] != last['request']['fragment_request']['sha256']:
                    raise QualificationError('historical assessment lacks matching fragment evidence')
                validate_assessments(value['request'], evidence)
            elif not value['request']['terminate_reason'].strip():
                raise QualificationError('historical termination has no meaningful reason')
        counts[value['state']] += 1
        previous, last = digest(raw), value
    if status_only:
        if (fragment_status(workspace, run_id, control_root=root) != snapshot
                or sha256_file(contract_path) != input_hash
                or sorted(directory.glob('*.json')) != history
                or any(p.is_symlink() or sha256_file(p) != h for p, h in history_hashes.items())
                or any(p.is_symlink() or sha256_file(p) != h for p, h in consumed.items())):
            raise QualificationError('action state changed during inspection')
        pending = last if last and last['state'] == 'awaiting_fragments' else None
        return {'run_id':run_id, 'parent_sha256':previous, 'records':len(history),
                'history_counts': counts,
                'state': last['state'] if last else 'not_started',
                'pending': {'hypothesis_id':pending['hypothesis_id'], 'purpose':pending['request']['purpose'],
                            'fragment_request':pending['request']['fragment_request']} if pending else None,
                'last_resolution':last['request'] if last and not pending else None,
                'fragment_resume':snapshot, 'allowed_files':[], 'automatic_mutation_authorized':False}
    if parent != previous:
        raise QualificationError('action requires exact previous action hash')
    if set(request) - {'selected_proposal'} == {'source_report', 'hypothesis_id', 'purpose', 'fragment_request'}:
        if len(history) >= 63:
            raise QualificationError('reserve the final history slot for assessment or blocked termination')
        if last and last['state'] == 'awaiting_fragments':
            raise QualificationError('assess the pending action before scheduling another')
        source, source_hash = read_input(request['source_report']['path'])
        if source_hash != request['source_report']['sha256']:
            raise QualificationError('source investigation hash drift')
        jsonschema.validate(source, json.loads((root/'schemas/localization-investigation-v2.schema.json').read_bytes()))
        if (source['run_id'] != run_id or source['input_sha256'] != input_hash
                or source['baseline_commit'] != contract['repository']['base_sha']):
            raise QualificationError('source investigation belongs to another input or baseline')
        matches = [h for h in source['budget'].get('hypothesis_schedule', {}).get('hypotheses', [])
                   if h['id'] == request['hypothesis_id']]
        if len(matches) != 1 or not isinstance(request['purpose'], str) or not 1 <= len(request['purpose']) <= 2000:
            raise QualificationError('select one existing hypothesis and a bounded distinguishing question')
        fragments, fragment_hash = read_input(request['fragment_request']['path'])
        if fragment_hash != request['fragment_request']['sha256']:
            raise QualificationError('fragment request binding drift')
        validate_request(fragments)
        selected_proposal(request, read_input, source=source, parent=previous, snapshot=snapshot)
        state, hypothesis = 'awaiting_fragments', matches[0]['id']
    elif (set(request) - {'explanation_assessments'} == {'outcome', 'observation', 'fragment_report_sha256'}):
        if not last or last['state'] != 'awaiting_fragments':
            raise QualificationError('assessment needs one pending action')
        if request['outcome'] not in ('supports', 'refutes', 'inconclusive') or not isinstance(request['observation'], str) or not 1 <= len(request['observation']) <= 4000:
            raise QualificationError('assessment requires bounded evidence interpretation')
        if not snapshot['parent_sha256'] or snapshot['parent_sha256'] != request['fragment_report_sha256']:
            raise QualificationError('assessment must cite the verified latest fragment report')
        evidence_path = run/'investigation-v2'/f"{snapshot['completed_rounds']:04d}.json"
        evidence = json.loads(evidence_path.read_bytes())
        if evidence['request_sha256'] != last['request']['fragment_request']['sha256']:
            raise QualificationError('fragment evidence does not execute the pending request')
        validate_assessments(request, evidence)
        state, hypothesis = 'assessed_unreviewed', last['hypothesis_id']
    elif set(request) - {'disposition'} == {'terminate_reason'}:
        if not last or last['state'] != 'awaiting_fragments':
            raise QualificationError('termination requires a pending action')
        if not isinstance(request['terminate_reason'], str) or not 1 <= len(request['terminate_reason'].strip()) <= 4000:
            raise QualificationError('termination requires a bounded non-empty reason')
        if request.get('disposition', 'insufficient_evidence') not in ('insufficient_evidence', 'baseline_not_applicable'):
            raise QualificationError('unsupported caller termination disposition')
        state, hypothesis = 'terminated_blocked', last['hypothesis_id']
    else:
        raise QualificationError('unsupported investigation action fields')
    if fragment_status(workspace, run_id, control_root=root) != snapshot or sha256_file(contract_path) != input_hash:
        raise QualificationError('investigation changed during action preparation')
    if any(p.is_symlink() or sha256_file(p) != h for p, h in consumed.items()):
        raise QualificationError('action input changed during preparation')
    if sorted(directory.glob('*.json')) != history or any(p.is_symlink() or sha256_file(p) != h for p, h in history_hashes.items()):
        raise QualificationError('action history changed during preparation')
    report = {'schema_version':'cirrodata.investigation-action/v1','run_id':run_id,
              'input_sha256':input_hash,'baseline_commit':contract['repository']['base_sha'],
              'producer_sha256':producer,'parent_sha256':previous,'sequence':len(history)+1,
              'request_sha256':request_hash,'request':request,'state':state,'hypothesis_id':hypothesis,
              'selection_source':'explicit_caller_request','allowed_files':[], 'required_tests':[],
              'automatic_mutation_authorized':False,'root_cause_confirmed':False}
    validator.validate(report)
    directory.mkdir(exist_ok=True)
    output = directory/f'{len(history)+1:04d}.json'
    raw = (json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    publish_report(output,raw)
    return {'report_path':str(output),'sha256':digest(raw),'report':report}
