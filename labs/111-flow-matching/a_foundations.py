"""Original finite FM calculations. No Torch, model, optimizer, data or network."""
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import math
import platform

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent/'results/a-foundations-v1.json'
assert not OUT.exists(), 'Preserve the first report; use a new version for a new run.'
OUT.parent.mkdir(parents=True,exist_ok=True)
checks=[]
def check(name,result):
    checks.append(dict(name=name,passed=True,result=result))
def close(a,b,tol=1e-9):
    assert abs(a-b)<=tol,(a,b,tol)
def identity(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())

# 1. Exact four-coordinate path; the velocity has the same shape, not a next image.
x0=[F(2),F(-1),F(0),F(3)];x1=[F(0),F(3),F(2),F(-1)]
u=[b-a for a,b in zip(x0,x1)]
rows=[]
for t in [F(0),F(1,4),F(1,2),F(1)]:
    z=[(1-t)*a+t*b for a,b in zip(x0,x1)]
    rows.append({'t':float(t),'x_t':list(map(float,z))})
assert u==[-2,4,2,-4] and rows[1]['x_t']==[1.5,0.0,0.5,2.0]
pred=[-1,3,2,-3];loss=sum((p-v)**2 for p,v in zip(pred,u))/4
assert loss==F(3,4)
check('affine_pair_and_MSE',{'x0':list(map(float,x0)),'x1':list(map(float,x1)),
                           'velocity':list(map(float,u)),'path':rows,'predicted_velocity':pred,'mean_loss':float(loss)})

# 2. Time reversal needs a sign; nonlinear reparameterization needs a derivative.
t=F(1,4);g=t*t;d=[2*t*v for v in u]
z=[(1-g)*a+g*b for a,b in zip(x0,x1)]
assert z==[F(15,8),F(-3,4),F(1,8),F(11,4)] and d==[-1,2,1,-2]
check('clock_chain_rule',{'t':float(t),'g_t':float(g),'x_g_t':list(map(float,z)),
                         'd_x_g_t':list(map(float,d)),'reverse_velocity':list(map(float,[-v for v in u])),
                         'forgetting_clock_derivative_changes_target':True})

# 3. Positive sigma_min makes the conditional endpoint a Gaussian around data.
s=F(1,10);v=[b-(1-s)*a for a,b in zip(x0,x1)]
endpoint=[s*a+b for a,b in zip(x0,x1)]
assert endpoint==[F(1,5),F(29,10),F(2),F(-7,10)]
for t in [F(0),F(1,3),F(1)]:
    sigma=1-(1-s)*t;z=[sigma*a+t*b for a,b in zip(x0,x1)]
    assert [(b-(1-s)*q)/sigma for b,q in zip(x1,z)]==v
check('positive_endpoint_noise',{'sigma_min':float(s),'terminal_sample':list(map(float,endpoint)),
                               'velocity':list(map(float,v)),'terminal_is_not_exact_x1':True})

# 4. Finite conditional expectation identity, independently expanded polynomial.
targets=[F(2),F(-2)];weights=[F(3,4),F(1,4)]
mean=sum(w*v for w,v in zip(weights,targets));variance=sum(w*(v-mean)**2 for w,v in zip(weights,targets))
assert mean==1 and variance==3
trials=[]
for a in [F(-3),F(0),F(1),F(5,2)]:
    cfm=sum(w*(a-v)**2 for w,v in zip(weights,targets));fm=(a-mean)**2
    gradient=sum(2*w*(a-v) for w,v in zip(weights,targets))
    assert cfm-fm==variance and gradient==2*(a-mean)
    trials.append({'prediction':float(a),'CFM':float(cfm),'FM':float(fm),'gradient_both':float(gradient)})
check('conditional_mean_loss_decomposition',{'posterior_weights':[.75,.25],'targets':[2,-2],
                                          'best_prediction':1,'irreducible_variance':3,'trials':trials})

# 5. Exact Gaussian marginal path: both endpoints have covariance I, independent pairs.
mu=[2.0,-1.0];start=[1.0,1.0]
def variance_t(t):return (1-t)**2+t*t
def velocity(t,x):
    q=variance_t(t);k=(2*t-1)/q
    return [m+k*(z-t*m) for z,m in zip(x,mu)]
def exact(t):return [t*m+math.sqrt(variance_t(t))*a for a,m in zip(start,mu)]
path=[]
for t in [0.0,.25,.5,.75,1.0]:
    z=exact(t);v=velocity(t,z)
    if 0<t<1:
        h=1e-6;fd=[(b-a)/(2*h) for a,b in zip(exact(t-h),exact(t+h))]
        for a,b in zip(v,fd):close(a,b,1e-8)
    path.append({'t':t,'x':z,'velocity':v})
first=velocity(0,start);one_step=[a+b for a,b in zip(start,first)]
assert one_step==mu and exact(1)==[3.0,0.0]
mid=exact(.5);chord=[a+.5*m for a,m in zip(start,mu)]
assert abs((mid[0]-start[0])*mu[1]-(mid[1]-start[1])*mu[0])>.1
check('straight_conditionals_do_not_make_one_step_marginal',{'mean':mu,'initial':start,
       'exact_path':path,'straight_chord_midpoint':chord,'one_Euler_step':one_step,'exact_endpoint':exact(1),
       'model_error':0,'learned_model':False})

