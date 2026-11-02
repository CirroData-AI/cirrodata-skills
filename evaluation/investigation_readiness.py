"""Evaluator-only draft provenance and replay readiness; never prediction input."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.check_output(['git','-C',str(repo),*args])


def audit_drafts(lock: dict, review: dict, repositories: dict[str, Path]) -> dict:
    if review.get('format') != 'evaluator-responsibility-review/v1' or review.get('prediction_input') is not False or review.get('historical_patch_used') is not False:
        raise ValueError('review isolation policy invalid')
    expected = {c['case_id']:c for c in lock['cases']}
    seen, results = set(), []
    for case in review['cases']:
        cid = case['case_id']
        if cid in seen or cid not in expected:
            raise ValueError('duplicate or unknown review case')
        seen.add(cid)
        entry = expected[cid]
        if case['baseline_commit'] != entry['baseline_commit'] or case['input_sha256'] != entry['sha256']:
            raise ValueError('label baseline/input binding drift')
        if any(case.get(k) is not False for k in ('metric_eligible','human_approved','root_cause_confirmed')):
            raise ValueError('draft v1 cannot confer approval or metric eligibility')
        citations = case['citations']
        baseline = case['baseline_commit']
        repo = repositories.get(baseline)
        if citations and repo is None:
            raise ValueError('explicit exact-baseline repository required for draft citations')
        for cite in citations:
            path = PurePosixPath(cite['path'])
            if path.is_absolute() or '..' in path.parts or '\\' in cite['path']:
                raise ValueError('unsafe citation path')
            tree = git(repo,'ls-tree','-z',baseline,'--',cite['path']).split(b'\0')[0]
            metadata, separator, name = tree.partition(b'\t')
            fields = metadata.split()
            if not separator or name.decode() != cite['path'] or fields[0] not in (b'100644',b'100755') or fields[2].decode() != cite['blob_id']:
                raise ValueError('citation tree/blob binding drift')
            raw = git(repo,'cat-file','blob',cite['blob_id'])
            lines = raw.decode('utf-8').splitlines(keepends=True)
            start, end = cite['start_line'], cite['end_line']
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
                raise ValueError('citation range invalid')
            excerpt = ''.join(lines[start-1:end])
            if excerpt != cite['excerpt'] or hashlib.sha256(excerpt.encode()).hexdigest() != cite['excerpt_sha256']:
                raise ValueError('citation source excerpt drift')
        results.append({'case_id':cid, 'source_citations_verified':len(citations),
                        'independent_label':'pending', 'metric_eligible':False})
    if seen != set(expected):
        raise ValueError('review inventory incomplete')
    return {'status':'blocked', 'reason':'independent_labels_and_domain_coverage_incomplete',
            'cases':results, 'verified_citations':sum(c['source_citations_verified'] for c in results),
            'approved_labels':0, 'responsibility_recall':None, 'held_out_claim':False}


def replay_preflight(control: Path, lock: dict, repositories: dict[str, Path]) -> dict:
    blockers = []
    commit = git(control,'rev-parse','HEAD').decode().strip()
    if git(control,'status','--porcelain','--untracked-files=all'):
        blockers.append('control_worktree_not_clean')
    for baseline in sorted({c['baseline_commit'] for c in lock['cases']}):
        repo = repositories.get(baseline)
        if repo is None:
            blockers.append('missing_explicit_checkout:'+baseline)
        elif git(repo,'rev-parse','HEAD').decode().strip() != baseline or git(repo,'status','--porcelain','--untracked-files=all'):
            blockers.append('source_checkout_not_clean_exact:'+baseline)
    return {'control_commit':commit,'status':'blocked' if blockers else 'ready_for_read_only_replay',
            'blockers':blockers,'quality_acceptance':'not_evaluated','execution_authorized':False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', action='append', default=[], help='exact commit=explicit checkout')
    args = parser.parse_args()
    repos = {}
    for item in args.repo:
        commit, path = item.split('=',1)
        if commit in repos:
            raise ValueError('duplicate baseline mapping')
        repos[commit] = Path(path)
    lock = json.loads((ROOT/'evaluation/global-investigation-v1/input-lock.json').read_bytes())
    review = json.loads((ROOT/'evaluation/global-investigation-labels-v1/responsibility-review.json').read_bytes())
    print(json.dumps({'label_audit':audit_drafts(lock,review,repos),
                      'replay_preflight':replay_preflight(ROOT,lock,repos)},indent=2))


if __name__ == '__main__':
    main()
