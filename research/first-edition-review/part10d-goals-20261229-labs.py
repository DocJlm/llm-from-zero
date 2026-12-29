"""Separate state visitation from the next-event gradient; check the six Lab56 branches."""
import math
import json
from pathlib import Path
import sys
import torch
from part10_examples import ROOT,SHA,examples,inputs,finish

D=torch.float64
PAGES={1008:ROOT/'docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md'}
LAB='labs/56-distillation/'
SELF=Path(__file__).resolve()
WIDGET='docs/.vitepress/theme/data/prefix-gradient.json'


def tree(perc,kind):
    a=perc/100
    w=math.log(a/(1-a))
    def cost(p,q):
        ce=-p*math.log(q)-(1-p)*math.log(1-q)
        return ce if kind=='CE' else ce+p*math.log(p)+(1-p)*math.log(1-p)
    A=cost(.55,.8)
    B=cost(.05,.1)
    def loss(z,freeze):
        q=1/(1+math.exp(-z))
        m=a if freeze else q
        return (cost(.6,q)+m*A+(1-m)*B)/2
    derivatives=[]
    errors=[]
    for freeze in (True,False):
        z=torch.tensor(w,dtype=D,requires_grad=True)
        student=torch.stack([z.sigmoid(),z.new_tensor(.8),z.new_tensor(.1)])
        q=torch.stack([student,1-student],1)
        p=z.new_tensor([[.6,.4],[.55,.45],[.05,.95]])
        terms=(p*((p.log() if kind=='KL' else 0)-q.log())).sum(1)
        m=student[0].detach() if freeze else student[0]
        total=(terms[0]+m*terms[1]+(1-m)*terms[2])/2
        assert abs(total.item()-loss(w,freeze))<1e-14
        total.backward()
        g=z.grad.item()
        approx=(loss(w+1e-5,freeze)-loss(w-1e-5,freeze))/2e-5
        exact=(a-.6+(0 if freeze else (A-B)*a*(1-a)))/2
        assert abs(g-exact)<1e-14 and abs(g-approx)<5e-10
        derivatives.append(exact)
        errors.append(abs(g-approx))
    return dict(percent=perc,kind=kind,A=A,B=B,loss=loss(w,False),fixed=derivatives[0],
                extra=derivatives[1]-derivatives[0],full=derivatives[1]),errors


def inspect(n,j,s,lines):
    if j==0:
        assert len(lines)==2 and abs(s['loss'].item()-.092331515)<1e-7
        assert torch.allclose(s['gradient'],torch.tensor([[.15,-.15]],dtype=D))
        # Equal inputs to the wrong API can give zero value and a nonzero derivative.
        scores=s['teacher'].log().requires_grad_()
        bad=torch.nn.functional.kl_div(scores.softmax(-1),s['teacher'],log_target=True,reduction='batchmean')
        bad.backward()
        assert abs(bad.item())<1e-14 and scores.grad.abs().max()>.1
    elif j==1:
        for t,line in zip((1.,2.,10.,100.),lines,strict=True):
            v,z=[torch.tensor(s[k],dtype=D) for k in ('teacher_logits','student_logits')]
            z.requires_grad_()
            target=(v/t).softmax(0)
            assert torch.allclose(((v+7.)/t).softmax(0),target,atol=1e-14,rtol=0)
            loss=-t*t*(target*(z/t).log_softmax(0)).sum()
            loss.backward()
            expected=t*((z/t).softmax(0)-target)
            assert (z.grad-expected).abs().max()<1e-13
            assert line.endswith(str([round(x,6) for x in z.grad.tolist()]))
    else:
        assert j==2
        assert s['p'].index(max(s['p']))==3 and max(s['p_root'])==.6
        assert lines==['1.28742149 0.7985077 1.54012319']


def network(r):
    import distill as d
    f=d.load_fixture()
    assert f==r['identity']['fixture']
    models=d.initial_parameters(f)
    x=d.features(f)
    t=torch.tensor(f['teacher_probabilities'],dtype=D)
    measure=d.prepare_measure(models,x,f)
    assert json.loads(json.dumps(d.measure_record(measure)))==r['initial_measure']
    records=[]
    for name in d.BRANCHES:
        params=d.initial_parameters(f)
        value=d.evaluate_grad(params,x,t,name,measure)
        row=r['branches'][name]
        assert value==row['before']
        for key,p in params.items():
            change=torch.tensor(value['parameter_gradients'][key],dtype=D).view_as(p)
            with torch.no_grad():
                p.sub_(.05*change)
            assert (p.detach().flatten()-torch.tensor(row['after_parameters'][key],dtype=D)).abs().max()<1e-14
        after=d.objective(params,x,t,name,measure).item()
        assert abs(after-row['after_loss_same_declared_formula_and_base_measure'])<1e-13
        records.append([name,value['loss'],after])
    # Teacher is fixed. Changing the prefix policy can still change the expected entropy.
    losses={k:d.objective(models,x,t,k,measure) for k in
            ('expected_stop_forward_KL','expected_full_forward_KL','expected_full_CE','expected_stop_CE')}
    z=d.predict(models,x)[1]
    q=z.softmax(-1)
    logq=z.log_softmax(-1)
    def grad(loss):
        return torch.cat([g.flatten() for g in torch.autograd.grad(loss,[*models.values(),x],retain_graph=True)])
    observed=grad(losses['expected_full_CE']-losses['expected_full_forward_KL'])
    frozen=grad(losses['expected_stop_CE']-losses['expected_stop_forward_KL'])
    H=-(t*t.log()).sum(-1)
    expected=sum((H[i+1]-H[i+2])*grad(q[i,0])/4 for i in (0,3))
    assert observed.numel()==64 and frozen.abs().max()<1e-14
    assert expected.abs().max()>1e-5 and (observed-expected).abs().max()<1e-14
    # All eight paths, summed over the two tokens and averaged over prompts only.
    joint=local=future=0
    for root in (0,3):
        for i in range(2):
            child=root+1+i
            for j in range(2):
                mass=q[root,i]*q[child,j]
                a,b=logq[root,i],logq[child,j]
                u,v=a-t[root,i].log(),b-t[child,j].log()
                joint=joint+mass*(u+v)/2
                local=local+mass.detach()*(a*u.detach()+b*v.detach())/2
                future=future+mass.detach()*a*v.detach()/2
    gap=grad(joint)-grad(local)
    err=(gap-grad(future)).abs().max().item()
    assert gap.abs().max()>1e-5 and err<1e-14
    return dict(branches=records,entropyTerm=observed.abs().max().item(),entropyError=(observed-expected).abs().max().item(),
                futureTerm=gap.abs().max().item(),futureError=err)


def main():
    files=inputs([LAB.rstrip('/')])
    report=files[LAB+'outputs/cpu-formal-v1/report.json']
    r=json.loads(report)
    for key,value in r['identity']['source_sha256'].items():
        assert SHA((ROOT/LAB/key).read_bytes())==value
    sys.path.insert(0,str(ROOT/LAB))
    torch.set_num_threads(1)
    records=network(r)
    runs=examples(PAGES,inspect)
    rows,errors=zip(*(tree(i,k) for i in range(1,100) for k in ('KL','CE')))
    assert len(runs)==3 and len(rows)==198
    print(records,max(max(a) for a in errors))
    finish(SELF,PAGES,WIDGET,dict(report=SHA(report),rows=[s for s in rows if s['percent'] in [20,40,50,55,58,60,80]]),
           runs,exact=records,points=len(rows),maxError=max(max(a) for a in errors))


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    main()
