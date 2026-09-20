"""Original scalar/Fraction checks. No upstream imports, tensors, training or model scoring."""
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from datetime import datetime, timezone
from itertools import product
from math import exp, log, sqrt, isclose
import json, platform, statistics, traceback

ROOT=Path(__file__).resolve().parents[1]
DESIGN='research/reading/dapo-primary-arithmetic-design.md'
DESIGN_SHA='87e35e9c791e6c571a160b7b3b584648d908b6140f5396cd5839482f6e6b39fc'
OUT=ROOT/'research/reading/dapo-primary-arithmetic-results.json'
assert sha256((ROOT/DESIGN).read_bytes()).hexdigest()==DESIGN_SHA
if OUT.exists():raise FileExistsError(OUT)
rows=[]

def record(name, **data): rows.append(dict(name=name,passed=True,**data))
def fd(fn,x,h=1e-6):return (fn(x+h)-fn(x-h))/(2*h)
def close(a,b):assert isclose(a,b,rel_tol=1e-8,abs_tol=1e-8),(a,b)
def clipped_objective(a,r,upper=F(32,25)):
    return min(a*r,a*max(F(4,5),min(upper,r)))

def run():
    comparisons=[]
    for a,r in product([F(2),F(-2)],[F(3,5),F(1),F(5,4),F(7,5),F(12)]):
        actual=clipped_objective(a,r)
        expected=a*(min(r,F(32,25)) if a>0 else max(r,F(4,5)))
        assert actual==expected
        comparisons.append({'A':a,'r':r,'J':actual})
    derivatives=[]
    for a,r in product([2.,-2.],[.6,1.,1.25,1.4]):
        analytic=a*r if ((a>0 and r<1.28) or (a<0 and r>.8)) else 0.
        numeric=fd(lambda z:float(clipped_objective(a,exp(z))),log(r))
        close(numeric,analytic);derivatives.append([a,r,analytic,numeric])
    assert clipped_objective(F(2),F(5,4),F(6,5))==F(12,5)
    assert clipped_objective(F(2),F(5,4))==F(5,2)
    record('signed_clipping',comparisons=comparisons,log_ratio_derivatives=derivatives)

    paper=-clipped_objective(F(-2),F(12))
    dual=min(F(20),paper)
    assert (paper,dual)==(24,20)
    assert min(F(20),-clipped_objective(F(-2),F(7,5)))==F(14,5)
    record('dual_clip',ordinary_loss=paper,fixed_recipe_loss=dual,c=10)

    def paired(z):
        p=1/(1+exp(-z))
        return float(clipped_objective(1,p/.1)+clipped_objective(-1,(1-p)/.9))/2
    deriv=fd(paired,log(.2/.8));close(deriv,4/45)
    record('shared_softmax_beyond_plateau',old_pa=.1,new_pa=.2,ratio_a=2,analytic=F(4,45),numeric=deriv)

    matrix=[[F(2),F(999),F(999)],[F(4),F(4),F(4)]]
    masks=[[1,0,0],[1,1,1]]
    flat=[v for line,mask in zip(matrix,masks) for v,m in zip(line,mask) if m]
    sums=[sum(v*m for v,m in zip(line,mask)) for line,mask in zip(matrix,masks)]
    lengths=[sum(m) for m in masks]
    token=sum(flat)/len(flat)
    seqmean=sum(s/n for s,n in zip(sums,lengths))/2
    seqsum=sum(sums)/2
    assert (token,seqmean,seqsum)==(F(7,2),F(3),F(7))
    assert token==seqsum*F(2,4)
    record('reduction_and_padding',matrix=matrix,masks=masks,token=token,sequence_mean=seqmean,sequence_sum_mean=seqsum)

    by_rows=sum(s/n*F(1,2) for s,n in zip(sums,lengths))
    by_tokens=sum(s/n*F(n,4) for s,n in zip(sums,lengths))
    assert (by_rows,by_tokens)==(F(3),F(7,2))
    d_rows=fd(lambda x:sum(float(s)*x/n/2 for s,n in zip(sums,lengths)),.7)
    d_whole=fd(lambda x:float(sum(sums))*x/sum(lengths),.7)
    close(d_rows,3);close(d_whole,3.5)
    epsilon=1e-8
    code_micro=sum(float(s)/(n+epsilon)/2 for s,n in zip(sums,lengths))
    code_whole=float(sum(sums))/(sum(lengths)+epsilon)
    assert abs(code_micro-code_whole)>.49
    record('microbatch_denominators',row_weighted=by_rows,token_weighted=by_tokens,
           direction_derivatives=[d_rows,d_whole],with_mask_epsilon=[code_micro,code_whole])

    rewards=[1,1,-1,-1]
    sd=statistics.stdev(rewards);close(sd,sqrt(4/3));assert statistics.pstdev(rewards)==1
    adv=[(r-statistics.mean(rewards))/(sd+1e-6) for r in rewards]
    assert all((r-statistics.mean([1,1]))/(statistics.stdev([1,1])+1e-6)==0 for r in [1,1])
    assert statistics.pstdev([1,1])==0 and statistics.pstdev([1,0])>0
    record('group_advantage_and_metric',reward=rewards,sample_std=sd,advantages=adv,
           same_acc=[1,1],shaped_reward=[1,0],filtered_on_acc=True)

    retained=[]
    for p in [F(1,10),F(1,2),F(9,10)]:
        enum=sum(p**sum(bits)*(1-p)**(4-sum(bits)) for bits in product([0,1],repeat=4) if 0<sum(bits)<4)
        algebra=1-p**4-(1-p)**4
        assert enum==algebra
        retained.append(enum)
    assert retained==[F(1719,5000),F(7,8),F(1719,5000)]
    total=sum(retained);middle=retained[1]/total
    record('conditional_sampling',G=4,retention=retained,posterior_middle=middle,
           iid_single_prompt_expected_groups_for_B3=[3/s for s in retained],mixture_retention=total/3)

    stream=[[[0,0,0,0],[1,1,1,1],[0,1,0,1],[0,0,0,0]],
            [[0,1,0,1],[1,1,0,0],[0,0,1,0],[1,1,1,1]]]
    def fill(cap):
        kept=[];generated=0;rejected=0
        for j,groups in enumerate(stream,1):
            generated+=len(groups)
            for k,g in enumerate(groups):
                if 0<sum(g)<len(g):kept.append((j,k))
                else:rejected+=1
            if len(kept)>=3:return {'generated_groups':generated,'rejected_groups':rejected,'cropped_groups':len(kept)-3,'used_groups':3,'generation_batches':j}
            if j>=cap:raise ValueError('generation limit before enough qualified groups')
        raise ValueError('data exhausted')
    try:fill(1)
    except ValueError:cap_rejected=True
    else:raise AssertionError('cap ignored')
    counts=fill(2);assert counts==dict(generated_groups=8,rejected_groups=4,cropped_groups=1,used_groups=3,generation_batches=2)
    assert 512*16==8192 and 32*16==512 and 8192//512==16
    assert 1536*16==24576 and 10*1536*16==245760
    record('dynamic_budget',counts=counts,response_counts={k:v*4 for k,v in counts.items() if k.endswith('_groups')},cap1_rejected=cap_rejected,
           recipe={'retained_responses':8192,'global_optimizer_minibatch_responses':512,'updates_per_retained_batch':16,'one_generation_batch_responses':24576,'ten_generation_batch_responses_upper_bound':245760})

    lens=[16383,16384,18432,20480]
    penalties=[min(-F(n-(20480-4096),4096),F(0)) for n in lens]
    assert penalties==[0,0,F(-1,2),-1]
    record('length_penalty',lengths=lens,penalties=penalties,correct=[1+p for p in penalties],incorrect=[-1+p for p in penalties])

    radius2=11**2+8**2-113;assert radius2==72
    def polynomial(x,y):return x*x+y*y-22*x-16*y+113
    correct=polynomial(11-sqrt(72),8);wrong_at_center=polynomial(11-2*sqrt(6),8)
    close(correct,0);close(wrong_at_center,-48)
    assert 11+6+2==11+2+6==19
    record('appendix_transformation_example',radius_squared=radius2,correct_min_x=11-sqrt(72),printed_x=11-2*sqrt(6),residuals=[correct,wrong_at_center],both_coefficient_sums=19)

    progression=[30,36,38,41,42,50]
    delta=[b-a for a,b in zip(progression,progression[1:])];assert delta==[6,2,3,1,8]
    clip_delta=F('41.8')-F('28.4');assert clip_delta==F('13.4')
    record('table_arithmetic',progression=progression,successive_pp=delta,clip_high_028_vs_02_pp=clip_delta,final_vs_R1_pp=3,relative_improvement=F(3,47))

failure=None
try:run()
except Exception:failure=traceback.format_exc()
source_paths=[DESIGN,'research/reading/dapo-primary-arithmetic-design-freeze.json',Path(__file__).relative_to(ROOT).as_posix()]
code_root='.references/dapo-primary/code/4f80e465c2ec79ab9c3c30ec74b9745de61d0490/'
source_paths += [code_root+n for n in ['verl/trainer/ppo/core_algos.py','verl/workers/actor/dp_actor.py','verl/workers/reward_manager/dapo.py','recipe/dapo/src/dapo_ray_trainer.py','recipe/dapo/run_dapo_qwen2.5_32b.sh']]
report={'status':'failed' if failure else 'passed','executed_utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
        'scope':'11 original fixed-input standard-library arithmetic checks; no upstream imports, GPU, model, API, optimizer or quality measurement.',
        'checks':rows,'failure':failure,'sources':[{'path':p,'sha256':sha256((ROOT/p).read_bytes()).hexdigest()} for p in source_paths]}
with OUT.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2,default=lambda x:str(x));f.write('\n')
print(json.dumps({'status':report['status'],'checks':len(rows),'path':str(OUT)},ensure_ascii=False))
if failure:raise RuntimeError(failure)
