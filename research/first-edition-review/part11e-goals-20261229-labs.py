"""Compare a complete clipping sweep, the six real entries, and nine illustrative stopping policies."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import math
import torch
from part11_proof import ROOT,COURSE,digest,listings,save
from part11_evidence import record

SELF=Path(__file__).resolve()
PAGE=COURSE+'ppo-clipping.md'


def scalar():
    rows=[]
    for a,n in product((2,-2),range(50,151)):
        r=F(n,100)
        def value(x):
            return a*(min(x,F(6,5)) if a>0 else max(x,F(4,5)))
        h=F(1,10000)
        left=(value(r)-value(r-h))/h
        right=(value(r+h)-value(r))/h
        assert left.denominator==right.denominator==1
        rows.append([a,n,min(120,max(80,n))*a,int(100*value(r)),int(left),int(right)])
    assert [row[:2] for row in rows if row[-2]!=row[-1]]==[[2,120],[-2,80]]
    return rows


def decisions():
    # Precompute all scores independently of which check breaks the loop.
    probabilities=[.5,.55,.625,.70]
    kl=[-.5*math.log(4*p*(1-p)) for p in probabilities]
    assert [round(n,5) for n in kl]==[0.,.00503,.03227,.08718]
    plans=[]
    for size,target in product(range(1,4),(.002,.01,.03)):
        threshold=1.5*target
        first=next((i for i,v in enumerate(kl[:size]) if v>threshold),size)
        stop=min(size-1,first)
        points=[[i,probabilities[i],round(kl[i],10),i<first] for i in range(stop+1)]
        plans.append(dict(size=size,target=target,trace=points,updates=first,index=stop,
                          clip=int(probabilities[stop]>.6),logged=kl[stop],final=kl[first],p=probabilities[first]))
    assert plans[7]['index']==plans[8]['index']==2 and [p['updates'] for p in plans[-2:]]==[2,3]
    return plans


def verify():
    info,lab=record(61)
    (v,listing),=list(listings(PAGE,1))
    reference=lab['results']
    mixed=reference['points'][2]
    assert mixed['name']=='mixed' and list(v['valid'].shape)==mixed['shape']==[2,4]
    assert v['valid'].sum().item()==mixed['valid_count']==6
    for key,alias in [('ratio','ratio'),('terms','objective_terms'),('logp','log_probability'),
                      ('old_logp','old_log_probability'),('raw','unclipped'),('bounded','bounded')]:
        torch.testing.assert_close(v[key],torch.tensor(mixed[alias],dtype=torch.float64),atol=1e-14,rtol=0)
    loss=v['loss']
    assert loss.ndim==0 and abs(loss.item()-2/15)<1e-14
    grad,=torch.autograd.grad(loss,v['theta'])
    for x,y,t in zip(grad.tolist(),mixed['loss_gradient'],[-41/150,59/150],strict=True):
        assert abs(x-y)<1e-14 and abs(x-t)<1e-14
    ratio=v['ratio'][v['valid'].bool()]
    adv=v['advantages'][v['valid'].bool()]
    outside=(ratio<.8)|(ratio>1.2)
    plateau=((ratio<.8)&(adv<0))|((ratio>1.2)&(adv>0))
    assert int(outside.sum())==4 and int(plateau.sum())==2
    assert mixed['clip_fraction']==4/6 and mixed['plateau_fraction']==2/6
    # Compare independent per-event score sums with the tensor gradient.
    scores=[]
    for x,p,a in [(-1,F(1,2),2),(0,F(3,4),2),(1,F(9,10),-1)]:
        contributions=[]
        for action in (1,0):
            prob=p if action else 1-p
            advantage=a if action else -a
            slope=0 if (advantage>0 and 2*prob>F(6,5) or advantage<0 and 2*prob<F(4,5)) else advantage
            contributions.append(2*prob*slope*(action-p)/6)
        scores.append([sum(contributions),x*sum(contributions)])
    assert scores==[[F(1,3),F(-1,3)],[0,0],[F(-3,50),F(-3,50)]]
    assert F(3,16)*sum(g[0] for g in scores)==F(41,800)
    assert abs(reference['shared_plateau']['probability_directional_derivative']-41/800)<1e-14
    assert reference['shared_plateau']['self_loss_gradient']==[0.,0.]
    for row in reference['counterexamples']['hard_bound']:
        k=-.5*math.log(4*row['p']*(1-row['p']))
        assert abs(row['objective']-.2)<1e-14 and abs(row['full_old_current_kl']-k)<1e-14
    # A ratio of one can still depend on whether its denominator shares the graph.
    w=torch.tensor(0.,requires_grad=True,dtype=torch.float64)
    logp=torch.nn.functional.logsigmoid(w)
    independent=torch.autograd.grad((logp-logp.detach()).exp(),w,retain_graph=True)[0].item()
    shared=torch.autograd.grad((logp-logp).exp(),w)[0].item()
    assert (independent,shared)==(.5,0.)
    return dict(**info,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],shape=mixed['shape'],loss=loss.item(),
                gradient=grad.tolist(),rates=[4,2,6],derivative='41/800',scores=[[str(x) for x in row] for row in scores],
                unitRatio=[independent,shared],cases=dict(scalar=scalar(),stops=decisions()))


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    torch.set_num_threads(1)
    save(SELF,verify())
