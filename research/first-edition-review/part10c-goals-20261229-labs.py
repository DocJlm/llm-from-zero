"""Compare pair and prompt weighting at identical starting parameters."""
from io import BytesIO
from itertools import permutations,product
import json
import math
from pathlib import Path
import sys
import torch
from part10_examples import examples,inputs,finish,ROOT,SHA

PAGES={1006:ROOT/'docs/zh-cn/course/10-finetuning/preferences-and-reward-models.md',1007:ROOT/'docs/zh-cn/course/10-finetuning/direct-preference-optimization.md'}
WIDGET='docs/.vitepress/theme/data/preference-weights.json'
SELF=Path(__file__).resolve()
D=torch.float64
LAB='labs/55-dpo/'
FOLDER=LAB+'outputs/cpu-formal-identity-v2/'
WEIGHTS=[[.25]*4,[1/6]*3+[.5]]


def rm():
    pairs=[(0,2),(0,1),(2,1),(3,4)]
    start=[.2,.1,.3,2.,2.,0.,1.,1.,1.,2.,3.,1.,1.]
    def scalar(values,w):
        a,b,c=values[:3]
        r=[x*a+y*b+c for x,y in zip(values[3::2],values[4::2])]
        return math.fsum(w[t]*math.log1p(math.exp(r[j]-r[i])) for t,(i,j) in enumerate(pairs))
    rows=[]
    errors=[]
    for weights in WEIGHTS:
        x=torch.tensor(start,requires_grad=True,dtype=D)
        rewards=x[3:].reshape(-1,2)@x[:2]+x[2]
        labels=torch.stack([rewards[i]-rewards[j] for i,j in pairs])
        loss=torch.nn.functional.softplus(-labels)
        objective=loss@torch.tensor(weights,dtype=D)
        objective.backward()
        assert abs(objective.item()-scalar(start,weights))<1e-14
        diffs=[]
        for i,v in enumerate(x.grad.tolist()):
            up=start.copy()
            down=start.copy()
            up[i]+=1e-6
            down[i]-=1e-6
            diffs.append(abs(v-(scalar(up,weights)-scalar(down,weights))/2e-6))
        assert max(diffs)<2e-10 and abs(x.grad[2].item())<1e-15
        errors.append(diffs)
        updated=start.copy()
        for i in [0,1]:
            updated[i]-=.1*x.grad[i].item()
        rows.append(dict(weights=weights,loss=objective.item(),gradient=x.grad[:2].tolist(),updated=updated[:2],
                         after=scalar(updated,weights),short=1/(1+math.exp(-2*updated[0]+7*updated[1]))))
    return dict(pairs=loss.tolist(),results=rows),errors


def compare(d,f,state,one):
    ids,labels=d.batch(f)
    beta=f['loss']['beta']
    rows=[]
    for mode,weights in enumerate(WEIGHTS):
        model,ref,opt,step=d.restore(state,f)
        assert step==0 and all(not p.requires_grad for p in ref.parameters())
        refkey=d.state_hash(ref)
        def score():
            loss,logits,s,q,counts,p=d.evaluate(model,ref,ids,labels,beta)
            assert counts.tolist()==[6,3,3,6,3,3,3,3]
            return p['pair_losses']@torch.tensor(weights,dtype=D),p
        loss,p=score()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gradients=d.gradients(model)
        assert all(t.grad is None for t in ref.parameters())
        opt.step()
        assert d.state_hash(ref)==refkey and all(torch.equal(t,one['reference'][k]) for k,t in ref.state_dict().items())
        if mode==0:
            assert all(torch.equal(t,one['policy'][k]) for k,t in model.state_dict().items())
            assert opt.state_dict()==one['optimizer']
        after,post=score()
        rows.append(dict(weights=weights,loss=loss.item(),gradient=d.grad_norm(gradients),after=after.item(),
                         pairs=post['pair_losses'].tolist(),margins=post['margins'].tolist(),hash=d.state_hash(model)))
    return dict(pairs=p['pair_losses'].tolist(),results=rows)


