"""Exact finite-space policy-gradient/clip checks; no training or upstream imports."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import argparse, hashlib, json, math, platform

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'research/reading/rl-foundations-primary-check-plan.md'
checks = []
def out(x):
    if isinstance(x, F):
        return {'fraction':str(x),'float':float(x)}
    if isinstance(x, dict): return {k:out(v) for k,v in x.items()}
    if isinstance(x, (list,tuple)): return [out(v) for v in x]
    return x
def check(name, condition, values):
    assert condition, (name, values)
    checks.append({'name':name,'passed':True,'values':out(values)})
def mean(items): return sum(p*x for p,x in items)
def var(items):
    m = mean(items)
    return sum(p*(x-m)**2 for p,x in items)
def sigmoid(x): return 1/(1+math.exp(-x))
def logit(p): return math.log(float(p)/(1-float(p)))
def fd(fn,x,h=1e-6): return (fn(x+h)-fn(x-h))/(2*h)
def kl(p,q): return sum(float(a)*math.log(float(a/b)) for a,b in zip(p,q))

p=F(1,4)
bandit=[(1,p,F(3)),(0,1-p,F(1))]
reward_mean=sum(prob*r for a,prob,r in bandit)
gradient=F(3,8)
check('bandit_objective_and_score_identity', reward_mean==F(3,2) and sum(prob*(a-p) for a,prob,r in bandit)==0,
      {'J':reward_mean,'score_expectation':sum(prob*(a-p) for a,prob,r in bandit)})
baselines={'zero':F(0),'mean_reward':reward_mean,'large_constant':F(10),'variance_optimal':F(5,2)}
bandit_results={}
for name,b in baselines.items():
    items=[(prob,(r-b)*(a-p)) for a,prob,r in bandit]
    bandit_results[name]={'baseline':b,'gradient_mean':mean(items),'variance':var(items)}
check('all_fixed_baselines_preserve_expected_gradient',all(v['gradient_mean']==gradient for v in bandit_results.values()),bandit_results)
check('baseline_variance_is_not_automatically_improved',bandit_results['large_constant']['variance']>bandit_results['zero']['variance']>bandit_results['mean_reward']['variance']>bandit_results['variance_optimal']['variance']==0,bandit_results)
bstar=sum(prob*r*(a-p)**2 for a,prob,r in bandit)/sum(prob*(a-p)**2 for a,prob,r in bandit)
check('optimal_scalar_baseline_differs_from_mean_reward',bstar==F(5,2) and bstar!=reward_mean,{'b_star':bstar,'E_reward':reward_mean})
bad=sum(prob*(r-r)*(a-p) for a,prob,r in bandit)
check('action_dependent_baseline_can_destroy_gradient',bad==0 and gradient!=0,{'bad_gradient':bad,'true_gradient':gradient})
paired_mean=F(0); paired_loo=F(0)
for (a,pa,ra),(b,pb,rb) in product(bandit,repeat=2):
    paired_mean += pa*pb*((ra-(ra+rb)/2)*(a-p)+(rb-(ra+rb)/2)*(b-p))/2
    paired_loo += pa*pb*((ra-rb)*(a-p)+(rb-ra)*(b-p))/2
check('same_batch_mean_baseline_has_finite_sample_bias',paired_mean==gradient/2,{'N':2,'gradient':paired_mean,'true_gradient':gradient})
check('leave_one_out_baseline_preserves_expectation',paired_loo==gradient,{'gradient':paired_loo})
bandit_fd=fd(lambda z:3*sigmoid(z)+1-sigmoid(z),logit(p))
check('bandit_logit_gradient_finite_difference',abs(bandit_fd-float(gradient))<2e-8,{'finite_difference':bandit_fd,'exact':gradient,'error':abs(bandit_fd-float(gradient))})

old=(F(1,3),F(3,4),F(1,4))
new=(F(2,3),F(1,2),F(3,4))
last_rewards={(1,1):F(3),(1,0):F(-1),(0,1):F(2),(0,0):F(0)}
def paths(params):
    root,qa,qb=params
    rows=[]
    for a,b in product((1,0),repeat=2):
        branchq=qa if a else qb
        prob=(root if a else 1-root)*(branchq if b else 1-branchq)
        r0=F(a); r1=last_rewards[a,b]
        scores=(a-root,(b-qa) if a else F(0),(b-qb) if not a else F(0))
        rows.append({'a':a,'b':b,'prob':prob,'r0':r0,'r1':r1,'scores':scores})
    return rows
rows=paths(old)
J=sum(x['prob']*(x['r0']+x['r1']) for x in rows)
full=[sum(x['prob']*(x['r0']+x['r1'])*x['scores'][i] for x in rows) for i in range(3)]
rtg=[sum(x['prob']*(x['r0']+x['r1'] if i==0 else x['r1'])*x['scores'][i] for x in rows) for i in range(3)]
statebase=[sum(x['prob']*((x['r0']+x['r1']-J) if i==0 else (x['r1']-(F(2) if x['a'] else F(1,2))))*x['scores'][i] for x in rows) for i in range(3)]
expected=[F(5,9),F(1,4),F(1,4)]
check('two_step_tree_probability_reward_and_gradient',sum(x['prob'] for x in rows)==1 and J==F(4,3) and full==expected,{'rows':rows,'J':J,'gradient':full})
check('causality_reward_to_go_preserves_gradient',rtg==full,{'full_return':full,'reward_to_go':rtg})
check('conditional_state_baselines_preserve_gradient',statebase==full,{'gradient':statebase})
past_second=[sum(x['prob']*x['r0']*x['scores'][i] for x in rows) for i in (1,2)]
check('past_reward_score_terms_expectation_zero',past_second==[0,0],{'past_terms':past_second})
fullvar=var([(x['prob'],(x['r0']+x['r1'])*x['scores'][1]) for x in rows])
rtgvar=var([(x['prob'],x['r1']*x['scores'][1]) for x in rows])
check('reward_to_go_variance_in_this_tree',fullvar==F(3,16) and rtgvar==F(1,8),{'full':fullvar,'reward_to_go':rtgvar,'scope':'this coordinate and fixture only'})
def objective_logits(theta):
    return sum(float(x['prob'])*(float(x['r0']+x['r1'])) for x in paths(tuple(sigmoid(t) for t in theta)))
theta=[logit(x) for x in old]
errors=[]; fd_values=[]
for i in range(3):
    def coordinate(value):
        candidate=theta.copy();candidate[i]=value
        return objective_logits(candidate)
    val=fd(coordinate,theta[i]);fd_values.append(val);errors.append(abs(val-float(expected[i])))
check('three_parameter_tree_finite_difference',max(errors)<2e-8,{'gradients':fd_values,'expected':expected,'errors':errors})

weighted=sum(prob*((F(3,4) if a else F(1,4))/prob)*r for a,prob,r in bandit)
check('one_step_importance_ratio_changes_distribution',weighted==F(5,2),{'weighted':weighted,'old_unweighted':reward_mean})
check('zero_support_cannot_be_repaired_by_reweighting',F(3,4)*3+F(1,4)*1!=F(1,4)*1,
      {'new_expectation':F(5,2),'old_support_only_weighted_contribution':F(1,4),'missing_mass':F(3,4),'undefined_ratio_at_missing_action':True})
newrows=paths(new)
true_new=sum(x['prob']*(x['r0']+x['r1']) for x in newrows)
trajectory_weighted=sum(o['prob']*(n['prob']/o['prob'])*(o['r0']+o['r1']) for o,n in zip(rows,newrows))
local_weighted=F(0)
for x in rows:
    oq=old[1] if x['a'] else old[2];nq=new[1] if x['a'] else new[2]
    local_ratio=nq/oq if x['b'] else (1-nq)/(1-oq)
    local_weighted+=x['prob']*local_ratio*(x['r0']+x['r1'])
check('full_trajectory_ratio_and_last_action_ratio_differ',true_new==trajectory_weighted==F(11,6) and local_weighted==F(5,3),{'new_J':true_new,'full_ratio':trajectory_weighted,'last_action_ratio_only':local_weighted})

epsilon=F(1,5)
def clipped(r,a):return min(r*a,min(max(r,1-epsilon),1+epsilon)*a)
def piecewise(r,a):return (min(r,1+epsilon) if a>=0 else max(r,1-epsilon))*a
grid=[F(1,2),F(4,5),F(1),F(6,5),F(3,2)]
grid_values={str(a):[clipped(r,a) for r in grid] for a in (F(2),F(-2))}
check('ppo_clip_matches_piecewise_both_signs',all(clipped(r,a)==piecewise(r,a) for r,a in product(grid,(F(2),F(-2)))),{'ratios':grid,'values':grid_values})
check('clamp_without_min_is_wrong_in_two_directions',clipped(F(1,2),F(2))==1 and clipped(F(3,2),F(-2))==-3,{'positive_low_correct':clipped(F(1,2),F(2)),'positive_low_clamp_only':F(8,5),'negative_high_correct':clipped(F(3,2),F(-2)),'negative_high_clamp_only':F(-12,5)})
clip_fd=[]
for r,a in product((F(1,2),F(1),F(3,2)),(F(2),F(-2))):
    expected_slope=a if (a>0 and r<1+epsilon) or (a<0 and r>1-epsilon) else F(0)
    estimated=fd(lambda x:clipped(x,float(a)),float(r))
    clip_fd.append({'r':r,'advantage':a,'expected_slope':expected_slope,'finite_difference':estimated,'error':abs(estimated-float(expected_slope))})
check('clip_gradients_away_from_kinks',max(x['error'] for x in clip_fd)<2e-8,clip_fd)
def policy_surrogate(q):return F(1,2)*clipped(2*q,F(1))+F(1,2)*clipped(2*(1-q),F(-1))
near=F(3,5);far=F(99,100)
check('clip_objective_plateau_is_not_a_hard_ratio_constraint',policy_surrogate(near)==policy_surrogate(far)==F(1,5) and 2*far>1+epsilon and 2*(1-far)<1-epsilon,
      {'near_value':policy_surrogate(near),'far_value':policy_surrogate(far),'far_ratios':[2*far,2*(1-far)],'KL_old_new':kl([F(1,2)]*2,[far,1-far]),'KL_new_old':kl([far,1-far],[F(1,2)]*2)})
one_step_theta=4*F(1,2);one_step_p=sigmoid(float(one_step_theta))
check('one_analytic_step_can_cross_clip_threshold',one_step_p>float(near),{'initial_logit':0,'gradient_at_initial':F(1,2),'learning_rate':4,'new_logit':one_step_theta,'new_p':one_step_p,'ratios':[2*one_step_p,2*(1-one_step_p)]})
sample_kl=math.log(float(F(1,2)/near));full_kl=kl([F(1,2)]*2,[near,1-near])
check('sample_log_ratio_kl_estimate_can_be_negative',sample_kl<0<full_kl,{'one_sample_estimate':sample_kl,'full_KL_old_new':full_kl})
check('old_and_reference_policy_play_different_roles',kl([near,1-near],[near,1-near])==0 and kl([near,1-near],[F(1,2)]*2)>0,{'old_new_ratios':[1,1],'old_new_KL':0,'new_reference_KL':kl([near,1-near],[F(1,2)]*2)})

rewards=[F(1),F(2)];values=[F(1,2),F(3,2),F(2)];gamma=F(9,10);lam=F(4,5)
def cumsum(xs,discount):
    result=[];acc=F(0)
    for x in reversed(xs):
        acc=x+discount*acc;result.append(acc)
    return list(reversed(result))
deltas=[rewards[t]+gamma*values[t+1]-values[t] for t in range(2)]
gae=cumsum(deltas,gamma*lam)
returns=cumsum(rewards+[values[-1]],gamma)[:-1]
check('gae_exact_arithmetic_and_separate_value_target',deltas==[F(37,20),F(23,10)] and gae==[F(1753,500),F(23,10)] and returns==[F(221,50),F(19,5)],{'deltas':deltas,'GAE':gae,'value_targets':returns,'GAE_plus_V':[gae[i]+values[i] for i in range(2)]})
gae_lam1=cumsum(deltas,gamma)
check('lambda_one_telescopes',gae_lam1==[returns[i]-values[i] for i in range(2)],{'GAE_lambda1':gae_lam1})
terminal_returns=cumsum(rewards+[F(0)],gamma)[:-1]
check('termination_differs_from_time_truncation',terminal_returns==[F(14,5),F(2)] and terminal_returns!=returns,{'terminal_targets':terminal_returns,'truncation_targets':returns})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    report={'status':'passed','kind':'original_exact_arithmetic_and_finite_differences_not_training',
            'python':platform.python_version(),'plan_sha256':hashlib.sha256(PLAN.read_bytes()).hexdigest(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'count':len(checks),'finite_difference_coordinates':10,'finite_difference_h':1e-6,'tolerance':2e-8,'checks':checks}
    encoded=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.output:
        target=args.output.resolve()
        with target.open('x',encoding='utf8',newline='\n') as f:f.write(encoded)
        print(json.dumps({'path':str(target),'count':len(checks),'status':'passed','sha256':hashlib.sha256(target.read_bytes()).hexdigest()},ensure_ascii=False))
    else: print(encoded,end='')
if __name__=='__main__': main()