# 6. Conditional noise remains even with the exact marginal velocity.
irreducible=[]
for t in [0.0,.25,.5,.75,1.0]:
    S=variance_t(t);c=2*t-1
    conditional_variance=2-c*c/S
    close(conditional_variance,1/S)
    irreducible.append({'t':t,'per_coordinate_MSE':conditional_variance,'two_coordinate_sum':2*conditional_variance})
check('nonzero_minimum_regression_loss',irreducible)

# 7. Continuity equation checked using independent central differences in time and space.
def density(t,x):
    S=variance_t(t);return math.exp(-(x-2*t)**2/(2*S))/math.sqrt(2*math.pi*S)
def current(t,x):return density(t,x)*(2+(2*t-1)/variance_t(t)*(x-2*t))
residuals=[]
for t in [.1,.3,.5,.8,.9]:
    for x in [-2.0,0.0,1.0,3.0]:
        h=1e-5
        residual=(density(t+h,x)-density(t-h,x)+current(t,x+h)-current(t,x-h))/(2*h)
        assert abs(residual)<1e-8,(t,x,residual)
        residuals.append({'t':t,'x':x,'residual':residual})
check('Gaussian_mass_conservation',{'cases':residuals,'max_absolute_residual':max(abs(r['residual']) for r in residuals)})

# 8. Equal function evaluations, not equal step count, for x'=x on [0,1].
solver_rows=[]
for evaluations in [4,8,16,32]:
    for method,per_step in [('euler',1),('midpoint',2),('rk4',4)]:
        steps=evaluations//per_step;h=1/steps;x=1.0;calls=0
        def f(y):
            global calls
            calls+=1;return y
        for _ in range(steps):
            k1=f(x)
            if method=='euler':x+=h*k1
            elif method=='midpoint':x+=h*f(x+.5*h*k1)
            else:
                k2=f(x+.5*h*k1);k3=f(x+.5*h*k2);k4=f(x+h*k3)
                x+=h*(k1+2*k2+2*k3+k4)/6
        assert calls==evaluations
        multiplier=1+h+(h*h/2 if method!='euler' else 0)+(h**3/6+h**4/24 if method=='rk4' else 0)
        close(x,multiplier**steps)
        solver_rows.append({'method':method,'steps':steps,'NFE':calls,'endpoint':x,'absolute_error':abs(x-math.e)})
check('steps_versus_NFE',solver_rows)

# 9. Source sign discrepancy: derive score from log Gaussian, not the printed shortcut.
alpha=.6;sigma=.8;data=2.0;x=1.0;beta=2.0
score=-(x-alpha*data)/(sigma*sigma)
logp=lambda y:-(y-alpha*data)**2/(2*sigma*sigma)-math.log(math.sqrt(2*math.pi)*sigma)
h=1e-6;close(score,(logp(x+h)-logp(x-h))/(2*h),1e-9)
by_score=.5*beta*(x+score)
by_path=-.5*beta*(alpha*alpha*x-alpha*data)/(1-alpha*alpha)
printed_eq46=-.5*beta*(score-x)
close(by_score,by_path);close(by_path,1.3125);close(printed_eq46,.6875)
assert abs(by_path-printed_eq46)>.6
check('paper_score_sign_audit',{'source':'arxiv2210.02747v2 pp18-20 eq40/43/46',
       'alpha':alpha,'sigma':sigma,'data':data,'x':x,'beta':beta,'score_direct_derivative':score,
       'velocity_from_probability_flow':by_score,'velocity_from_affine_path':by_path,
       'eq46_if_s_means_true_score':printed_eq46,'historical_training_code_checked':False})

# 10. Conditional OT does not make the independently sampled endpoint coupling optimal.
mu2=F(2)**2+F(-1)**2;independent_cost=2*2+mu2;translation_cost=mu2
assert independent_cost==9 and translation_cost==5
check('conditional_OT_is_not_global_pairing',{'two_dimensional_independent_pair_cost':9,
      'translation_coupling_cost':5,'same_Gaussian_marginals':True,'model_training':False})

# 11. Geometry of the upstream checkerboard generator; no random sample or model.
scale=F(45,100);unscaled_area=F(8);area=unscaled_area/(scale*scale);p=1/area
assert p==F(81,3200) and p!=F(1,32)
check('upstream_notebook_density_label',{'occupied_unit_squares':8,'division_scale':float(scale),
       'occupied_area':float(area),'density':float(p),'density_exact':str(p),'upstream_colorbar_comment':1/32,
       'scope':'cell7 generator geometry versus cell21 comment; no training or saved output alteration'})

sources=['research/manifests/multimodal-flow-primary-v1.json','research/manifests/multimodal-flow-code-v1.json',
         '.references/multimodal-flow/primary-v1/flow-matching-v2.pdf',
         '.references/multimodal-flow/primary-v1/repo/examples/2d_flow_matching.ipynb']
report={'created_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
        'script':identity('labs/111-flow-matching/a_foundations.py'),'sources':[identity(p) for p in sources],
        'passed':True,'checks':checks,'model_runs':0,'optimizer_steps':0,'network_calls':0,'GPU_used':False,
        'scope':'exact fractions, deterministic formulas, finite differences and small scalar ODE integration; no model benchmark',
        'upstream_saved_logs_are_this_run':False,'old_checks_rerun':False}
OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
print(json.dumps({'passed':True,'checks':len(checks),'output':OUT.relative_to(ROOT).as_posix(),'model_runs':0},ensure_ascii=False))
