"""Read-only next-step guidance derived from a verified investigation journal."""
from __future__ import annotations

import json
import shlex
from pathlib import Path

from .investigation_cycle import action_status
from .qualification import QualificationError
from .repair_cycle_bootstrap import sha256_file
from .replay_workflow import run_directory


def investigation_guidance(workspace: Path, run_id: str, *, control_root=None,
                           source_path: Path | None = None, source_sha256: str | None = None) -> dict:
    status = action_status(workspace, run_id, control_root=control_root)
    prefix = ['cirrodata-skills', 'replay']
    common = ['--workspace', str(workspace), '--run-id', run_id]
    resume = status['fragment_resume']
    pending = status['pending']
    latest = None
    guidance = {'read_only': True, 'automatic_execution': False,
                'action_parent_sha256': status['parent_sha256'],
                'fragment_parent_sha256': resume['parent_sha256'],
                'command': '', 'required_tests': [], 'allowed_files': []}
    if pending:
        if resume['completed_rounds']:
            path = run_directory(workspace, run_id)/'investigation-v2'/f"{resume['completed_rounds']:04d}.json"
            if path.is_symlink() or sha256_file(path) != resume['parent_sha256']:
                raise QualificationError('fragment changed while preparing recovery guidance')
            latest = json.loads(path.read_bytes())
        resolution = prefix + ['investigation-action'] + common + ['--request', '<caller-input-json>',
                                                                    '--parent-sha256', status['parent_sha256']]
        guidance['blocked_termination'] = {
            'request_template': {'terminate_reason': '<specific reason this action cannot proceed>'},
            'command_template': shlex.join(resolution), 'requires_caller_input': True}
        if latest and latest['request_sha256'] == pending['fragment_request']['sha256']:
            guidance.update(step='assess_existing_fragments',
                            request_template={'outcome': 'inconclusive',
                                              'observation': '<caller interpretation and remaining counterevidence>',
                                              'fragment_report_sha256': resume['parent_sha256']},
                            command_template=shlex.join(resolution), requires_caller_input=True)
        elif resume['status'] == 'budget_exhausted':
            guidance.update(step='blocked_read_budget', requires_caller_input=True,
                            reason='No matching latest fragment evidence; preserve the action and terminate with a reason or review existing evidence. Do not reset the budget.')
        else:
            command = prefix + ['inspect-fragments'] + common + ['--request', pending['fragment_request']['path']]
            if resume['parent_sha256']:
                command += ['--parent-sha256', resume['parent_sha256']]
            guidance.update(step='read_pending_fragments', command=shlex.join(command),
                            requires_caller_input=False)
    elif resume['status']=='budget_exhausted':
        guidance.update(step='review_existing_evidence',requires_caller_input=True,
                        reason='The read budget is exhausted; do not schedule new reads or reset the ledger.')
    else:
        guidance.update(step='select_explicit_question', requires_caller_input=True,
                        reason='Select an existing generated proposal or prepare an explicit bounded action; previous assessments remain unreviewed.')
    feedback={}
    if (source_path is None)!=(source_sha256 is None):
        raise QualificationError('feedback requires both source report and explicit SHA-256')
    if source_path is not None:
        from .investigation_feedback import hypothesis_feedback
        value=hypothesis_feedback(workspace,run_id,source_path,source_sha256,control_root=control_root)
        if (value['action_parent_sha256']!=status['parent_sha256']
                or value['fragment_parent_sha256']!=resume['parent_sha256']):
            raise QualificationError('feedback snapshot differs from recovery guidance')
        feedback={'hypothesis_feedback':value}
        if not pending and resume['status']!='budget_exhausted':
            guidance.update(step='review_hypothesis_feedback',requires_caller_input=True,
                            reason='Review caller assessments and fragment-grounded continuation proposals, then explicitly choose a question; no root cause is approved.')
        from .investigation_summary import summarize
        summary=summarize(status,value,guidance,workspace=workspace,run_id=run_id,
            source_path=source_path,source_sha256=source_sha256,latest=latest)
        if summary['state'].endswith('_by_caller'):
            guidance.update(step='stopped_by_caller',command='',reason=summary['reason'],requires_caller_input=True)
        import jsonschema
        root=control_root or Path(__file__).resolve().parents[1]
        jsonschema.validate(summary,json.loads((root/'schemas/investigation-summary.schema.json').read_bytes()))
        feedback['investigation_summary']=summary
    if action_status(workspace, run_id, control_root=control_root) != status:
        raise QualificationError('investigation changed while preparing recovery guidance')
    return {**status, **feedback, 'next_step': guidance}
