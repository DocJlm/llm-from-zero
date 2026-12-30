"""Replay only the three reviewed files in the private upstream cache, on CPU."""
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys

import torch

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
CACHE=ROOT/'.references/datawhalechina'
FILES=[
    [
        "diy-llm",
        "coursework/assignment2-systems/src/cs336_basics/optimizer.py",
        "5f0b52a75b7f737ca829ab7d70dc92583478bb03242c2d9dae8121e8e999c1a9"
    ],
    [
        "diy-llm",
        "coursework/assignment4-data/cs336-basics/cs336_basics/optimizer.py",
        "9dd8c75b8c2875349219fe2189744344f16ff60a9dbed08aa6bb979313d0941b"
    ],
    [
        "llm-algo-leetcode",
        "00_Prerequisites/11_PyTorch_Optimizers_and_Loss.ipynb",
        "7811d15bbca3ca39cceaa55308bce18e7e56deda3dd7aa66770c7031051a6ccd"
    ]
]
OUT=SELF.with_suffix('.json')


def identity(data):
    return sha256(data).hexdigest()


def fixed(k):
    project,name,expected=FILES[k]
    raw=(CACHE/project/name).read_bytes()
    if identity(raw)!=expected:
        raise ValueError('Upstream input differs at '+name)
    return raw.decode('utf-8-sig')


def definitions(k):
    assert k in (0,1)
    scope={'__name__':'fixed_schedule_'+str(k)}
    exec(compile(fixed(k),FILES[k][1],'exec'),scope)
    return scope


def check_schedule(left,right):
    a,b=left['get_cosine_lr'],right['get_cosine_lr']
    assert 'AdamW' in left and 'AdamW' not in right
    rows=[]
    for step in range(25):
        x=a(step,1.,.1,7,21)
        assert x==b(step,1.,.1,7,21)
        if step<7:
            y=step/7
        elif step>=21:
            y=.1
        else:
            y=.1+.9*math.cos(math.pi*(step-7)/28)**2
        assert abs(x-y)<5e-16
        rows.append(x)
    for function in (a,b):
        try:
            function(7,1.,.1,7,7)
        except ZeroDivisionError:
            pass
        else:
            raise AssertionError('boundary behavior changed')
    return dict(rates=rows,coincidentBoundaries=['ZeroDivisionError']*2)


def apply(rule,gradient,decay,small):
    weight=torch.nn.Parameter(torch.ones((),dtype=torch.float64))
    options=dict(lr=.1,betas=(.9,.99),weight_decay=decay,eps=small)
    if rule is torch.optim.AdamW:
        options.update(foreach=False,fused=False)
    trainer=rule([weight],**options)
    if gradient is not None:
        weight.grad=torch.full_like(weight,gradient)
    trainer.step()
    state=trainer.state.get(weight)
    assert bool(state)==(gradient is not None)
    moments=None
    if state:
        if rule is torch.optim.AdamW:
            assert state['step'].item()==1
            moments=[state['exp_avg'].item(),state['exp_avg_sq'].item()]
        else:
            assert state['t']==2
            moments=[state['m'].item(),state['v'].item()]
        assert math.isclose(moments[0],.1*gradient,rel_tol=1e-14)
        assert math.isclose(moments[1],.01*gradient**2,rel_tol=1e-14)
    return weight.item(),moments


def compare(rule):
    rows=[]
    for gradient in (1e-8,-1e-8,0.,None):
        for decay in (0.,.2):
            before,left=apply(torch.optim.AdamW,gradient,decay,1e-8)
            after,right=apply(rule,gradient,decay,1e-9)
            both,_=apply(rule,gradient,decay,1e-8)
            if gradient is None:
                assert left is None and right is None and before==after==both==1
            else:
                assert all(math.isclose(u,v,rel_tol=1e-14) for u,v in zip(left,right,strict=True))
                shrink=.1*decay
                move=.1*gradient/(abs(gradient)+1e-8)
                unchanged_eps=.1*gradient/(abs(gradient)+1e-7)
                assert abs((1-shrink-move)-before)<1e-15
                assert abs((1-shrink)*(1-move)-after)<1e-15
                assert abs((1-shrink)*(1-unchanged_eps)-both)<1e-15
                assert abs((after-before)-shrink*move)<1e-15
            rows.append(dict(gradient=gradient,decay=decay,before=before,afterMatched=after,
                             afterSameInput=both,difference=after-before,moments=left))
    return rows


def reference(n,rate,steps):
    a=b=Fraction(0)
    losses=[]
    for _ in range(steps):
        residuals=[a*x+b-(2*x+1) for x in range(1,n+1)]
        losses.append(sum(r*r for r in residuals)/n)
        a-=2*rate*sum(x*r for x,r in enumerate(residuals,1))/n
        b-=2*rate*sum(residuals)/n
    return dict(slope=str(a),bias=str(b),losses=list(map(str,losses)),
                outputs=[float(a*x+b) for x in range(1,n+1)])


def notebook():
    cells=json.loads(fixed(2))['cells']
    assert len(cells)==17 and not any(c.get('outputs') for c in cells)
    scope={'__name__':'fixed_prerequisites'}
    observed={}
    for n,c in enumerate(cells):
        if c['cell_type']=='markdown':continue
        assert c['cell_type']=='code' and c['execution_count'] is None
        code=''.join(c['source'])
        with redirect_stdout(StringIO()) as out:
            exec(compile(code,'optimizer-cell-'+str(n),'exec'),scope)
        row=dict(code=identity(code.encode()),printed=identity(out.getvalue().encode()))
        if n==4:
            row['mse']=scope['loss'].item()
            row['crossEntropy']=scope['ce'].item()
            direct=sum(math.log1p(math.exp(-margin)) for margin in (1.5,1.1))/2
            assert row['mse']==1.5 and abs(row['crossEntropy']-direct)<5e-8
        if n in (8,14,16):
            rec=reference(3,Fraction(1,10),1) if n==8 else reference(4,Fraction(1,20),3)
            layer=scope['model']
            assert layer.training
            for key,value in [('slope',layer.weight.item()),('bias',layer.bias.item())]:
                assert abs(value-float(Fraction(rec[key])))<1e-6
            with torch.no_grad():
                actual=layer(scope['x']).flatten().tolist()
            assert all(abs(a-b)<1e-6 for a,b in zip(actual,rec['outputs'],strict=True))
            if n==8:
                assert abs(scope['after']-224/675)<1e-6
                assert abs(scope['loss']-83/3)<1e-6
            row.update(reference=rec,predicted=actual)
        if n in (10,12):
            assert scope['w'].grad.item()==4.
        observed[str(n)]=row
    assert list(map(int,observed))==list(range(2,17,2))
    return observed


if __name__=='__main__':
    if not __debug__ or torch.__version__!='2.8.0+cpu':
        raise ValueError('Use the CPU environment with assertions enabled')
    torch.set_num_threads(1)
    torch.manual_seed(7)
    a,b=definitions(0),definitions(1)
    report=dict(driver=identity(SELF.read_bytes()),torch=torch.__version__,inputs=FILES,
                rates=check_schedule(a,b),probe=compare(a['AdamW']),cells=notebook())
    if sys.argv[1:]==['--record']:
        with OUT.open('x',encoding='utf8',newline='\n') as f:
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.write('\n')
    else:
        assert len(sys.argv)==1 and report==json.loads(OUT.read_bytes())
    print('checked',len(report['probe']),'pairs and',len(report['cells']),'cells with code')
