"""Original finite examples and arithmetic, not a neural/model-quality replication."""
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
import hashlib, json, math, statistics, sys
D=Path(__file__).resolve().parent
raw=(D/'numeric-fixtures.json').read_bytes(); F=json.loads(raw); results=[]

def keep(name, **details): results.append({'name':name,'passed':True,**details})
def dec(v): return Decimal(str(v))
def delta(a,b): return [str(dec(y)-dec(x)) for x,y in zip(a,b)]
def softmax(z):
    m=max(z); v=[math.exp(x-m) for x in z]; total=sum(v)
    return [x/total for x in v]
def fd(fn,x,h=1e-6): return (fn(x+h)-fn(x-h))/(2*h)
def close(x,y,tol=1e-8): assert abs(x-y)<tol,(x,y)

r=F['rewarddance']
reward_rows=[r[k] for k in ['id_accuracy','ood_accuracy','flux_rl','seed_rl','seed_inference']]
reward_rows+=list(r['regressive_point_generative_pair_generative'].values())
reward_rows += [r['top2of16_bottom2of16_top2of2_top2of6'],r['without_with_cot'],r['lite_at_2_8_26B']]
assert sum(map(len,reward_rows))==43
assert all(math.isfinite(x) and 0<=x<=100 for row in reward_rows for x in row)
assert delta(r['regressive_point_generative_pair_generative']['flux'][:-1],r['regressive_point_generative_pair_generative']['flux'][1:])==['0.8','1.4']
assert delta(r['regressive_point_generative_pair_generative']['seed'][:-1],r['regressive_point_generative_pair_generative']['seed'][1:])==['0.3','0.6']
assert r['id_accuracy'][1]>r['id_accuracy'][2]
assert r['flux_rl'][2]>r['flux_rl'][3]
assert delta([r['seed_rl'][0]]*5,r['seed_rl'][1:])==['0.8','1.2','5.4','7.5','10.7']
assert delta([r['seed_inference'][0]]*5,r['seed_inference'][1:])==['1.0','2.2','4.3','5.2','6.4']
assert sorted(range(4),key=lambda i:r['top2of16_bottom2of16_top2of2_top2of6'][i],reverse=True)==[0,3,2,1]
assert delta(*[r['without_with_cot'][i:i+1] for i in [0,1]])==['2.0']
keep('published_reward_scaling', numeric_cells=43,
     nonmonotone=['ID accuracy 2B to 4B','FLUX RL 2B to 4B'],
     relative_percent_main=float(Fraction(32,816)*100),
     relative_percent_lite=float(Fraction(18,655)*100),
     reference_quality_order=['top2of16','top2of6','top2of2','bottom2of16'],
     claim_scope='Historical aggregates; no confidence or causal claim.')

h=F['hyper_bagel']; g=h['geneval']; e=h['gedit']; draft=h['draft']
hyper_rows=list(g.values())+list(e.values())+list(draft.values())+[h['reported_A100_SGLang_TPS']]
assert sum(map(len,hyper_rows))==51 and all(math.isfinite(x) for row in hyper_rows for x in row)
assert all(0<=x<=1 for row in g.values() for x in row)
assert all(0<=x<=10 for row in e.values() for x in row)
assert all(0<row[0]<=11 and 0<row[1]<=1 for row in draft.values())
gd=delta(g['reproduced_100NFE'],g['six']); ed=delta(e['reproduced_132NFE'],e['six'])
assert gd==['0.0063','-0.0126','0.0281','-0.0027','-0.0225','0.0075','0.0007']
assert ed==['-0.058','-0.051','0.010','0.035','-0.041','0.061']
assert g['one'][-1]<g['six'][-1] and e['one'][2]<e['six'][2] and e['one'][5]<e['six'][5]
assert draft['without_both'][0]>draft['without_zero'][0]
assert max(draft,key=lambda k:draft[k][0])=='full'
tps=h['reported_A100_SGLang_TPS']; close(round(tps[1]/tps[0],2),2.16)
speed_ratios=[float(Fraction(100,6)),float(Fraction(132,6))]
# Original cost example: 20 fixed work units plus 1 per function call, not measured seconds.
end_to_end=[float(Fraction(n+20,6+20)) for n in [100,132]]
assert all(s>t for s,t in zip(speed_ratios,end_to_end))
keep('published_acceleration_and_quality_scope',numeric_cells=51,
     geneval_six_minus_reproduced=gd,gedit_six_minus_reproduced=ed,
     reported_TPS_ratio=tps[1]/tps[0],NFE_ratios=speed_ratios,
     hypothetical_fixed_overhead_ratios=end_to_end,
     claim_scope='Equal benchmark overall is not all dimensions or end-to-end losslessness.')

