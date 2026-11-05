"""Append a new paired development packet from explicit existing frozen archives."""
import argparse
import hashlib
import json
from pathlib import Path

from cirrodata_skills.repair_cycle_bootstrap import atomic_write
from evaluation.paired_review import prepare_paired_review
from evaluation.investigation_quality import evaluate

ROOT=Path(__file__).resolve().parents[2]
PACKET=ROOT/'evaluation/global-investigation-labels-v4'
CURRENT=ROOT/'evaluation/evidence/0.18.0/clean-cea00d7-v1/investigation'
OLD=ROOT/'evaluation/evidence/0.18.0/old-control-0d6317b-v1'
EXT=ROOT/'evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'


def ref(path):
    return {'path':str(path.relative_to(ROOT)), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def build(output):
    output=output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError('paired output must be inside source-only evaluator workspace')
    output.mkdir(parents=True,exist_ok=False)
    summary=PACKET/'review-submissions/2026-11-05-summary-v6.json'
    packet=json.loads((PACKET/'review-packet.json').read_bytes())
    original=json.loads((ROOT/'evaluation/global-investigation-v1/input-lock.json').read_bytes())
    ids={row['case_id'] for row in original['cases']}
    arms={name:{'format':'investigation-evaluation-arm/v1','arm':name,'cases':{}}
          for name in ('baseline','candidate')}
    for case in packet['cases']:
        cid=case['case_id']
        raw=ROOT/('evaluation/global-investigation-v1/inputs' if cid in ids else
                  'evaluation/global-investigation-v2/inputs')/(cid+'.yaml')
        for arm in arms:
            current=arm=='candidate'
            base=CURRENT if current else OLD if cid in ids else EXT
            report=base/(cid+'.report.json'); contract=base/(cid+'.contract.json'); result=base/(cid+'.result.json')
            # Missing original contracts are disclosed, not reconstructed from a
            # newer run or a report hash. The original report is still retained.
            outcome='report_produced' if report.exists() and contract.exists() else 'blocked' if contract.exists() and result.exists() else 'unavailable'
            arms[arm]['cases'][cid]={'control_commit':'cea00d731769497beb62074000bffdd2da279ecb' if current else
                original['control_commit'] if cid in ids else '5211c4bfa30425d2d0eb6ac13e0f253632ff5457',
                'input':ref(raw),'contract':ref(contract) if contract.exists() else None,
                'report':ref(report) if report.exists() else None,'result':ref(result) if result.exists() else None,
                'outcome':outcome, 'provenance':{'summary':ref(base/'summary.json'),
                    'inventory':ref(base/('provenance.json' if base==EXT else 'inventory.json'))}}
    for name,value in arms.items():atomic_write(output/(name+'.json'),value)
    baseline,candidate=ref(output/'baseline.json'),ref(output/'candidate.json')
    work=prepare_paired_review(ROOT,PACKET,summary,ref(summary)['sha256'],baseline,candidate)
    atomic_write(output/'review-work.json',work)
    result=evaluate(ROOT,PACKET,summary,ref(summary)['sha256'],baseline,candidate,
        ref(ROOT/'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(ROOT/'evaluation/global-investigation-v1/input-lock.json'))
    atomic_write(output/'quality.json',result)
    print(json.dumps({'output':str(output),'attempts':len(work['cases']),'quality_status':result['status'],
                      'metrics_calculated':result['quality_metrics_calculated']}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    build(parser.parse_args().output)
