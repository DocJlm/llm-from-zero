from pathlib import Path
import hashlib,json,math,re,statistics
D=Path(__file__).resolve().parent;R=D.parents[1];cells=json.loads((D/'numerical-cells.json').read_bytes());checks=[]
def close(a,b):assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10),(a,b)
count=0;missing=0
for ident,t in cells['tables'].items():
 printed={float(x) for x in re.findall(r'(?<![\w.])\d+(?:\.\d+)?',(R/f'.references/magistral-primary-v1/magistral-v1/p{t["page"]:02d}.txt').read_text('utf8'))}
 for name,row in t['rows'].items():
  assert len(row)==len(t['columns'])
  for value in row:
   if value is None:missing+=1;continue
   assert value in printed,(ident,name,value);count+=1
assert count==84 and missing==13,(count,missing)
checks.append({'name':'six_table_cells_transcribed_and_tokens_checked','passed':True,'numeric_cells':count,'explicit_missing_cells':missing,'column_identity_basis':'Actual original-page visual reading, not token membership alone'})
t2=cells['tables']['2']['rows'];gain=t2['AIME24_pass1'][1]-t2['AIME24_pass1'][0];close(gain,46.8)
relative=gain/t2['AIME24_pass1'][0]*100;close(relative,174.62686567164178)
close(t2['LCBv5'][1]-t2['LCBv5'][0],30.3)
checks.append({'name':'percentage_points_are_not_relative_percent','passed':True,'AIME24_percentage_points':gain,'AIME24_relative_percent':relative,'LCBv5_percentage_points':30.3})
t3=cells['tables']['3']['rows'];comparisons={}
for index,label in [(0,'versus_SFT'),(1,'versus_RL_only')]:
 delta={k:row[2]-row[index] for k,row in t3.items()};counts={'up':sum(v>0 for v in delta.values()),'tie':sum(v==0 for v in delta.values()),'down':sum(v<0 for v in delta.values())};comparisons[label]={'delta_percentage_points':delta,**counts}
assert [comparisons['versus_SFT'][k] for k in ['up','tie','down']]==[7,1,1]
assert [comparisons['versus_RL_only'][k] for k in ['up','tie','down']]==[7,0,2]
checks.append({'name':'combined_Small_training_is_not_best_on_every_metric','passed':True,**comparisons})
langs=cells['tables']['4']['rows']['AIME24_pass1'];drops=[langs[0]-x for x in langs[1:]];close(min(drops),4.3);close(max(drops),9.9)
t5=cells['tables']['5']['rows'];close(t5['math_only'][1]-t5['starting_checkpoint'][1],15.6);close(t5['code_only'][0]-t5['starting_checkpoint'][0],17.5)
checks.append({'name':'multilingual_and_cross_domain_denominators','passed':True,'translated_language_drop_pp':drops,'math_to_code_pp':15.6,'code_to_math_pp':17.5,'math_retained_fraction_from_rounded_k_labels':38/699})
fig10=cells['figures_scoped']['10']['rows'];close(fig10['MMMUProVision'][1]-fig10['MMMUProVision'][0],-3.2);close(fig10['MMMUProVision'][3]-fig10['MMMUProVision'][2],12.4)
fig13=cells['figures_scoped']['13']['rows'];close(fig13['GPQA'][1]-fig13['GPQA'][0],-1.9);close(fig13['AIME25'][1]-fig13['AIME25'][0],12.3)
assert cells['figures_scoped']['1']['cells']['base_AIME24_maj64']==43.3 and t2['AIME24_maj64'][0]==43.4
checks.append({'name':'printed_figure_exceptions_and_discrepancy','passed':True,'scoped_printed_figure_cells':36,'Small_vision_change_pp':-3.2,'Medium_vision_change_pp':12.4,'OSS_GPQA_change_pp':-1.9,'OSS_AIME25_change_pp':12.3,'figure1_vs_table2':[43.3,43.4],'discrepancy_resolved':False})
def length_penalty(n,lmax=10,lcache=2):
 if not 0<lcache<=lmax or n<0:raise ValueError('invalid_length_contract')
 return 0 if n<=lmax-lcache else -.1*min((n-lmax+lcache)/lcache,1)