a=[.4,.1,.5]; b=[.6,.3,.1]
assert a[0]<b[0] and a[0]/(a[0]+a[1])>b[0]/(b[0]+b[1])
weight=1.7; theta=.3
reward=lambda t:1/(1+math.exp(-weight*t))
analytic=weight*reward(theta)*(1-reward(theta))
close(fd(reward,theta),analytic)
keep('yes_probability_and_frozen_judge',raw_yes=[a[0],b[0]],
     renormalized_yes=[a[0]/sum(a[:2]),b[0]/sum(b[:2])],rank_reverses=True,
     frozen_weight_input_gradient=analytic,
     detached_input_gradient=0,
     claim_scope='Original examples; the report does not disclose yes/no renormalization.')

# If bounded yes probabilities are inserted literally into BT without a logit transform.
minimum_bt=-math.log(1/(1+math.exp(-1)))
assert .313<minimum_bt<.314
assert 1/(1+math.exp(-1))<.732
keep('bounded_probability_BT_interpretation',minimum_possible_loss=minimum_bt,
     maximum_BT_preference_probability=1/(1+math.exp(-1)),
     claim_scope='Conditional mathematical bound, not an assertion about undisclosed RM implementation.')

def gsb(g,s,b):
    if any(type(x) is not int or x<0 for x in [g,s,b]) or g+s+b==0: raise ValueError('invalid counts')
    return Fraction(g-b,g+s+b)
matching=[]; checked=0
for good in range(101):
    for bad in range(101-good):
        same=100-good-bad; value=gsb(good,same,bad); checked+=1
        assert -1<=value<=1
        if value==Fraction(49,100): matching.append([good,same,bad])
assert matching[0]==[49,51,0] and matching[-1]==[74,1,25] and len(matching)==26
for counts in [(0,0,0),(-1,2,0),(1.0,2,0)]:
    try: gsb(*counts)
    except ValueError: pass
    else: raise AssertionError(counts)
keep('GSB_is_net_preference',count_triples=checked,same_GSB_solutions=len(matching),
     endpoints=matching[0::len(matching)-1],GSB=.49,win_rate_range=[.49,.74])

# Sixteen repeated identical outputs, with scores varying only across four prompts.
per_prompt=[[v]*4 for v in [.2,.4,.6,.8]]
pooled=[v for group in per_prompt for v in group]
assert all(statistics.pvariance(x)==0 for x in per_prompt)
close(statistics.pvariance(pooled),.05)
scaled=[.5+.1*(x-.5) for x in pooled]
close(statistics.pvariance(scaled),.0005)
keep('variance_does_not_prove_diversity',identical_output_count=16,
     within_prompt_variances=[0]*4,pooled_variance=statistics.pvariance(pooled),
     monotone_rescaled_variance=statistics.pvariance(scaled),
     claim_scope='Constructed counterexample, not an observation of RewardDance outputs.')

target=[.6,.3,.1]; lam=.1; top=0; max_error=0
def objective(logits):
    q=softmax(logits)
    return sum(p*math.log(p/v) for p,v in zip(target,q))-lam*math.log(q[top])
for logits in [[0.,0.,0.],[1.,-.4,.2],[-3.,2.,.5]]:
    q=softmax(logits)
    expected=[(1+lam)*q[k]-target[k]-(lam if k==top else 0) for k in range(3)]
    for k in range(3):
        def varying(x):
            z=list(logits); z[k]=x; return objective(z)
        error=abs(fd(varying,logits[k])-expected[k]); max_error=max(max_error,error)
        assert error<1e-8
optimum=[(p+(lam if k==top else 0))/(1+lam) for k,p in enumerate(target)]
assert optimum[0]>target[0]
assert objective([math.log(x) for x in optimum])<objective([math.log(x) for x in target])
keep('forward_KL_plus_hard_CE',finite_difference_components=9,max_error=max_error,
     optimum=optimum,teacher=target,lambda_CE=lam)

