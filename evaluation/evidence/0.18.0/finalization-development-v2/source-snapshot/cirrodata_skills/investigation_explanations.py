"""Evidence-cited caller explanation assessments; never independent truth."""
from .qualification import QualificationError

EXPLANATIONS = ('entry_or_guard_owns_behavior', 'declared_target_owns_behavior',
                'different_runtime_path_or_missing_contract')
STATES = ('supported_by_caller', 'contradicted_by_caller', 'unknown')


def validate_assessments(request, evidence):
    rows = request.get('explanation_assessments', [])
    if not isinstance(rows, list) or not 0 <= len(rows) <= 3:
        raise QualificationError('explanation assessments must be a bounded list')
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or set(row) !=
                {'explanation_id', 'state', 'reason', 'fragment_index', 'excerpt_sha256'}):
            raise QualificationError('explanation assessment fields are invalid')
        explanation = row['explanation_id']
        index = row['fragment_index']
        if (explanation not in EXPLANATIONS or explanation in seen or row['state'] not in STATES
                or not isinstance(row['reason'], str) or not 1 <= len(row['reason'].strip()) <= 2000
                or type(index) is not int or not 0 <= index < len(evidence['fragments'])):
            raise QualificationError('explanation assessment identity, reason or fragment is invalid')
        if row['excerpt_sha256'] != evidence['fragments'][index]['excerpt_sha256']:
            raise QualificationError('explanation assessment excerpt binding drift')
        seen.add(explanation)


def explanation_summary(events):
    """Retain contradictory interpretations instead of silently selecting latest."""
    result = []
    for explanation in EXPLANATIONS:
        history = [{'action_sha256': event['action_sha256'],
                    'fragment_report_sha256': event['fragment_report_sha256'], **row}
                   for event in events for row in event.get('explanation_assessments', [])
                   if row['explanation_id'] == explanation]
        states = {row['state'] for row in history}
        result.append({'explanation_id': explanation, 'history': history,
                       'status': 'conflicting_caller_assessments' if len(states - {'unknown'}) > 1 else
                                 'caller_assessment_requires_review' if history else 'not_assessed',
                       'automatic_rejection': False, 'independent_review': False})
    return result
