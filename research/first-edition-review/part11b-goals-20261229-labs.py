"""Re-evaluate the two listings, all Lab58 steps and a tied three-token softmax."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import math
import sys
import torch
from part11_proof import COURSE,HERE,ROOT,digest,lab_files,listings,read,save

SELF=Path(__file__).resolve()
PAGE=COURSE+'policy-gradients-from-expectations.md'
PIN='cad060287cd4d1e1c11f9c5d1a95e3c812f18ac8'
LAB='labs/58-policy-gradient-tree'
PREVIOUS=HERE/'part11-start-20261229.json'


def tied():
    records=[]
    errors=[]
    for k,i,r in product((-1,0,1),range(3),(-3,0,3)):
        raw=[F(2)**k,F(4)**k,F(1)]
        p=[v/sum(raw) for v in raw]
        w=torch.tensor(k*math.log(2),dtype=torch.float64,requires_grad=True)
        z=torch.stack([w,w+w,w*0])
        z.retain_grad()
        logp=z.log_softmax(0)[i]
        logp.backward()
        score=F([1,2,0][i])-p[0]-2*p[1]
        assert abs(w.grad.item()-float(score))<1e-14
        for j in range(3):
            assert abs(z.grad[j].item()-float(int(i==j)-p[j]))<1e-14
        def lp(value):
            den=math.log(1+math.exp(value)+math.exp(2*value))
            return [value,2*value,0][i]-den
        old=w.item()
        h=1e-5
        delta=(lp(old+h)-lp(old-h))/(2*h)
        errors.append(abs(delta-float(score)))
        updated=old+.1*float(score*r)
        new_p=[math.exp(v)/(1+math.exp(updated)+math.exp(2*updated)) for v in (updated,2*updated,0)]
        assert (abs(new_p[i]-float(p[i]))<1e-14)==(score*r==0)
        if score*r:
            assert (new_p[i]>float(p[i]))==(r>0)
        records.append(dict(start=k,chosen='ABC'[i],reward=r,old=old,new=updated,score=float(score),
                            terms=[float((int(i==j)-p[j])*s) for j,s in enumerate([1,2,0])],
                            before=list(map(float,p)),after=new_p))
    assert len(records)==27 and max(errors)<1e-9
    assert abs(records[20]['after'][0]-.300544)<5e-7
    return records,max(errors)


def exercises():
    p=F(1,4)
    scores=[1-p,-p]
    def average(values):
        return p*values[0]+(1-p)*values[1]
    assert average([3*scores[0],scores[1]])==average([2*scores[0],0])==F(3,8)
    assert average([3*p*(1-p),-p*(1-p)])==0
    paths=['AA','AB','BA','BB']
    mass=[F(1,4),F(1,12),F(1,6),F(1,2)]
    assert sum(mass)==1
    full=[F(1),F(0),F(0),F(0)]
    local=[F(3,4),F(3,4),F(0),F(0)]
    def mean(v):return sum(q*x for x,q in zip(v,mass,strict=True))
    def var(v):return mean([x*x for x in v])-mean(v)**2
    assert mean(full)==mean(local)==F(1,4) and (var(full),var(local))==(F(3,16),F(1,8))
    for last in [-1,0,2,3]:
        assert [sum([0,last][i:]) for i in (0,1)]==[last,last]
    h=1e-6
    def path(u):
        a=.5<1/(1+math.exp(-u))
        return ('A' if a else 'B')+('A' if .1<(.75 if a else .25) else 'B')
    assert (path(h),path(-h))==('AA','BA')
    return dict(shift='3/8',wrong=0,afterA={name:[str(x),str(y)] for name,x,y in zip(paths,full,local,strict=True)},
                variances=[str(var(full)),str(var(local))],resampled=[path(h),path(-h)],rewardDifferencePerStep=(4-2)/(2*h))


def verify():
    prior=read(PREVIOUS)
    assert prior['released'] and prior['driver']==digest(PREVIOUS.with_suffix('.py'))
    (one,first),(two,second)=list(listings(PAGE,2))
    assert one['estimated_gradient_mean']==one['direct_gradient']==F(3,8)
    with lab_files(PIN,LAB,15) as (top,info,paths):
        root=top/LAB
        assert info['sha256']==prior['lab']['archive']
        assert {k.removeprefix(LAB+'/'):v for k,v in paths.items()}==prior['lab']['members']
        saved=root/'outputs/cpu-formal-v1'
        report=read(saved/'report.json')
        assert prior['lab']['identicalExceptPython'] and prior['lab']['replayed']==3
        assert prior['lab']['originalSoftware']==report['software']
        sys.path.insert(0,str(root))
        import policy
        sys.path.pop(0)
        assert Path(policy.__file__).resolve()==root/'policy.py'
        fixture=read(root/'fixture.json')
        runs=[]
        errors=[]
        for name,steps in report['variants'].items():
            assert len(steps)==2
            assert [s['exact_return_after'] for s in steps]==prior['lab']['returns'][name]
            assert read(saved/(name+'-resumed.json'))['step']==steps[1]
            assert read(saved/(name+'-step1.json'))['logits']==steps[1]['before_logits']==steps[0]['after_logits']
            for step in steps:
                frozen=step['traces']
                def objective(vec):
                    p,a,b=[1/(1+math.exp(-x)) for x in vec]
                    if name=='exact_expectation':
                        return -(4*p*a+2*(1-p)*b)
                    total=0.
                    for t in frozen:
                        for j,(act,state) in enumerate(zip(t['actions'],t['states'],strict=True)):
                            q=[p,a,b][state]
                            weight=sum(t['rewards'][j:]) if name.endswith('to_go') else sum(t['rewards'])
                            total+=weight*math.log(q if act else 1-q)
                    return -total/len(frozen)
                before=step['before_logits']
                assert abs(objective(before)-step['loss'])<1e-13
                actual=policy.take_step(policy.parameter(before),fixture,name,step['round_index'])
                assert actual==step
                h=1e-6
                for j,expected in enumerate(step['loss_gradient']):
                    plus,minus=before.copy(),before.copy()
                    plus[j]+=h
                    minus[j]-=h
                    diff=(objective(plus)-objective(minus))/(2*h)
                    errors.append(abs(diff-expected))
                    assert abs(before[j]-.1*expected-step['after_logits'][j])<1e-14
                runs.append([name,step['round_index'],step['ascent_direction'],step['exact_return_after']])
        assert len(errors)==18 and max(errors)<2e-8
        row=report['variants']['fixed_tape_reward_to_go'][0]
        ts=row['traces']
        assert two['actions'].tolist()==[t['actions'] for t in ts]
        assert two['rewards'].tolist()==[t['rewards'] for t in ts]
        assert two['return_to_go'].tolist()==[t['returns'] for t in ts]
        assert two['states'].tolist()==[t['states'] for t in ts]
        assert abs(two['loss'].item()-row['loss'])<1e-13 and abs(row['loss']-2.036967)<5e-7
        assert torch.allclose(two['z'].grad,torch.tensor(row['loss_gradient'],dtype=torch.float64),atol=1e-14,rtol=0)
        assert report['variants']['fixed_tape_full_return'][0]['ascent_direction'][1]==.25
        avg=sum(sum(t['rewards']) for t in ts)/8
        assert avg==1.5
        z=two['z'].detach().requires_grad_()
        lp=torch.nn.functional.logsigmoid((2*two['actions']-1)*z[two['states']])
        grad,=torch.autograd.grad(-(lp*two['return_to_go']).mean(),z)
        assert torch.allclose(grad,two['z'].grad/2,atol=1e-14,rtol=0)
    cases,max_error=tied()
    return dict(pin=PIN,python=sys.version.split()[0],torch=str(torch.__version__),prior=digest(PREVIOUS),
                pages={PAGE:digest(ROOT/PAGE)},archive=info,sources=paths,listings=[first,second],cases=cases,
                examples=exercises(),recomputed=runs,maxTreeError=max(errors),maxScoreError=max_error,
                sampleAverage=avg,tokenMeanGradient=grad.tolist())


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    torch.set_num_threads(1)
    save(SELF,verify())
