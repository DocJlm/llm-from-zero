"""Fixed finite normalization arithmetic, independent of all upstream code."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DESIGN=ROOT/'research/reading/drgrpo-primary-check-design.md'
DESIGN_SHA='4317f28c385239c28f87b40f53dafb99f37370d25a0fb45dbd3e3fa32d84a759'
OUT=ROOT/'research/reading/drgrpo-primary-check-results.json'
assert not OUT.exists()
assert sha256(DESIGN.read_bytes()).hexdigest()==DESIGN_SHA
ps=(F(1,2),F(1,3),F(1,6));rewards=(F(1),F(0),F(0));lengths=(1,2,4)
scores=[(F(i==0)-ps[0],F(i==1)-ps[1]) for i in range(3)]
truth=tuple(sum(ps[i]*rewards[i]*scores[i][k] for i in range(3)) for k in range(2))
names=('self_mean','leave_one_out','response_mean','batch_token_mean','fixed_constant')
means={n:[F(0),F(0)] for n in names};rows=[];checks=[]
def check(name,condition):
    assert condition,name
    checks.append(name)
for a,b in product(range(3),repeat=2):
    prob=ps[a]*ps[b];inds=(a,b);base=(rewards[a]+rewards[b])/2
    advs=tuple(rewards[i]-base for i in inds)
    vectors={}
    for name in names:
        if name=='self_mean':weights=tuple(x/2 for x in advs)
        elif name=='leave_one_out':weights=tuple(x for x in advs)
        elif name=='response_mean':weights=tuple(x/(2*lengths[i]) for x,i in zip(advs,inds))
        elif name=='batch_token_mean':weights=tuple(x/(lengths[a]+lengths[b]) for x in advs)
        else:weights=tuple(x/8 for x in advs)
        vectors[name]=tuple(sum(w*scores[i][k] for w,i in zip(weights,inds)) for k in range(2))
        for k in range(2):means[name][k]+=prob*vectors[name][k]
    rows.append({'actions':(a,b),'probability':prob,'lengths':(lengths[a],lengths[b]),'centered_rewards':advs,'gradient_vectors':vectors})
check('nine_pairs_probability_one',len(rows)==9 and sum(r['probability'] for r in rows)==1)
check('exact_objective_gradient',truth==(F(1,4),F(-1,6)))
check('self_mean_half',means['self_mean']==[F(1,8),F(-1,12)])
check('loo_original_expectation',means['leave_one_out']==list(truth))
check('fixed_constant_is_scale',means['fixed_constant']==[F(1,32),F(-1,48)])
check('batch_token_mean_expected',means['batch_token_mean']==[F(13,180),F(-1,18)])
check('same_batch_ratio_only',all(all(r['gradient_vectors']['batch_token_mean'][k]==r['gradient_vectors']['self_mean'][k]*2/sum(r['lengths']) for k in range(2)) for r in rows))
check('random_denominator_changes_expectation_direction',means['batch_token_mean'][0]*truth[1]!=means['batch_token_mean'][1]*truth[0])
check('response_mean_changes_expectation_direction',means['response_mean'][0]*truth[1]!=means['response_mean'][1]*truth[0])
groups=[]
for k in (0,1,4,7,8):
    values=[F(1)]*k+[F(0)]*(8-k);avg=sum(values)/8
    population=sum((v-avg)**2 for v in values)/8
    sample=sum((v-avg)**2 for v in values)/7
    coeff=[float(v-avg)/(math.sqrt(float(sample))+1e-8) for v in values]
    check(f'std_group_k{k}',sample==population*F(8,7) and all(math.isfinite(x) for x in coeff) and abs(sum(coeff))<1e-12)
    groups.append({'correct':k,'G':8,'mean':avg,'population_variance':population,'sample_variance':sample,'sample_std_plus_epsilon_coefficients':coeff})
check('equal_reward_groups_zero',all(c==0 for group in (groups[0],groups[-1]) for c in group['sample_std_plus_epsilon_coefficients']))
table_rows=[{'row':'7B no template','shown':[F('0.2'),F('45.8'),F('69'),F('21.3'),F('34.7')],'reported_average':F('38.2')},{'row':'Oat 7B','shown':[F('43.3'),F('62.7'),F('80'),F('30.1'),F('41')],'reported_average':F('51.4')}]
for row in table_rows:row['calculated_average']=sum(row['shown'])/5
check('base_table_average_mismatch',table_rows[0]['calculated_average']==F('34.2') and table_rows[0]['reported_average']!=table_rows[0]['calculated_average'])
check('oat_table_rounding_consistent',table_rows[1]['calculated_average']==F('51.42') and abs(table_rows[1]['calculated_average']-table_rows[1]['reported_average'])<F('0.05'))
assert len(checks)<=20
def encode(obj):
    if isinstance(obj,F):return str(obj)
    if isinstance(obj,dict):return {k:encode(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)):return [encode(v) for v in obj]
    return obj
record={'status':'passed','checks':checks,'count':len(checks),'design_sha256':DESIGN_SHA,'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'truth':truth,'means':means,'all_nine_ordered_pairs':rows,'binary_groups':groups,'table_rows':table_rows,'limits':['No RNG, automatic differentiation, training, upstream import or GPU.','Designed finite estimator examples, not language model performance.','Table mismatch records printed arithmetic, not a correction of unknown original experiment.']}
with OUT.open('x',encoding='utf-8') as f:json.dump(encode(record),f,ensure_ascii=False,indent=2)
print(json.dumps(encode({'checks':len(checks),'means':means,'result_sha256':sha256(OUT.read_bytes()).hexdigest()})))
