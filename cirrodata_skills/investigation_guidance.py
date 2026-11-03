"""Read-only next-step guidance derived from a verified investigation journal."""
from __future__ import annotations

import json
import shlex
from pathlib import Path

from .investigation_cycle import action_status
from .qualification import QualificationError
from .repair_cycle_bootstrap import sha256_file
from .replay_workflow import run_directory


def investigation_guidance(workspace: Path, run_id: str, *, control_root=None) -> dict:
    status = action_status(workspace, run_id, control_root=control_root)
    prefix = ['cirrodata-skills', 'replay']
    common = ['--workspace', str(workspace), '--run-id', run_id]
    resume = status['fragment_resume']
    pending = status['pending']
    guidance = {'read_only': True, 'automatic_execution': False,
                'action_parent_sha256': status['parent_sha256'],
                'fragment_parent_sha256': resume['parent_sha256'],
                'command': '', 'required_tests': [], 'allowed_files': []}
    if pending:
        latest = None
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
    else:
        guidance.update(step='select_explicit_question', requires_caller_input=True,
                        reason='Select an existing generated proposal or prepare an explicit bounded action; previous assessments remain unreviewed.')
    if action_status(workspace, run_id, control_root=control_root) != status:
        raise QualificationError('investigation changed while preparing recovery guidance')
    return {**status, 'next_step': guidance}
