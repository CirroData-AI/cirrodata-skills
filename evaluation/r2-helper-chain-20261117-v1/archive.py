"""Archive both bounded snapshots, raw reads, costs and the final decision once."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,value):
    with path.open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
protocol=json.loads((HERE/'protocol.json').read_text())
comparison=json.loads((HERE/'comparison.json').read_text())
followup=json.loads((HERE/'followup-comparison.json').read_text())
all_costs=[];snapshots=[]
for out in (HERE/'candidate-1',HERE):
    candidate=json.loads((out/'candidate.json').read_text());control=Path(candidate['control']);run=control.parent
    assert not subprocess.check_output(['git','-C',str(control),'status','--porcelain'])
    for name,digest in candidate['sha256'].items():
        assert sha(control/name)==digest
        if out==HERE:assert sha(ROOT/name)==digest
    for phase in ('indexes-replay','tests','gates'):
        completed=json.loads((run/phase/'completed.json').read_text())
        assert completed['candidate_commit']==candidate['commit']
        shutil.copytree(run/phase,out/'checks'/phase)
    log=(out/'checks/tests/tests.log').read_text();match=re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK',log)
    assert match,log[-2000:]
    files=[]
    for path in sorted((out/'checks/indexes-replay/replay/reports').glob('*.report.json')):
        report=json.loads(path.read_text());b=report['budget'];catalog=b['helper_declaration_catalog']
        reference=ROOT/'evaluation/context-selection-20261117-v1/candidate-2/checks/indexes-replay/replay/reports'/path.name
        files.append(dict(case_id=report['run_id'],source_bytes=b['inspected_bytes'],
            source_reads=b['inspected_files'],golden_bytes_included=b['golden_bytes'],
            loaded_index_metadata_bytes=b['native_companions']['shared_metadata_bytes'],
            catalog_entries=len(catalog['declarations']),catalog_retained_bytes=catalog['retained_bytes'],
            catalog_truncated=catalog['truncated'],serialized_report_bytes=path.stat().st_size,
            serialized_report_bytes_delta=path.stat().st_size-reference.stat().st_size,report_sha256=sha(path)))
    costs=dict(candidate_commit=candidate['commit'],first_pass_attempts=len(files),cases=files,
        source_bytes=sum(r['source_bytes'] for r in files),
        loaded_index_metadata_bytes=sum(r['loaded_index_metadata_bytes'] for r in files),
        new_catalog_output_bytes=sum(r['catalog_retained_bytes'] for r in files),
        unit_tests=int(match[1]),unit_seconds=float(match[2]))
    assert costs['first_pass_attempts']==20 and costs['source_bytes']==4781545
    all_costs.append(costs)
    decision=dict(candidate_commit=candidate['commit'],engineering_checks_passed=True,tests_passed=int(match[1]),
        first_pass_complete_hits=7,first_pass_denominator=9,lost_hits=0,noise=[39,84],
        accepted_for_development=out==HERE,
        reason=('Final helper declaration signature and formal metadata verified; independent semantic coverage still unreviewed'
                if out==HERE else 'First-pass and engineering checks passed, but real helper read revealed empty declaration signature hash and lost formals; superseded by second snapshot'),
        release_ready=False)
    save(out/'decision.json',decision);snapshots.append(decision)

locations={'baseline':Path('/private/tmp/cirrodata-r2-helper-20261117/baseline-followup'),
           'candidate-1':Path('/private/tmp/cirrodata-r2-helper-20261117/candidate-followup'),
           'final':Path('/private/tmp/cirrodata-r2-helper-20261117-c2/followup')}
for name,path in locations.items():shutil.copytree(path,HERE/'followup'/name)
for names in [('baseline','candidate-1','final')]:
    initialized=sum(json.loads((locations[n]/'summary.json').read_text())['initial_git_bytes'] for n in names)
first_pass_bytes=sum(r['source_bytes'] for r in all_costs)
followup_git=sum(r['followup_git_bytes'] for r in followup['arms'])
cache=sum(r['followup_cache_bytes'] for r in followup['arms'])
costs=dict(format='r2-total-execution-costs/v1',unique_fixed_cases=20,
    frozen_first_pass_prediction_attempts=40,followup_initializations=3,total_initial_investigations=43,
    first_pass_source_bytes=first_pass_bytes,followup_initialization_source_bytes=initialized,
    followup_fragment_git_bytes=followup_git,followup_fragment_cache_bytes=cache,
    total_investigation_source_bytes=first_pass_bytes+initialized+followup_git,
    returned_fragment_bytes=sum(r['returned_excerpt_bytes'] for r in followup['arms']),
    source_bytes_without_successful_report=0,index_rebuilds=0,diagnostic_Doris_predictions=0,
    source_cost_includes_golden=True,
    output_catalog_bytes_reported=True,metadata_scope='loaded symbols/files metadata; index validation hashing IO not reclassified as source body reads',
    setup_scope='existing bound indexes reused; control checkout setup and synthetic unit fixtures excluded from Doris prediction source bytes',
    snapshots=all_costs,followup_arms=followup['arms'],first_pass_and_followup_separated=True)
save(HERE/'execution-costs.json',costs)
finished=datetime.datetime.now(datetime.timezone.utc)
started=datetime.datetime.fromisoformat(protocol['locked_utc'])
status=dict(format='r2-current-state/v1',status='bounded_development_complete_independent_coverage_pending',
    base_commit=protocol['base_commit'],candidate_commit=comparison['candidate_commit'],
    first_pass=dict(complete_hits=7,denominator=9,new_hits=0,lost_hits=0,noise=[39,84],unclassified_selected=0,
        all20_ordered_context_and_cost_equal=True,source_bytes_all20=4781545),
    followup=dict(helper_declaration_observed=True,written_execution_and_comparison_calls_observed=True,
        runtime_verified=False,independent_coverage='pending',not_counted_as_initial_8_of_9=True,
        noise_classification='separate_pending_not_first_pass_gate',fresh_process_resume_passed=True),
    snapshots=snapshots,behavior_snapshots_used=2,behavior_snapshots_limit=2,
    further_behavior_candidate_started=False,unit_tests_passed=snapshots[-1]['tests_passed'],
    engineering_gates_passed=True,formal_thresholds_changed=False,release_ready=False,version='0.17.0',
    independent_tracks='parallel_nonblocking_for_development',
    completed_reviews_reused=['five_context_classifications','62746_three_frozen_historical_arms'],
    private_62746_labels_read=False,new_cases=0,Doris_runtime_started=False,
    finished_utc=finished.isoformat(),wall_upper_bound_seconds=(finished-started).total_seconds(),
    active_hour_limit=8,next_action='Consume genuine independent domain/coverage/usefulness results in one consolidated release-gap decision; do not repeat completed reviews or add an automatic third behavior snapshot')
assert status['wall_upper_bound_seconds']<=8*3600
save(HERE/'status.json',status)
print(json.dumps(status,ensure_ascii=False,indent=2))