def batches(d,f,state,display):
    p,q,opt,_=d.restore(state,f)
    ids,labels=d.batch(f)
    beta=f['loss']['beta']
    actual=[]
    for group,weights in enumerate(WEIGHTS):
        opt.zero_grad(set_to_none=True)
        base=d.evaluate(p,q,ids,labels,beta)[-1]['pair_losses']
        (base@torch.tensor(weights,dtype=D)).backward()
        grads=d.gradients(p)
        assert sum(g.numel() for g in grads.values())==840
        worst=0
        count=0
        for order in permutations(range(4)):
            for gaps in product([0,1],repeat=3):
                cuts=[0]+[i+1 for i,b in enumerate(gaps) if b]+[4]
                opt.zero_grad(set_to_none=True)
                total=0.
                for lo,hi in zip(cuts,cuts[1:]):
                    pairs=list(order[lo:hi])
                    rows=pairs+[i+4 for i in pairs]
                    partial=d.evaluate(p,q,ids[rows],labels[rows],beta)[-1]['pair_losses']
                    each=partial@torch.tensor([weights[i] for i in pairs],dtype=D)
                    each.backward()
                    total+=each.item()
                err=d.max_state_difference(grads,d.gradients(p))
                worst=max(worst,err)
                assert err<2e-14 and abs(total-display['results'][group]['loss'])<1e-14
                count+=1
        assert count==192 and d.state_hash(q)==state['reference_hash']
        actual.append(dict(count=count,gradientError=worst))
    return actual


def inspect(n,j,s,out):
    if n==1006 and j==0:
        assert out==['0.622459 0.474077','[-0.755081, -0.377541]','[-0.075508, -0.037754]','[0.075508, 0.037754]']
        for z in [-1000.,0.,1000.]:
            assert abs(s['sigmoid'](z)+s['sigmoid'](-z)-1)<1e-15
    elif n==1006 and j==1:
        assert out==['0.527603 0.478731','[0.247246, 0.153516]']
        for gs in [[],[[]],[[],[('A','C')]]]:
            s['groups']=gs
            try: s['evaluate'](s['w'])
            except ValueError: pass
            else: raise AssertionError(gs)
    elif n==1007 and j==0:
        assert s['z']==2 and s['policy']==[.25,.25,.5] and s['objective']([0,0,1])==0
        for a in range(21):
            for b in range(21-a):
                x=[a/20,b/20,(20-a-b)/20]
                gap=s['objective'](s['policy'])-s['objective'](x)
                assert gap>=-1e-15 and abs(gap-.5*s['kl'](x,s['policy']))<1e-14
    elif n==1007 and j==1:
        assert s['labels'][:,1:].ne(-100).sum(-1).tolist()==[6,3]
        assert abs(s['loss'].item()-math.log(2))<1e-14
        assert s['logits'].grad.abs().sum(-1).ne(0).tolist()==[
            [False]+[True]*6+[False],[False]+[True]*3+[False]*4]
    else:
        assert (n,j)==(1007,2) and out[0]=='-0.04521342 0.7160094'
        m=s['margin']
        slope=(math.log1p(math.exp(-m-1e-6))-math.log1p(math.exp(-m+1e-6)))/2e-6
        assert abs(.5*slope-s['chosen_derivative'])<1e-9


def main():
    files=inputs([LAB.rstrip('/'),'labs/28-transformer-block'])
    sys.path.insert(0,str(ROOT/LAB))
    import dpo as d
    f=d.read_fixture()
    states=[torch.load(BytesIO(files[FOLDER+f'step{i}.pt']),weights_only=True,map_location='cpu') for i in (0,1)]
    report=files[FOLDER+'report.json']
    ref=json.loads(report)
    assert f==ref['fixture']
    reward,errors=rm()
    policy=compare(d,f,*states)
    assert policy['pairs']==ref['before']['pair_losses']
    for k in ['margins','pair_losses']:
        assert policy['results'][0]['pairs' if k=='pair_losses' else k]==ref['after'][k]
    policy['initialMargins']=ref['before']['margins']
    checks=batches(d,f,states[0],policy)
    for i,item in enumerate(states):
        p,q,opt,step=d.restore(item,f)
        assert step==i
        assert d.advance(p,q,opt,f,step)==1
        assert d.state_hash(p)==policy['results'][0]['hash'] and d.state_hash(q)==states[0]['reference_hash']
    for field in ['vocabulary','loss']:
        altered=json.loads(json.dumps(f))
        if field=='vocabulary':
            v=altered[field]
            v[3],v[4]=v[4],v[3]
        else:
            altered[field]['beta']*=2
        try: d.restore(states[0],altered)
        except ValueError: pass
        else: raise AssertionError(field)
    runs=examples(PAGES,inspect)
    assert len(runs)==5
    print(checks,policy['results'][1]['margins'])
    finish(SELF,PAGES,WIDGET,dict(rm=reward,dpo=policy,report=SHA(report)),runs,
           checks=checks,central=errors,states=[SHA(files[FOLDER+'step'+str(i)+'.pt']) for i in (0,1)])


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    main()
