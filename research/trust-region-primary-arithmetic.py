"""Original deterministic finite checks; no upstream execution or RL training."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DESIGN=ROOT/'research/reading/trust-region-primary-arithmetic-design.md'
DESIGN_SHA='de42f0305893853d28f3b6e19708cdb65626371a80d8b0149ec0289a5b5302a6'
CHECKS=[]; FD=[]

def check(name, condition):
    CHECKS.append({'name':name,'passed':bool(condition)})
    if not condition:raise AssertionError(name)

def near(a,b,tol=1e-12):return abs(float(a)-float(b))<=tol
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def matvec(a,x):return [dot(row,x) for row in a]
def transpose(a):return [list(x) for x in zip(*a)]
def solve2(a,b):
    det=a[0][0]*a[1][1]-a[0][1]*a[1][0]
    return [(b[0]*a[1][1]-a[0][1]*b[1])/det,(a[0][0]*b[1]-b[0]*a[1][0])/det]
def sigmoid(z):return 1/(1+math.exp(-z))
def logit(p):return math.log(p/(1-p))
def softmax(z):
    ex=[math.exp(v-max(z)) for v in z];total=sum(ex)
    return [v/total for v in ex]
def binary(p):return [p,1-p]
def kl(q,p):return sum(x*math.log(x/y) for x,y in zip(q,p) if x)
def bk(p,q):return kl(binary(p),binary(q))
def variance(weights,x):
    mean=dot(weights,x)
    return dot(weights,[(v-mean)**2 for v in x])
def estimators(q,p):
    lr=[math.log(y/x) for x,y in zip(q,p)]
    return [[-v for v in lr],[v*v/2 for v in lr],[math.expm1(v)-v for v in lr]]
def fd(label,fn,z,analytic):
    for i,want in enumerate(analytic):
        lo=list(z);hi=list(z);lo[i]-=1e-6;hi[i]+=1e-6
        got=(fn(hi)-fn(lo))/(2e-6);error=abs(got-want)
        FD.append({'objective':label,'coordinate':i,'analytic':want,'finite_difference':got,'absolute_error':error})
        check(f'fd_{label}_{i}',error<2e-8)

def execute():
    check('fixed_design_identity',sha256(DESIGN.read_bytes()).hexdigest()==DESIGN_SHA)
    q=[.2,.3,.5];p=[.1,.6,.3];ks=estimators(q,p);means=[dot(q,k) for k in ks]
    check('k1_value_q_to_p',near(means[0],kl(q,p)))
    check('k3_value_q_to_p',near(means[2],kl(q,p)))
    reverse=[(y/x)*math.log(y/x)-(y/x-1) for x,y in zip(q,p)]
    check('reverse_estimator_p_to_q',near(dot(q,reverse),kl(p,q)))
    check('k3_nonnegative',all(v>=0 for v in ks[2]))
    check('k2_not_exact_this_example',not near(means[1],kl(q,p)))
    z=[math.log(x) for x in p]
    lr=[math.log(y/x) for x,y in zip(q,p)]
    gradients=[[p[i]-q[i] for i in range(3)],
               [sum(q[x]*lr[x]*((x==i)-p[i]) for x in range(3)) for i in range(3)],
               [p[i]-q[i] for i in range(3)]]
    for j in range(3):fd(f'fixed_q_k{j+1}',lambda zz,j=j:dot(q,estimators(q,softmax(zz))[j]),z,gradients[j])
    skewq=[.999,.001];skewp=[.5,.5];skewks=estimators(skewq,skewp)
    skewvars=[variance(skewq,k) for k in skewks]
    check('k3_variance_not_universally_smaller',skewvars[2]>skewvars[0])
    check('support_missing_mass',near((.5-1-math.log(.5))-math.log(2),-.5))
    check('k2_generator_not_globally_convex',(1-math.log(math.e**2))/(math.e**2)**2<0)
    estimator_report={'q':q,'p':p,'per_event_k1_k2_k3':ks,'means':means,'variances':[variance(q,k) for k in ks],'gradients_fixed_q':gradients,'reverse_kl':kl(p,q),'skew_q':skewq,'skew_p':skewp,'skew_variances':skewvars,'support_counterexample':{'q':[1,0],'p':[.5,.5],'k1_mean':math.log(2),'k3_mean':math.log(2)-.5}}

    normal=[]
    for mu in [.1,1.]:
        a=mu;b=-mu*mu/2
        el2=a*a+b*b; el4=3*a**4+6*a*a*b*b+b**4
        k2_mean=el2/2;k2_var=(el4-el2**2)/4
        true=mu*mu/2; k3_var=math.expm1(mu*mu)-mu*mu
        # E[(exp(L)-1-L)^2] from the normal moment generating function.
        er2=math.exp(mu*mu);erl=mu*mu/2;el=b
        k3_second=er2+1+el2-2-2*erl+2*el
        check(f'normal_k2_mean_{mu}',near(k2_mean,true+mu**4/8))
        check(f'normal_k2_variance_{mu}',near(k2_var,mu**4/2+mu**6/4))
        check(f'normal_k3_variance_{mu}',near(k3_second-true*true,k3_var))
        normal.append({'mu':mu,'true_kl':true,'k2_mean':k2_mean,'k2_relative_bias':(k2_mean-true)/true,'relative_stdev':[mu/true,math.sqrt(k2_var)/true,math.sqrt(k3_var)/true],'probability_k1_negative':.5*math.erfc(mu/(2*math.sqrt(2)))})

    current=[.4,.8,.3];reference=[.5,.6,.1];old=[.7,.9,.2]
    def paths(values):
        a,b,c=values
        return [a*b,a*(1-b),(1-a)*c,(1-a)*(1-c)]
    seq=kl(paths(current),paths(reference))
    k0,ka,kb=[bk(x,y) for x,y in zip(current,reference)]
    chain=k0+current[0]*ka+(1-current[0])*kb
    wrong=k0+old[0]*ka+(1-old[0])*kb
    check('sequence_chain_rule',near(seq,chain))
    check('old_prefix_not_current_prefix',not near(seq,wrong))
    check('fixed_two_token_mean',near(seq/2,chain/2))
    def full(zz):return kl(paths([sigmoid(x) for x in zz]),paths(reference))
    def frozen(zz):
        pp=[sigmoid(x) for x in zz]
        return bk(pp[0],reference[0])+current[0]*bk(pp[1],reference[1])+(1-current[0])*bk(pp[2],reference[2])
    localgrad=[x*(1-x)*(logit(x)-logit(y)) for x,y in zip(current,reference)]
    gradfrozen=[localgrad[0],current[0]*localgrad[1],(1-current[0])*localgrad[2]]
    gradfull=list(gradfrozen);gradfull[0]+=current[0]*(1-current[0])*(ka-kb)
    fd('sequence_full',full,[logit(x) for x in current],gradfull)
    fd('sequence_frozen_prefix',frozen,[logit(x) for x in current],gradfrozen)
    check('sequence_prefix_gradient_nonzero',not near(gradfull[0],gradfrozen[0]))
    seq_report={'current_A_probabilities':current,'reference':reference,'old':old,'current_paths':paths(current),'reference_paths':paths(reference),'complete_sequence_kl':seq,'chain_kl':chain,'wrong_old_prefix_value':wrong,'fixed_two_token_mean':seq/2,'complete_gradient':gradfull,'frozen_prefix_gradient':gradfrozen,'missing_root_term':current[0]*(1-current[0])*(ka-kb)}

    state_kl=[bk(.5,sigmoid(.04)),bk(.5,sigmoid(4))]
    state_mean=dot([.99,.01],state_kl)
    check('shared_parameter_mean_passes',state_mean<.02)
    check('shared_parameter_max_fails',max(state_kl)>.02)

    matrix=[[F(4),F(1)],[F(1),F(3)]];g=[F(1),F(2)]
    x=[F(0),F(0)];r=g[:];direction=r[:];cg_trace=[]
    for i in range(2):
        rr=dot(r,r);ap=matvec(matrix,direction);alpha=rr/dot(direction,ap)
        x=[u+alpha*v for u,v in zip(x,direction)];rn=[u-alpha*v for u,v in zip(r,ap)]
        cg_trace.append({'iteration':i+1,'x':x[:],'residual':rn[:],'residual_squared':dot(rn,rn)})
        if dot(rn,rn)==0:break
        beta=dot(rn,rn)/rr;direction=[u+beta*v for u,v in zip(rn,direction)];r=rn
    check('cg_exact_two_iterations',x==[F(1,11),F(7,11)] and len(cg_trace)==2)
    check('cg_vs_independent_inverse',x==solve2(matrix,g))
    delta=.02;scale=math.sqrt(2*delta/float(dot(x,matvec(matrix,x))))
    step=[scale*float(v) for v in x]
    check('quadratic_step_budget',near(dot(step,matvec(matrix,step))/2,delta))
    oldp=.1;oldz=logit(oldp);initial=math.sqrt(2*.5/.09);trials=[];accepted=None
    for fraction in [1.,.5,.25,.125]:
        step_length=initial*fraction;newp=sigmoid(oldz+step_length)
        actual_kl=bk(oldp,newp);improvement=newp-oldp;ok=actual_kl<=.5 and improvement>0
        trials.append({'fraction':fraction,'logit_step':step_length,'quadratic_kl':.5*.09*step_length**2,'actual_kl':actual_kl,'surrogate_improvement':improvement,'accepted':ok})
        if ok:accepted=fraction;break
    check('full_quadratic_step_can_violate_actual_kl',trials[0]['actual_kl']>.5)
    check('backtracking_accepted_within_budget',accepted is not None and trials[-1]['actual_kl']<=.5)
    check('backtracking_not_full_step',accepted!=1.)

    gamma=F(1,2);rho0=[F(1),F(0)];reward=[F(0),F(1)]
    policy_old=[F(3,4),F(1,4)];policy_new=[F(1,2),F(3,4)]
    def dynamics(policy):return [[v,1-v] for v in policy]
    def system(p):return [[F(i==j)-gamma*p[i][j] for j in range(2)] for i in range(2)]
    po=dynamics(policy_old);pn=dynamics(policy_new)
    vo=solve2(system(po),reward);vn=solve2(system(pn),reward)
    ro=solve2(transpose(system(po)),rho0);rn=solve2(transpose(system(pn)),rho0)
    advantages=[[reward[s]+gamma*vo[a]-vo[s] for a in range(2)] for s in range(2)]
    abar=[dot([policy_new[s],1-policy_new[s]],advantages[s]) for s in range(2)]
    jo=dot(rho0,vo);jn=dot(rho0,vn);surrogate=jo+dot(ro,abar)
    tv=max(abs(a-b) for a,b in zip(policy_old,policy_new));epsilon=max(abs(v) for row in advantages for v in row)
    bound=4*epsilon*gamma*tv*tv/(1-gamma)**2
    check('performance_difference_identity',jn-jo==dot(rn,abar))
    check('surrogate_uses_old_states',surrogate-jo==dot(ro,abar))
    check('new_return_not_old_state_surrogate',jn!=surrogate)
    check('theorem_tv_bound',abs(jn-surrogate)<=bound)
    check('discounted_occupancy_normalization',sum(ro)==sum(rn)==1/(1-gamma))
    returns=[]
    for name,p,v in [('old',po,jo),('new',pn,jn)]:
        dist=rho0[:];discount=F(1);total=F(0)
        for _ in range(100):
            total+=discount*dot(dist,reward)
            dist=[sum(dist[s]*p[s][sp] for s in range(2)) for sp in range(2)]
            discount*=gamma
        check(f'direct_100_step_return_{name}',near(total,v))
        returns.append({'policy':name,'sum_100':float(total),'bellman':float(v),'absolute_error':float(abs(total-v))})
    # Both actions now deterministically lead to state zero: explicitly build
    # the induced matrices, rather than merely asserting the theoretical fact.
    identical_old=[[a+(1-a),F(0)] for a in policy_old]
    identical_new=[[a+(1-a),F(0)] for a in policy_new]
    transition_norm=max(sum(abs(x-y) for x,y in zip(a,b)) for a,b in zip(identical_old,identical_new))
    check('transition_difference_norm_can_be_strict',transition_norm==0 and transition_norm<2*tv)
    check('finite_difference_budget',len(FD)==15)
    return {'estimators':estimator_report,'normal_analytic_moments':normal,'sequence':seq_report,'mean_vs_max_shared_parameter':{'old_theta':0,'new_theta':.04,'features':[1,100],'weights':[.99,.01],'per_state_kl':state_kl,'mean':state_mean,'max':max(state_kl),'delta':.02},'conjugate_gradient':{'F':matrix,'g':g,'trajectory':cg_trace,'solution':x,'scale':scale,'scaled_step':step},'line_search':trials,'mdp':{'gamma':gamma,'initial':rho0,'state_reward':reward,'old_A_probs':policy_old,'new_A_probs':policy_new,'old_V':vo,'new_V':vn,'old_occupancy':ro,'new_occupancy':rn,'old_advantages':advantages,'new_action_average_advantage':abar,'old_return':jo,'new_return':jn,'surrogate':surrogate,'alpha_max_tv':tv,'epsilon':epsilon,'tv_bound':bound,'direct_100_steps':returns}}

def encode(x):
    if isinstance(x,F):return str(x)
    raise TypeError(type(x))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=Path(args.output)
    if out.exists():raise FileExistsError(out)
    result={'schema':'trust-region-primary-arithmetic-v1','created_utc':datetime.now(timezone.utc).isoformat(),'design_sha256':sha256(DESIGN.read_bytes()).hexdigest(),'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        result['results']=execute();result['status']='passed'
    except Exception as e:
        result['status']='failed';result['failure']=repr(e)
    result.update(checks=CHECKS,check_count=len(CHECKS),finite_differences=FD,finite_difference_coordinates=len(FD),max_difference_error=max([r['absolute_error'] for r in FD] or [0]),limits=['Original fixed arithmetic, not upstream training reproduction.','No RNG/ML dependency/environment/model/training.','Previously frozen GRPO current-weighted estimator gradients were cited, not rerun.'])
    with out.open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2,default=encode);f.write('\n')
    print(json.dumps({'status':result['status'],'check_count':len(CHECKS),'fd_coordinates':len(FD),'max_error':result['max_difference_error'],'output_sha256':sha256(out.read_bytes()).hexdigest()}))
    if result['status']!='passed':raise SystemExit(1)

if __name__=='__main__':main()
