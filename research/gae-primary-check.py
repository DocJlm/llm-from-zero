"""Original fixed finite GAE arithmetic; no learned model or environment execution."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DESIGN=ROOT/'research/reading/gae-primary-check-design.md'
DESIGN_SHA='222cba4e31f3f3a63ee09719af3edfd856f1b93b7b8ec674bf9aaf6f276524ae'


def gae(rewards,values,next_values,bootstrap,trace,gamma,lam):
    deltas=[r+gamma*b*n-v for r,v,n,b in zip(rewards,values,next_values,bootstrap)]
    out=[F(0)]*len(deltas)
    tail=F(0)
    for t in range(len(deltas)-1,-1,-1):
        tail=deltas[t]+gamma*lam*trace[t]*tail
        out[t]=tail
    return deltas,out


def encode(obj):
    if isinstance(obj,F):return str(obj)
    if isinstance(obj,dict):return {k:encode(v) for k,v in obj.items()}
    if isinstance(obj,(tuple,list)):return [encode(v) for v in obj]
    return obj


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists(),'Preserve earlier run'
    assert sha256(DESIGN.read_bytes()).hexdigest()==DESIGN_SHA
    checks=[]; finite=[]; tree=[]; paths=0

    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(name)

    g=F(9,10); rewards=[F(1),F(2)]; values=[F(3,2),F(1,2)]
    for end in ('terminal','truncated'):
        bootstrap=[1,int(end=='truncated')]
        tail=F(4)*bootstrap[-1]
        for lam in (F(0),F(4,5),F(1)):
            d,a=gae(rewards,values,[F(1,2),F(4)],bootstrap,[1,0],g,lam)
            direct=[d[0]+g*lam*d[1],d[1]]
            k1=rewards[0]+g*values[1]-values[0]
            k2=rewards[0]+g*rewards[1]+g*g*tail-values[0]
            mixed=(1-lam)*k1+lam*k2
            check(f'finite_{end}_lambda{lam}',a==direct and a[0]==mixed)
            finite.append({'ending':end,'lambda':lam,'deltas':d,'advantages':a,'lambda_value_target':[v+x for v,x in zip(values,a)],'MC_or_bootstrapped_return':[rewards[0]+g*rewards[1]+g*g*tail,rewards[1]+g*tail]})
    terminal=next(r for r in finite if r['ending']=='terminal' and r['lambda']==F(4,5))
    truncated=next(r for r in finite if r['ending']=='truncated' and r['lambda']==F(4,5))
    check('two_step_terminal_hand_values',terminal['deltas']==[F(-1,20),F(3,2)] and terminal['advantages']==[F(103,100),F(3,2)] and terminal['lambda_value_target']==[F(253,100),F(2)])
    check('two_step_truncation_hand_values',truncated['deltas']==[F(-1,20),F(51,10)] and truncated['advantages']==[F(1811,500),F(51,10)])
    wrong_mixture=(1-F(4,5))*(F(-1,20)+F(4,5)*F(13,10))
    check('finite_mixture_missing_tail_mass_fails',wrong_mixture==F(99,500) and wrong_mixture!=terminal['advantages'][0])
    flat_args=([F(1),F(2),F(100)],[F(3,2),F(1,2),F(7)],[F(1,2),F(4),F(0)])
    flat_d,flat_a=gae(*flat_args,[1,1,0],[1,0,0],g,F(4,5))
    _,wrong_zero=gae(*flat_args,[1,0,0],[1,0,0],g,F(4,5))
    _,wrong_trace=gae(*flat_args,[1,1,0],[1,1,0],g,F(4,5))
    check('flat_segment_resets_trace',flat_a==[F(1811,500),F(51,10),F(93)])
    check('truncation_is_not_terminal',wrong_zero[0]==F(103,100) and wrong_zero[0]!=flat_a[0])
    check('bootstrap_mask_is_not_trace_mask',wrong_trace[0]!=flat_a[0] and wrong_trace[1]!=flat_a[1])

    probs=[F(1,4),F(3,4)]; q=[F(4),F(0)]; z=[F(3,4),F(-1,4)]
    true_v=sum(p*v for p,v in zip(probs,q))
    def weighted(vals):return sum(p*v for p,v in zip(probs,vals))
    def gradient(vals):return weighted([v*s for v,s in zip(vals,z)])
    truth=[v-true_v for v in q]; arbitrary=[v-2 for v in q]
    action_baseline=[v-b for v,b in zip(q,[1,0])]
    check('baseline_true_state_value',true_v==1 and weighted(truth)==0)
    check('gamma_just_not_advantage_unbiased',weighted(arbitrary)==-1 and gradient(arbitrary)==gradient(truth)==F(3,4))
    check('action_dependent_baseline_changes_gradient',gradient(action_baseline)==F(9,16))
    check('same_sample_overfit_baseline_can_zero_gradient',gradient([r-r for r in q])==0)

    for gamma in (F(1,2),F(9,10),F(1)):
        for lam in (F(0),F(1,2),F(1)):
            for mode in ('exact','asymmetric','common_child'):
                e0=F(0) if mode=='exact' else F(3,10)
                errors={'exact':[F(0),F(0)],'asymmetric':[F(2),F(-1)],'common_child':[F(2),F(2)]}[mode]
                outcomes=[]
                for branch in range(2):
                    for last_reward in ([F(2),F(6)] if branch==0 else [F(-2),F(2)]):
                        probability=probs[branch]/2
                        next_v=q[branch]+errors[branch]
                        d,a=gae([F(0),last_reward],[gamma*true_v+e0,next_v],[next_v,F(0)],[1,0],[1,0],gamma,lam)
                        outcomes.append({'probability':probability,'branch':branch,'last_reward':last_reward,'advantage':a[0],'score':z[branch],'contribution':a[0]*z[branch]})
                        paths+=1
                expectation=sum(o['probability']*o['contribution'] for o in outcomes)
                variance=sum(o['probability']*(o['contribution']-expectation)**2 for o in outcomes)
                anticipated=gamma*F(3,4)+(gamma*(1-lam)*F(9,16) if mode=='asymmetric' else F(0))
                check(f'tree_expectation_gamma{gamma}_lambda{lam}_{mode}',expectation==anticipated)
                if mode=='exact':
                    check(f'exact_critic_variance_gamma{gamma}_lambda{lam}',variance==F(3,4)*gamma*gamma*(1+lam*lam))
                tree.append({'gamma':gamma,'lambda':lam,'critic':mode,'expected_policy_gradient':expectation,'variance':variance,'unbiased_undiscounted_root_gradient':F(3,4),'g_gamma_root':gamma*F(3,4),'outcomes':outcomes})
    check('fixed_enumeration_budget',paths==108)
    delayed={'gamma':F(9,10),'g_gamma_unweighted_visit':F(3,4),'gradient_start_discounted_objective':F(9,10)*F(3,4)}
    check('outer_time_discount_not_implicit',delayed['g_gamma_unweighted_visit']!=delayed['gradient_start_discounted_objective'])
    check('paper_simulation_days_arithmetic',F(1,100)*50000*1000/(3600*24)==F(625,108))
    assert len(checks)<=80
    result={'schema':'gae-primary-mechanism-check-v1','status':'passed','check_count':len(checks),'checks':checks,'paths_enumerated':paths,'design_sha256':DESIGN_SHA,'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'finite_examples':finite,'reset_example':{'deltas':flat_d,'correct':flat_a,'wrong_terminal':wrong_zero,'wrong_trace':wrong_trace},'baseline':{'true_value':true_v,'true_advantage':truth,'arbitrary_baseline_advantage':arbitrary,'true_gradient':gradient(truth),'arbitrary_baseline_gradient':gradient(arbitrary),'action_dependent_baseline_gradient':gradient(action_baseline)},'tree_cases':tree,'outer_discount_example':delayed,'limits':['Original exact finite arithmetic, not paper training reproduction.','108 enumerated paths, no RNG, automatic differentiation, learned weights or environment.','Variance relation checked for this exact-critic tree, not universal monotonicity theorem.']}
    with args.output.open('x',encoding='utf-8',newline='\n') as f:json.dump(encode(result),f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'passed','checks':len(checks),'paths':paths,'sha256':sha256(args.output.read_bytes()).hexdigest()}))


if __name__=='__main__':main()
