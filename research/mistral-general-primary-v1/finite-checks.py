from pathlib import Path
from decimal import Decimal as Q
from fractions import Fraction as F
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
def read(p):return json.loads(p.read_bytes())
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
data=read(D/'selected-cells.json');images=read(D/'image-observations.json');groups=[]
def add(name,result):groups.append({'name':name,'passed':True,'result':result})
numbers=0
for section in data.values():
 if not isinstance(section,dict) or 'source_image' not in section:continue
 assert section['source_image'] in images
 for row in section['rows'].values():
  for x in row:
   if x is not None:assert type(x) in (int,float) and 0<=x<=100;numbers+=1
 if 'separately_reported_weighted_win' in section:numbers+=1
assert numbers==127
add('explicit_numeric_cells_bound_to_viewed_figures',{'cells':numbers,'unlabeled_cells_not_counted':1})

multipl={}
for name,row in data['large2_multipl']['rows'].items():
 mean=sum(Q(str(x)) for x in row[1:])/7
 assert mean.quantize(Q('.1'))==Q(str(row[0])),(name,mean)
 multipl[name]={'arithmetic_mean':float(mean),'printed_one_decimal':row[0]}
assert multipl['Large2-2407']['printed_one_decimal']<multipl['GPT4o']['printed_one_decimal']
add('MultiPL_seven_language_macro_means',multipl)

preferences={}
for name,row in data['small3_preferences']['rows'].items():
 values=[Q(str(x)) if x is not None else None for x in row]
 residual=100-sum(x for x in values if x is not None)
 if None in values:assert name=='Qwen2.5-32B-coding' and residual==0;values[2]=residual
 assert sum(values)==100
 win=values[0]+values[1];lose=values[3]+values[4]
 preferences[name]={'wins':float(win),'ties':float(values[2]),'losses':float(lose),'half_tie_convention':float(win+values[2]/2)}
assert preferences['Llama3.3-70B-generalist']['half_tie_convention']==41.2
assert preferences['GPT4o-mini-generalist']['half_tie_convention']==48.4
add('preference_categories_and_explicit_tie_convention',preferences)

ratios={k:float(Q(str(v[0]))/Q(str(v[1]))) for k,v in data['medium3_relative']['rows'].items()}
below=[k for k,v in ratios.items() if v<.9]
assert below==['LiveCodeBench-v6-0shot','GPQA-Diamond-5shot-CoT']
add('Medium3_ninety_percent_claim_is_not_each_metric',{'ratios':ratios,'below_90_percent':below,'at_least_90_percent':12,'total':14,'no_cross_metric_average':True})

gains={k:float(Q(str(v[1]))-Q(str(v[0]))) for k,v in data['small4_modes']['rows'].items()}
assert list(gains.values())==[12.1,4.5,12.3,2.5,13.7]
add('Small4_stacked_reasoning_is_total_not_extra',{'gains_percentage_points':gains,'modes_are_not_summed':True,'no_significance_claim':True})

stem=data['large4_STEM'];v=stem['rows']['displayed_rounded_percentages'];total=sum(v)
assert total==101 and abs(total-100)<=len(v)*.5
naive=sum(v[:3])+v[3]/2
assert naive==76 and naive!=stem['separately_reported_weighted_win'] and stem['weighting_formula'] is None
add('rounded_STEM_categories_do_not_define_weighted_win',{'printed_sum':total,'half_tie_unweighted':naive,'published_weighted':69,'weighting_unresolved':True})

scores={k:v[0] for k,v in data['large4_scicode']['rows'].items()};ml=scores['Mistral-Large4-Preview']
higher={k:v for k,v in scores.items() if v>ml}
assert set(higher)=={'MiMo-V2.6-Pro','GLM5.3','Qwen3.8-2.4T-A95B','GPT6-Astra'}
add('current_SciCode_figure_limits_SOTA_wording',{'ML4':ml,'higher_displayed_scores':higher,'pass_at_1_not_pass_at_6':True})

ratios={'expert_selection':F(4,128),'blog_active_excluding_io':F(6,119),'card_active':F(65,1190),'blog_active_including_io':F(8,119)}
assert len(set(ratios.values()))==4
add('expert_fraction_and_parameter_fraction_are_different',{'percentages':{k:float(v*100) for k,v in ratios.items()},'active_count_discrepancy_not_resolved':True})

memory={}
for billions in [24,119,123,128,675,1050]:
 b=int(billions*10**9*2);memory[str(billions)+'B']={'BF16_weight_bytes_only':b,'decimal_GB':b/10**9,'GiB':b/2**30}
assert memory['119B']['decimal_GB']==238 and memory['123B']['decimal_GB']==246
assert 8*2!=238
add('total_resident_weights_are_not_active_parameters',{'theoretical_lower_bounds':memory,'KV_activation_quantization_overheads_excluded':True,'no_hardware_fit_or_speed_claim':True})

reduced=F(60,100);speed=1/reduced
assert speed==F(5,3) and speed!=3
add('completion_time_and_throughput_use_different_setups',{'hypothetical_same_serial_workload_speedup':float(speed),'separate_reported_throughput_factor':3,'source_reduction_percent':40})

generated=33*10**9;trainable=16*10**9
assert trainable<generated
add('rollout_tokens_are_not_all_trainable_tokens',{'generated_per_day_reported':generated,'trainable_per_day_reported':trainable,
 'retained_fraction':float(F(trainable,generated)),'filtered_or_masked_difference':generated-trainable,'approximate_vendor_scale_no_local_run':True})

versions=read(D/'version-matrix.json')['rows'];assert len(versions)==16
for x in versions:
 b=(R/x['source']['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['source']['sha256']
 t=b.decode();assert all(v in t for v in [x['model'],x['API'],x['card_date'],x['context_label'],x['card_status'],x['license_or_product_label']])
 assert not x['license_text_read'] and not x['adopted_config_read']
add('sixteen_version_rows_bound_to_original_card_text',{'versions':16,'exact_API_ids_unique':True,'license_labels_not_license_reviews':True})
save(D/'finite-checks-v1.json',{'passed':True,'groups':groups,'finite_groups':len(groups),'selected_numeric_cells':numbers,
 'complete_models':0,'training_steps':0,'GPU_calls':0,'local_benchmark_runs':0,'statistical_significance_tests':0})
print(json.dumps({'passed':True,'finite_groups':len(groups),'selected_numeric_cells':numbers,'models_or_training':0}))