def reward(formatted,correct,same_language,n):
 return 0 if not formatted else .1+.9*int(correct)+.1*int(same_language)+length_penalty(n)
for n,expected in [(0,0),(8,0),(9,-.05),(10,-.1),(11,-.1)]:close(length_penalty(n),expected)
close(reward(False,True,True,0),0);close(reward(True,True,True,8),1.1);close(reward(True,True,True,9),1.05);close(reward(True,False,True,8),.2)
same_correct=[reward(True,True,True,8),reward(True,True,False,8)];mean=statistics.mean(same_correct);advantages=[r-mean for r in same_correct]
assert any(abs(a)>1e-8 for a in advantages)
checks.append({'name':'reward_boundaries_and_zero_advantage_counterexample','passed':True,'all_correct_rewards':same_correct,'centered_advantages':advantages,'scope':'Original scalar fixture implementing the stated rule order, not the authors verifier or fastText runtime'})
def clipped_objective(r,a,low=.2,high=.28):return min(r*a,min(max(r,1-low),1+high)*a)
clip_cases=0
for r in [.7,.8,1,1.26,1.27,1.28,1.3]:
 for a in [-1,1]:
  for high in [.26,.28]:
   expected=min(r,1+high)*a if a>0 else max(r,.8)*a;close(clipped_objective(r,a,high=high),expected);clip_cases+=1
assert clip_cases==28
close(clipped_objective(1.27,1,high=.26),1.26);close(clipped_objective(1.27,1,high=.28),1.27)
checks.append({'name':'asymmetric_clip_positive_and_negative_advantage','passed':True,'scalar_cases':clip_cases,'low_epsilon_point2':'Original illustrative choice, not asserted as a disclosed final training setting'})
lengths=[2,6];a=[.5,-.5];token_mean=sum(n*v for n,v in zip(lengths,a))/sum(lengths);sequence_mean=statistics.mean(a);close(token_mean,-.25);close(sequence_mean,0)
batch=[.5,-.5,.25,.25,-.25,-.25];mu=statistics.mean(batch);std=statistics.pstdev(batch);normal=[(x-mu)/std for x in batch];close(statistics.mean(normal),0);close(statistics.pstdev(normal),1);close(normal[0]/normal[2],2)
checks.append({'name':'length_aggregation_and_sequence_minibatch_normalization','passed':True,'token_aggregate':token_mean,'sequence_mean':sequence_mean,'population_normalized_advantages':normal,'scope':'Original fixture; paper does not disclose all numerical implementation details such as ddof/epsilon'})
assert 512*16==8192
settings=[{'async':4096,'batch':b,'minibatch':m,'async_batch_ratio':4096/b,'updates_per_batch':b//m} for b in [1024,2048,4096,8192] for m in [1024,2048,4096,8192] if b%m==0 and m<=b]
assert len(settings)==10 and next(x for x in settings if x['batch']==8192 and x['minibatch']==2048)['updates_per_batch']==4
checks.append({'name':'batch_scales_and_PCA_sample_account','passed':True,'valid_illustrative_settings':settings,'PCA_completions_per_point':8192,'scope':'Arithmetic only; no asynchronous trainer, generator or stale-KV runtime was executed'})
result={'passed':True,'groups':len(checks),'checks':checks,'numerical_cells_sha256':hashlib.sha256((D/'numerical-cells.json').read_bytes()).hexdigest(),'full_model_forwards':0,'training_steps':0,'GPU_calls':0,'dependency_installs':0,'unlabeled_curve_values_invented':False}
with (D/'finite-checks-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'table_numeric_cells':84,'missing_cells':missing,'figure_scoped_cells':36,'clip_scalar_cases':clip_cases,'full_model_forwards':0}))
