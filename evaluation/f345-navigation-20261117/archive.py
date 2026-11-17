"""Seal the single behavior snapshot, all attempts, exact internal package and costs."""
import datetime,hashlib,json,re,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
 with p.open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
c=load(HERE/'candidate.json');p=load(HERE/'protocol.json');x=load(HERE/'comparison.json');f=load(HERE/'followup-comparison.json')
control=Path(c['control']);run=control.parent
assert x['initial_objective_met'] and f['execution_SQL_formal_and_actual_callee_body_newly_observed']
assert load(run/'package/completed.json')['candidate_commit']==c['commit']
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
for name,h in c['sha256'].items():assert sha(control/name)==sha(ROOT/name)==h
for phase in ('gates','indexes-replay'):
 assert load(run/phase/'completed.json')['candidate_commit']==c['commit']
 shutil.copytree(run/phase,HERE/'checks'/phase)
for name in ('followup','followup-executions','ci-components'):shutil.copytree(run/name,HERE/name)
for name in ('ci-components.log','ci-components-execution.json'):shutil.copy2(run/name,HERE/name)
assert load(run/'ci-components-execution.json')['returncode']==0
out=HERE/'package';out.mkdir()
for name in ('dist','investigation'):
 shutil.copytree(run/'package'/name,out/name,ignore=shutil.ignore_patterns('.git','__pycache__'))
subprocess.run(['git','-C',str(run/'package/investigation/synthetic-repo'),'bundle','create',str(out/'investigation/synthetic-fixture.bundle'),'--all'],check=True)
for source in (run/'package').iterdir():
 if source.is_file():shutil.copy2(source,out/source.name)
logs=HERE/'prefreeze-diagnostics';logs.mkdir()
for source in Path('/private/tmp').glob('cirrodata-f345*.log'):shutil.copy2(source,logs/source.name)
tests=load(out/'test-result.json');probe=load(out/'investigation/result.json');arms=f['arms']
now=datetime.datetime.now(datetime.timezone.utc);elapsed=(now-datetime.datetime.fromisoformat(p['locked_utc'])).total_seconds();assert elapsed<12*3600
save(HERE/'execution-costs.json',{'format':'f345-all-attempt-costs/v1','fixed_prediction_attempts':20,'followup_initializations':4,
 'new_source_bytes_fixed20':x['source_bytes_all20'],'followup_initial_source_bytes':sum(a['initial_git_bytes'] for a in arms),
 'followup_git_bytes':sum(a['git_bytes'] for a in arms),'followup_cache_bytes':sum(a['cache_bytes'] for a in arms),
 'followup_returned_excerpt_bytes':sum(a['returned_excerpt_bytes'] for a in arms),
 'followup_attempts':sum(a['attempts'] for a in arms),'failed_frozen_business_reads':0,
 'prefreeze_diagnostic_Doris_source_bytes':0,'prefreeze_index_signature_metadata_bytes':30940776,
 'loaded_index_metadata_bytes_fixed20':sum(a['loaded_metadata_bytes'] for a in x['physical_costs_all20']),
 'followup_initial_loaded_metadata_bytes':sum(load(run/'followup'/a['mode']/a['arm']/'workspace/inputs/issue-64803-string-split-return/source-report.json')['budget']['native_companions']['shared_metadata_bytes'] for a in arms),
 'catalog_serialized_bytes':x['catalog_serialized_bytes'],'report_serialized_bytes':sum(a['report_bytes'] for a in x['physical_costs_all20']),
 'report_delta_from_P2_bytes':x['serialized_report_delta_bytes'],'index_rebuilds':0,'unfrozen_Doris_predictions':0,
 'synthetic_installed_probe_cost_separate':probe['cost'],'source_bytes_include_golden':True,'first_pass_and_followup_separated':True,
 'unmeasured':['complete hash/cache validation filesystem IO','synthetic unit-fixture source IO','independent Agent/human effectiveness'],
 'followup':arms,'cases':x['physical_costs_all20']})
readiness=load(out/'internal-readiness.json')
save(HERE/'status.json',{'format':'f345-current-state/v1','base_commit':p['base_commit'],'candidate_commit':c['commit'],
 'status':'bounded_navigation_targets_met','F3':'fully_qualified_written_call_and_observed_same_file_declaration_navigation_completed_bounded',
 'F4':'opt_in_Groovy_declaration_locator_with_ambiguity_truncation_and_hint_results_completed_bounded',
 'F5':'conditional_SQL_formal_to_actual_execution_helper_body_completed_bounded_not_runtime_or_coverage',
 'first_pass':x['first_pass'],'retained_complete_hits':8,'noise_unchanged':True,'paired_noise_difference_upper':0,
 'first_pass_source_bytes_all20':x['source_bytes_all20'],'first_pass_catalog_reports_and_costs_equal_P2':True,
 'followup_comparator_13_branches_and_cost_preserved':True,'followup_execution_body_newly_observed':True,
 'unit_tests_passed':tests['count'],'unit_seconds':tests['seconds'],'engineering_gates_passed':True,
 'release_check_and_package':'passed_exact_internal_snapshot','installed_only_probe_and_read_only_fresh_process_resume':'passed',
 'installed_byte_equivalence_files':load(out/'installed-byte-equivalence.json')['matched_files'],
 'readiness':readiness['status'],'readiness_note':'unchanged0.17 plan; not a configured0.18 or rc1 quality decision',
 'local_CI_controlled_components':'passed_nine_case_nonregression_four_ranking_cases_two_clue_families','CI_python310_314':'not_executed','independent_results_received':0,'new_cases':0,'Doris_runtime':False,'private_labels_read':False,
 'behavior_snapshots_used':1,'behavior_snapshots_limit':2,'stop_reason':'bounded targets met; no second F345 snapshot or automatic broader semantics',
 'VERSION':'0.17.0','thresholds_changed':False,'whole_cohort_quality':'pending_independent_proof',
 'required_test_authority':False,'first_pass_backfilled':False,'release_ready':False,
 'finished_utc':now.isoformat(),'wall_upper_bound_seconds':elapsed})
print(json.dumps({'candidate_commit':c['commit'],'tests':tests['count'],'internal_package':'passed','readiness':'blocked','elapsed_seconds':elapsed}))
