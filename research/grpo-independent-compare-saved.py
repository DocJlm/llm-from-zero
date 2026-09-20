"""Finite comparisons of existing Lab62 records, without author imports or new objectives."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'labs/62-group-relative-objectives/outputs/cpu-formal-v1'
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def ident(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
results = []
def check(name, passed, details=None):
    results.append({'name': name, 'passed': bool(passed), 'details': details})

r = read(OUT / 'report.json'); s = read(OUT / 'storage-checks.json')
f = r['fixture']; data = r['results']; ex = r['execution']
freeze = read(ROOT / 'research/reading/grpo-course-numerical-freeze.json')
check('freeze_20_products_2_dependencies_identity', all(ident(ROOT/x['path']) == x for x in freeze['products']+freeze['dependencies']), {'products': len(freeze['products']), 'dependencies': len(freeze['dependencies'])})
check('six_generation_sources_current_bytes', len(r['generation_sources']) == 6 and all(ident(ROOT/x['path']) == x for x in r['generation_sources']))
check('four_provenance_identities', len(r['provenance']) == 4 and all(ident(ROOT/x['path']) == x for x in r['provenance'].values()))
check('storage_original_report_binding', s['report'] == ident(OUT/'report.json'))
check('fixture_matches_saved_and_run_plan', read(ROOT/'labs/62-group-relative-objectives/fixture.json') == f and read(ROOT/'research/reading/grpo-course-run-plan.json')['generation_sources'] == r['generation_sources'])
names = r['verification']['checks'] + [x['name'] for x in s['checks']]
check('25_plus_3_named_check_partition', len(r['verification']['checks']) == r['verification']['numeric_check_count'] == 25 and len(s['checks']) == s['check_count'] == 3 and [x[:2] for x in names] == [f'{i:02d}' for i in range(1,29)] and s['named_check_total'] == 28)
check('six_recorded_mutation_rejections', [(x['name'], x['rejected']) for x in s['checks'][1]['variants']] == [(n, True) for n in ['old-probability','epsilon','valid-denominator','dynamic-budget','gradient','source-inventory']])
check('storage_audit_counts', s['audit_counters'] == {'report_validation_calls': 7, 'numeric_reconstructions_started': 4, 'numeric_reconstructions_completed': 1})
stage_refs = ex['stage_snapshots'] + [s['storage_stage']]
stage_details = []
for i, ref in enumerate(stage_refs):
    path = ROOT/ref['path']; stage = read(path); st = stage['state']
    passed = ident(path) == ref and st['completed_stages'] == [read(ROOT/x['path'])['stage'] for x in stage_refs[:i+1]]
    passed = passed and st['current_stage'] == stage['stage'] and st['current_unit'] is None and st['available_partial'] is None
    passed = passed and all(value == data[key] for key,value in st['results'].items())
    passed = passed and st['context']['generation_sources'] == r['generation_sources'] and st['context']['fixture'] == f and st['context']['provenance'] == r['provenance']
    expected = {k:0 for k in ex['counters']}
    if i>=1: expected.update(ordered_started=81,ordered_completed=81)
    if i>=2: expected.update(counted_completed=15)
    if i>=3: expected.update(group_evaluations_started=1053,group_evaluations_completed=1053)
    if i>=4: expected.update(fd_coordinates_started=4,fd_coordinates_completed=4,fd_evaluations_started=8,fd_evaluations_completed=8)
    passed = passed and st['counters'] == expected
    if i==6: passed = passed and st['storage_checks'] == s['checks']
    stage_details.append({'stage': stage['stage'], 'passed': passed, 'result_keys': list(st['results'])})
check('seven_stage_identities_results_and_progress', len(stage_details)==7 and all(x['passed'] for x in stage_details), stage_details)

groups=data['ordered_groups']; counted=data['counted_groups']; buckets=defaultdict(list)
for row in groups: buckets[tuple(row['counts'])].append(row)
check('81_15_weight_and_multiplicity_inventory', len(groups)==81 and len(counted)==len(buckets)==15 and sum(F(x['old_probability']) for x in groups)==1 and sum(F(x['probability']) for x in counted)==1 and all(len(buckets[tuple(x['counts'])])==x['ordered_multiplicity'] and sum(F(v['old_probability']) for v in buckets[tuple(x['counts'])])==F(x['probability']) for x in counted))
check('1080_valid_540_pad_inventory', sum(sum(x['lengths']) for x in groups)==1080 and sum(1-v for x in groups for row in x['mask'] for v in row)==540)
evals={x['id']:x for x in data['evaluations']}; aggregate_details=[]
for ev in data['evaluations']:
    byid={x['id']:x for x in ev['groups']}
    saved_ordered=[math.fsum(float(F(g['old_probability']))*byid[g['id']]['objective'] for g in groups)] + [math.fsum(float(F(g['old_probability']))*byid[g['id']]['gradient'][j] for g in groups) for j in (0,1)]
    # Reaggregate saved representative values, not a new counted objective or gradient.
    saved_counted=[math.fsum(float(F(c['probability']))*byid[buckets[tuple(c['counts'])][0]['id']]['objective'] for c in counted)] + [math.fsum(float(F(c['probability']))*byid[buckets[tuple(c['counts'])][0]['id']]['gradient'][j] for c in counted) for j in (0,1)]
    target=[ev['objective']]+ev['gradient']
    error=max(abs(a-b) for vals in (saved_ordered,saved_counted) for a,b in zip(vals,target))
    aggregate_details.append({'id':ev['id'], 'group_rows':len(ev['groups']), 'max_saved_reaggregation_error':error})
check('13_saved_objective_gradient_reaggregations', len(evals)==13 and all(x['group_rows']==81 and x['max_saved_reaggregation_error']<=1e-12 for x in aggregate_details), aggregate_details)
base=evals['centered_score@old']; token=evals['centered_group_token_mean@old']; diffs=[]
for group,a,b in zip(groups,base['groups'],token['groups']):
    factor=4/sum(group['lengths'])
    diffs.extend(abs(y-factor*x) for x,y in zip([a['objective']]+a['gradient'],[b['objective']]+b['gradient']))
check('stored_fixed_group_G_over_N_scale', max(diffs)<=1e-12, {'max_error':max(diffs)})

# Six bounded comparisons of already saved analytic relations / metadata.
exact=data['exact_means']; g=list(map(F,exact['true_gradient'])); means={k:list(map(F,v)) for k,v in exact['means'].items()}
check('relation_1_true_gradient', g==[F(3,16),F(-1,8)])
check('relation_2_center_loo_fixed', means['sequence_sum_mean']==[F(3,4)*x for x in g] and means['loo']==g and means['fixed_length_mean']==[x/5 for x in means['sequence_sum_mean']])
h=[F(3,4)*(F(3,32)-F(1,4)*F(19,480)),F(3,4)*(F(-1,16)-F(1,4)*F(-1,240))]
det=lambda a,b:a[0]*b[1]-a[1]*b[0]
check('relation_3_length_gradient_and_det', means['sequence_token_mean']==h and det(h,g)==F(1,1280)==F(exact['determinants_vs_true']['sequence_token_mean']))
random=means['group_token_mean']; random_float=evals['centered_group_token_mean@old']['gradient']
check('relation_4_recorded_random_denominator_det', det(random,g)==F(25387,80424960)==F(exact['determinants_vs_true']['group_token_mean']) and max(abs(float(a)-b) for a,b in zip(random,random_float))<=1e-12, {'boundary':'Recorded rational components are not independently rederived from a new enumeration.', 'components':[str(x) for x in random]})
md=data['metadata']; budget=md['flow']['budget']
check('relation_5_dynamic_ledger_and_microbatch', budget['generated']['responses']==24 and budget['generated']['response_tokens']==78 and all(budget['generated'][k]==sum(budget[d][k] for d in ['used','rejected_homogeneous','dropped_qualified_surplus','qualified-pending']) for k in ['groups','responses','response_tokens']) and md['multi_prompt']=={'group_mean':'3/2','token_mean':'37/25','weighted_microbatch_mean':'37/25'} and md['cap_failure']['reason']=='max-batches' and md['data_failure']['reason']=='insufficient-data')
ab=next(x for x in groups if x['id']=='ABBC')['statistics']; aff=md['affine']; lm=md['length']
check('relation_6_std_epsilon_and_mask_metadata', F(ab['sample_variance'])==F(4,3)*F(ab['population_variance']) and ab['sample_std']==.5 and ab['advantages']['sample_std_advantage'][0]==.75/(.5+1e-6) and aff['base_zero_epsilon']['advantages']['sample_std_advantage']==aff['scaled_zero_epsilon']['advantages']['sample_std_advantage'] and aff['base']['advantages']['sample_std_advantage']!=aff['scaled']['advantages']['sample_std_advantage'] and lm['statistics_before_mask']['mean']=='7/16' and lm['statistics_after_deletion']['mean']=='7/12' and lm['mask_loss_evaluated'] is False)
fd=data['finite_differences']; expected_coords=f['finite_differences']['coordinates']
check('four_saved_FD_rows_no_new_FD', [{k:x[k] for k in ['objective','point','coordinate']} for x in fd]==expected_coords and all(x['status']=='completed' and x['absolute_error']<=float(F(f['finite_differences']['absolute_tolerance'])) and abs(x['analytic']-evals[x['objective']+'@'+x['point']]['gradient'][['z_A','z_B'].index(x['coordinate'])])<=1e-12 for x in fd), {'max_recorded_error':max(x['absolute_error'] for x in fd), 'new_FD_evaluations':0})
summary={'scope':'Saved-record identities, equality, reaggregation and six bounded existing analytic relations only; no author imports or new model/objective/gradient/FD evaluations.','json_script_call':2,'checks':results,'all_passed':all(x['passed'] for x in results),'report_identity':ident(OUT/'report.json'),'freeze_identity':ident(ROOT/'research/reading/grpo-course-numerical-freeze.json'),'not_covered':['No independent newly derived exact random-denominator gradient','No replay or mutation/exception execution','No new FD/autograd/training/sampling']}
target=ROOT/'research/reading/grpo-independent-numerical-comparisons.json'
target.write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False))
