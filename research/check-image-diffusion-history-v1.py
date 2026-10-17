"""Finite independent calculations for new historical explanations, no model runs."""
from pathlib import Path
from datetime import datetime, timezone
from fractions import Fraction as F
import json, math, hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/image-diffusion-history-arithmetic-v1.json'
assert not OUT.exists(), 'Keep first evidence; do not overwrite or rerun.'
checks = []
def same(name, actual, expected):
    assert math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12), (name, actual, expected)
    checks.append({'name': name, 'actual': float(actual), 'expected': float(expected)})

h = F(2, 5)
a = 1 - h/2
same('Langevin one-step variance from N(0,1)', a*a+h, F(26,25))
V = h/(1-a*a)
same('Langevin invariant variance', V, F(10,9))
same('Langevin fixed-point variance equation', a*a*V+h, V)
same('Removing stochastic term shrinks variance', a*a, F(16,25))
for step in [F(1,10), F(1,2), F(1), F(3)]:
    same('Stable variance identity h='+str(step), step/(1-(1-step/2)**2), 1/(1-step/4))

L = [F(1),F(4)]
def moments(p):
    y = [v/q for v,q in zip(L,p)]
    mean = sum(q*v for q,v in zip(p,y))
    variance = sum(q*(v-mean)**2 for q,v in zip(p,y))
    return mean, variance
uniform = moments([F(1,2),F(1,2)])
weighted = moments([F(1,5),F(4,5)])
same('Uniform loss estimate mean', uniform[0], 5)
same('Uniform loss estimate variance', uniform[1], 9)
same('Weighted loss estimate mean', weighted[0], 5)
same('Weighted loss estimate variance', weighted[1], 0)
same('Omitting inverse-probability weight changes objective', F(1,5)*L[0]+F(4,5)*L[1], F(17,5))
same('Average rather than sum requires another divisor', weighted[0]/2, F(5,2))

abar_s, abar_t = F(3,5), F(1,10)
beta = 1-abar_t/abar_s
tilde = (1-abar_s)/(1-abar_t)*beta
same('Respaced beta', beta, F(5,6))
same('Respaced posterior beta', tilde, F(10,27))
same('Geometric variance midpoint', math.exp(.5*math.log(beta)+.5*math.log(tilde)), F(5,9))
same('Arithmetic midpoint differs', (beta+tilde)/2, F(65,108))

alpha, beta_old = F(16,25), F(9,25)
abar = alpha**2
xt, eps = .5, 1.
x0 = (xt-math.sqrt(1-abar)*eps)/math.sqrt(abar)
mu = (xt-float(beta_old)/math.sqrt(1-abar)*eps)/math.sqrt(alpha)
# Independent Gaussian posterior by precision weighting, with x0 inferred above.
post_variance = 1/(1/(1-float(alpha))+float(alpha)/float(beta_old))
post_mean = post_variance*(math.sqrt(alpha)*x0/(1-float(alpha))+math.sqrt(alpha)*xt/float(beta_old))
same('Eq12 RHS matches previous-state mean, not x0', mu, post_mean)
same('Reconstructed x0 gives original noisy point', math.sqrt(abar)*x0+math.sqrt(1-abar)*eps, xt)
assert abs(x0-mu)>.4
checks.append({'name':'Two distinct output variables', 'x0':x0, 'mean_previous':mu, 'different':True})

sigma, e, score = .3, -.7, 1.2
same('Sigma squared weighted DSM equals epsilon MSE', sigma**2/2*(score+e/sigma)**2, .5*(sigma*score+e)**2)
T, delta = 1000, .008
f = lambda t: math.cos((t/T+delta)/(1+delta)*math.pi/2)**2
ideal = [f(t)/f(0) for t in range(T+1)]
betas = [min(.999,1-ideal[t]/ideal[t-1]) for t in range(1,T+1)]
same('Ideal cosine starts at one', ideal[0], 1)
same('Clipped cosine last beta', betas[-1], .999)
actual_terminal = math.prod(1-b for b in betas)
assert actual_terminal > ideal[-1] and actual_terminal > 0
checks.append({'name':'Clipping changes actual cumulative terminal signal','ideal':ideal[-1],'actual_product':actual_terminal,'different':True})
same('Three seeds presentations per configuration', 4000*32*3, 384000)
same('Two paired hardware configurations total work', 4000*32*3*2, 768000)
same('Ten noise levels times one hundred inner updates', 10*100, 1000)

b=Path(__file__).read_bytes()
report={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'Exact rational and scalar math, original examples; no randomness/model/training/metric run',
 'script':{'path':Path(__file__).relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()},
 'checks':checks,'passed':True,'count':len(checks),
 'limits':['No neural training or GPU execution','NLL/FID values in prose are reported historical source values, not recomputed','Finite loss importance example does not establish optimal gradient sampling']}
with OUT.open('x',encoding='utf-8') as f:
    json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'checks':len(checks),'passed':True,'x0':x0,'mean_previous':mu,'cosine_actual_terminal':actual_terminal}))
