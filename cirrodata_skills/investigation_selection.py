"""Historical generated-question identity, separate from reconstructed reviews."""
import hashlib
import json

from .qualification import QualificationError


def selected_proposal(request, read_input, *, source=None, parent=None, snapshot=None):
    reference = request.get('selected_proposal')
    if reference is None:
        return None  # An explicit manual action has no generated proposal ID.
    proposal, actual = read_input(reference['path'])
    payload = {k: v for k, v in proposal.items() if k != 'id'}
    identity = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    fragment_sha = hashlib.sha256((json.dumps(proposal['fragment_request'], indent=2) + '\n').encode()).hexdigest()
    if (actual != reference['sha256'] or proposal['id'] != identity
            or proposal['hypothesis_id'] != request['hypothesis_id']
            or proposal['purpose'] != request['purpose']
            or fragment_sha != request['fragment_request']['sha256']
            or proposal['automatic_execution'] is not False or proposal['root_cause_confirmed'] is not False):
        raise QualificationError('historical selected proposal binding drift')
    if 'unbound_proposal' in proposal:
        from .helper_tree_binding import materialize_navigation
        expected = materialize_navigation(proposal['unbound_proposal'], proposal['blob_id'],
                                           proposal['binding_metadata']['baseline_commit'])
        if proposal != expected:
            raise QualificationError('prepared navigation differs from selected metadata question')
    if source is not None:
        hypotheses = source['budget']['hypothesis_schedule']['hypotheses']
        owners = [h for h in hypotheses if h['id'] == proposal['hypothesis_id']]
        if len(owners) != 1 or owners[0]['evidence_sha256'] != proposal['hypothesis_evidence_sha256']:
            raise QualificationError('selected proposal lacks source hypothesis evidence')
        continuation = proposal.get('continuation_binding')
        if ('binding_metadata' in proposal
                and proposal['binding_metadata']['baseline_commit'] != source['baseline_commit']):
            raise QualificationError('prepared navigation belongs to another baseline')
        if continuation is not None and continuation != {
                'source_report_sha256': request['source_report']['sha256'],
                'action_parent_sha256': parent, 'fragment_parent_sha256': snapshot['parent_sha256']}:
            raise QualificationError('selected continuation parent binding drift')
    return proposal['id']
