"""Materialize a selected generated question for the existing read-only cycle."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path,PurePosixPath
from .investigation_session import fragment_status,publish_report
from .localization_investigation import git_output
from .qualification import QualificationError,validate_document
from .repair_cycle_bootstrap import sha256_file
from .replay_workflow import run_directory
from .fragment_requests import validate_request, MATCH_VERSION

def prepare_proposal(workspace: Path, run_id: str, source_path: Path, source_sha256: str,
                     proposal_id: str, *, control_root: Path | None = None) -> dict:
    try:
        return _prepare_proposal(workspace, run_id, source_path, source_sha256, proposal_id,
                                 control_root=control_root)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise QualificationError('invalid generated proposal or unavailable bound input') from exc


def _prepare_proposal(workspace: Path, run_id: str, source_path: Path, source_sha256: str,
                      proposal_id: str, *, control_root: Path | None = None) -> dict:
    root=control_root or Path(__file__).resolve().parents[1]
    snapshot=fragment_status(workspace,run_id,control_root=root)
    run=run_directory(workspace,run_id)
    contract_path=run/'repair-cycle-input.json'
    input_hash=sha256_file(contract_path)
    contract=json.loads(contract_path.read_bytes())
    input_root=Path(contract['input_root']).resolve()
    source_path=source_path.absolute()
    if (source_path.is_symlink() or not source_path.resolve().is_relative_to(input_root)
            or source_path.stat().st_size>4194304 or sha256_file(source_path)!=source_sha256):
        raise QualificationError('proposal source must be hash-bound inside the current input root')
    if not re.fullmatch(r'[a-f0-9]{64}',proposal_id):
        raise QualificationError('invalid generated proposal ID')
    source=validate_document(root,source_path,'localization-investigation-v2.schema.json')
    baseline=contract['repository']['base_sha']
    if source['run_id']!=run_id or source['input_sha256']!=input_hash or source['baseline_commit']!=baseline:
        raise QualificationError('proposal belongs to another run, input or baseline')
    schedule=source['budget'].get('hypothesis_schedule',{})
    matches=[p for p in schedule.get('query_proposals',[]) if p.get('id')==proposal_id]
    continuation=None
    if not matches:
        from .investigation_feedback import hypothesis_feedback
        continuation=hypothesis_feedback(workspace,run_id,source_path,source_sha256,control_root=root)
        matches=[p for p in continuation['continuation_proposals'] if p['id']==proposal_id]
    if len(matches)!=1:
        raise QualificationError('select exactly one existing generated proposal')
    proposal=matches[0]
    generated_id = proposal_id
    payload={k:v for k,v in proposal.items() if k!='id'}
    if hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=proposal_id:
        raise QualificationError('generated proposal content drift')
    hypotheses=[h for h in schedule.get('hypotheses',[]) if h['id']==proposal['hypothesis_id']]
    evidence_target = {'path': proposal['path'], 'blob_id': proposal['blob_id']}
    # A regenerated helper continuation is owned by its observed test's
    # hypothesis. The new target still passes exact baseline tree validation.
    if continuation is not None and proposal.get('question_kind') in (
            'inspect_fragment_test_helper', 'inspect_fragment_helper_delegation', 'inspect_fragment_helper_callee'):
        evidence_target = proposal.get('continuation_anchor', evidence_target)
    if (len(hypotheses)!=1 or hypotheses[0]['evidence_sha256']!=proposal['hypothesis_evidence_sha256']
            or hashlib.sha256(json.dumps(hypotheses[0]['evidence'],sort_keys=True,separators=(',',':')).encode()).hexdigest()!=hypotheses[0]['evidence_sha256']
            or hypotheses[0]['editable'] is not False or hypotheses[0]['status']!='unconfirmed'
            or not any(e['path']==evidence_target['path'] and e['blob_id']==evidence_target['blob_id']
                       for e in hypotheses[0]['evidence'])
            or proposal['automatic_execution'] is not False or proposal['root_cause_confirmed'] is not False):
        raise QualificationError('proposal lacks matching unconfirmed hypothesis evidence')
    if not isinstance(proposal['purpose'],str) or not 1<=len(proposal['purpose'])<=2000:
        raise QualificationError('proposal distinguishing question invalid')
    fragments=proposal['fragment_request']
    unbound = proposal.get('requires_tree_binding') is True
    try:
        if unbound:
            from .helper_tree_binding import validate_navigation
            validate_navigation(proposal)
            line_mode = fragments.get('schema_version') != MATCH_VERSION
        else:
            line_mode = validate_request(fragments)
    except QualificationError as exc:
        raise QualificationError('invalid generated proposal fragment request') from exc
    if len(fragments['fragments'])!=1:
        raise QualificationError('generated proposal must select one bounded fragment')
    fragment=fragments['fragments'][0]
    pure=PurePosixPath(fragment['path'])
    if (pure.is_absolute() or '..' in pure.parts
            or '\\' in fragment['path'] or fragment['path']!=proposal['path']
            or type(fragment['length']) is not int or not 1<=fragment['length']<=16384
            or not isinstance(fragment['terms'],list) or not 1<=len(fragment['terms'])<=8
            or any(not isinstance(t,str) or not t.isidentifier() or len(t)>80 for t in fragment['terms'])):
        raise QualificationError('generated fragment range or symbols invalid')
    tree=git_output(Path(contract['repository']['path']),'ls-tree','-z',baseline,'--',fragment['path']).split(b'\0')[0]
    metadata,separator,name=tree.partition(b'\t');fields=metadata.split()
    if (not separator or len(fields)!=3 or fields[0] not in (b'100644',b'100755')
            or name.decode()!=fragment['path']):
        raise QualificationError('proposal source tree/blob mismatch')
    if unbound:
        from .helper_tree_binding import materialize_navigation
        proposal = materialize_navigation(proposal, fields[2].decode(), baseline)
        proposal_id = proposal['id']
        fragments = proposal['fragment_request']; fragment = fragments['fragments'][0]
        line_mode = validate_request(fragments)
    if (fields[2].decode()!=proposal['blob_id']
            or ((line_mode or fragments.get('schema_version') == MATCH_VERSION)
                and fragment['blob_id'] != proposal['blob_id'])):
        raise QualificationError('proposal source tree/blob mismatch')
    if (sha256_file(source_path)!=source_sha256 or sha256_file(contract_path)!=input_hash
            or fragment_status(workspace,run_id,control_root=root)!=snapshot):
        raise QualificationError('proposal inputs or history changed during preparation')
    if continuation is not None:
        from .investigation_cycle import action_status
        current=action_status(workspace,run_id,control_root=root)
        if (current['parent_sha256']!=continuation['action_parent_sha256']
                or current['fragment_resume']['parent_sha256']!=continuation['fragment_parent_sha256']
                or current['pending'] is not None):
            raise QualificationError('continuation history changed during preparation')
    directory=input_root/'investigation-proposals'
    if directory.is_symlink():raise QualificationError('proposal directory cannot be a symlink')
    directory.mkdir(exist_ok=True)
    output=directory/generated_id
    try:output.mkdir()
    except FileExistsError as exc:raise QualificationError('proposal already materialized; preserve existing requests') from exc
    fragment_path=output/'fragments.json'
    # Keep the exact selected question and its evidence/parent bindings, rather
    # than treating a feedback-derived question as part of the old prediction.
    publish_report(output/'proposal.json',(json.dumps(proposal,indent=2)+'\n').encode())
    raw=(json.dumps(fragments,indent=2)+'\n').encode();publish_report(fragment_path,raw)
    request={'source_report':{'path':str(source_path),'sha256':source_sha256},
             'hypothesis_id':proposal['hypothesis_id'],'purpose':proposal['purpose'],
             'fragment_request':{'path':str(fragment_path),'sha256':hashlib.sha256(raw).hexdigest()},
             'selected_proposal':{'path':str(output/'proposal.json'),
                                  'sha256':sha256_file(output/'proposal.json')}}
    action_path=output/'action.json'
    publish_report(action_path,(json.dumps(request,indent=2)+'\n').encode())
    if sha256_file(source_path)!=source_sha256:
        raise QualificationError('source changed after materialization; generated requests remain stale and must not execute')
    return {'proposal_id':proposal_id,'hypothesis_id':proposal['hypothesis_id'],
            **({'navigation_proposal_id':generated_id, 'binding_metadata':proposal['binding_metadata']} if unbound else {}),
            'action_request':str(action_path),'fragment_request':str(fragment_path),
            'selection_source':'explicit_caller_selection_of_generated_question',
            'allowed_files':[],'required_tests':[],'automatic_mutation_authorized':False}