queries=[[1.,0.],[0.,1.]]
tokens=[[[1.,0.],[0.,2.],[1.,1.]],[[2.,0.],[1.,3.],[0.,1.]],[[0.,0.],[1.,-1.],[2.,1.]]]
def aggregate(layers):
    outputs=[]
    for q in queries:
        weights=softmax([sum(x*y for x,y in zip(q,k))/math.sqrt(2) for k in layers])
        outputs.extend(sum(w*layer[d] for w,layer in zip(weights,layers)) for d in range(2))
    return outputs
before=[aggregate(x) for x in tokens]
changed=[[list(v) for v in t] for t in tokens]; changed[2][0]=[9.,-9.]
after=[aggregate(x) for x in changed]
assert before[:2]==after[:2] and before[2]!=after[2]
assert len(before)==3 and all(len(row)==4 for row in before)
for layers in tokens:
    for x,y in zip(aggregate(layers),aggregate(list(reversed(layers)))): close(x,y)
keep('per_token_layer_metaquery_attention',S=3,L=3,Q=2,D=2,flattened_shape=[3,4],
     future_token_change_leaves_earlier_aggregation_identical=True,
     claim_scope='Identity projections in an original finite attention example; no claim of full Hyper-BAGEL layer shapes.')

# Frozen cached prefix + differentiable suffix in a six-step scalar Euler example.
def rollout(parameter,initial,steps):
    out=[initial]
    for _ in range(steps): out.append(out[-1]*(1-parameter/6))
    return out
parameter=.35; path=rollout(parameter,2.,6); start=path[2]
chord_at_4of6=(4/6)*path[0]+(2/6)*path[-1]
assert abs(path[2]-chord_at_4of6)>1e-3
suffix=lambda p:rollout(p,start,4)[-1]
expected=-(4/6)*start*(1-parameter/6)**3
close(fd(suffix,parameter),expected)
full_grad=fd(lambda p:rollout(p,2.,6)[-1],parameter)
assert abs(full_grad-expected)>.1
xt=.4*path[0]+.6*path[-1]; velocity=path[0]-path[-1]; phi=.2
fake_loss=lambda f:(f*xt-velocity)**2
close(fd(fake_loss,phi),2*(phi*xt-velocity)*xt)
keep('ODE_trajectory_chord_and_stop_gradient',cached_path=path,
     actual_4of6=path[2],endpoint_chord_4of6=chord_at_4of6,
     frozen_prefix_suffix_gradient=expected,full_path_gradient=full_grad,
     claim_scope='Original scalar Euler example; not the unpublished DMD score loss or a training curve.')

# Preserve the original computation conditional on a given generated image.
def following_distribution(image_value,projection): return softmax([projection*image_value,0.])
old=following_distribution(.5,2.)
right=following_distribution(.5,2.)
wrong=following_distribution(.5,3.)
new_image=following_distribution(.8,2.)
assert old==right and old!=wrong and old!=new_image
# Scalar zero-initialization analogy, independent of the report's exact architecture.
loss=lambda a,b:.5*(b*(a*2+1)-3)**2
close(fd(lambda a:loss(a,0),0),0)
close(fd(lambda b:loss(0,b),0),-3)
assert abs(fd(lambda a:loss(a,.3),0))>1
keep('conditional_cache_and_zero_init_boundaries',same_image_original_prefill=old,
     same_image_wrong_prefill=wrong,changed_image_original_prefill=new_image,
     initial_upstream_gradient=0,initial_last_layer_gradient=-3,
     claim_scope='Original arithmetic: same weights do not fix a changed context; zero layers need gradient-path analysis.')

assert len(results)==10
output={'status':'passed','groups':len(results),'published_numeric_cells_checked':94,
        'fixture_sha256':hashlib.sha256(raw).hexdigest(),'results':results,
        'model_calls':0,'training_runs':0,'GPU_runs':0,'upstream_code_executed':0,
        'measured_model_speedup':False,'original_examples_not_model_results':True}
with (D/(sys.argv[1] if len(sys.argv)>1 else 'finite-checks-v2.json')).open('x',encoding='utf-8',newline='\n') as f:
    json.dump(output,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'status':'passed','groups':10,'published_numeric_cells_checked':94,'model_calls':0}))
