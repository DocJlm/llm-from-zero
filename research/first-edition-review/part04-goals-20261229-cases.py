"""Independent calculations and mutations of the Part IV exercises in a temporary directory."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import csv
import json
import math
import sys

import torch
from torch import nn

LAB = import_module('part04-goals-20261229-labs')
BASE = import_module('part04-listings-20261229')
ROOT = BASE.ROOT
HERE = BASE.HERE
PAGES = {x['order']:ROOT/('docs/zh-cn/'+x['slug']+'.md')
         for x in json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
         if x['kind']=='course' and 400<x['order']<500}


def example(n, marker, edits=(), tail=''):
    code, = [s for s in BASE.blocks(PAGES[n].read_bytes()).values() if marker in s]
    for source,target in edits:
        assert code.count(source)==1,source
        code=code.replace(source,target)
    obj={'__name__':'demo'}
    exec(compile(code+'\n'+tail,PAGES[n].name,'exec'),obj)
    return obj


def weights():
    x=torch.tensor([[0.,0.],[1.,0.],[0.,1.],[1.,1.]],dtype=torch.float64)
    layer=nn.Linear(2,2,dtype=x.dtype)
    rows=[]
    with torch.no_grad():
        layer.bias.zero_()
        for scale in (1,2):
            w=torch.tensor([[1,-scale],[-1,scale]],dtype=x.dtype)
            out=torch.tensor([2.,2./scale],dtype=x.dtype)
            for wrong in [False,True]:
                layer.weight.copy_(w if wrong else w.T)
                raw=layer(x)
                h=torch.relu(raw)
                scores=h@out-1
                assert scores.tolist()==[-1.,1.,1.,0. if wrong and scale==2 else -1.]
                rows.append(dict(doubled=scale==2,transposed=wrong,raw=raw.tolist(),
                                 hidden=h.tolist(),scores=scores.tolist()))
    model=example(404,'class TwoNumbers')['model']
    assert [model.registered.grad.item(),model.ordinary.grad.item()]==[4,1]
    model.zero_grad(set_to_none=True)
    assert model.registered.grad is None and model.ordinary.grad.item()==1
    return rows


def regression(folder):
    lab='13-modules-and-training'
    LAB.PROJECT.run(folder,'labs/'+lab+'/modules_training.py','--output-dir','step-run')
    saved=folder/'step-run'
    report=json.loads((saved/'report.json').read_bytes())
    with (saved/'regression-history.csv').open(encoding='utf8',newline='') as f:
        table=[{k:float(x) for k,x in row.items()} for row in csv.DictReader(f)]
    assert table==report['regression']['history'] and len(table)==100
    for i,r in enumerate(table):
        assert i==r['step']
        if i:
            assert all(r[k]==table[i-1][k+'_after'] for k in ('weight','bias','loss'))
    cases=report['signals']['cases']
    assert [r['scale'] for r in cases]==[.25,1.,2.]
    seen=[]
    def observe(h):
        v=h.detach()
        seen.append([v.mean().item(),v.var(correction=0).item(),v.square().mean().item()])
    code,=[s for s in BASE.blocks(PAGES[405].read_bytes()).values() if 'base_x = torch.randn' in s]
    code=code.replace('h = x\n','h = x\n    observe(h)\n').replace(
        'h = torch.relu(h @ weight.T)','h = torch.relu(h @ weight.T)\n        observe(h)')
    exec(code,{'observe':observe})
    assert len(seen)==21
    for i,(mean,var,q) in enumerate(seen):
        source=cases[i//7]['layers'][i%7]
        assert abs(q-source['second_moment'])<1e-10 and abs(mean-source['mean'])<1e-12
        assert math.isclose(var,q-mean**2,rel_tol=1e-11)
    r=example(406,'target_column = target.reshape')
    swapped=(r['prediction']-r['target_column'][[1,0,2,3]]).square().mean().item()
    assert math.isclose(swapped,5.593125)
    return dict(history=len(table),head=table[:2],final=table[-1],swapped=swapped,moments=seen[7:14])


def batches():
    from torch.utils.data import default_collate
    items=default_collate([[1.],[2.],[4.]])
    assert len(items)==1 and items[0].shape==(3,)
    ds=example(407,'class PracticeDataset')['PracticeDataset']()
    shapes=[]
    for b in torch.utils.data.DataLoader(ds,batch_size=3):
        shapes.append([list(b['x'].squeeze().shape),list(b['x'].squeeze(-1).shape)])
    assert shapes==[[[3],[3]],[[],[1]]]
    scores=example(408,'for scores in (z.transpose')['z']
    y=torch.zeros((1,2),dtype=torch.long)
    values=[nn.functional.cross_entropy(s,y).item() for s in [scores.transpose(1,2),scores]]
    assert all(math.isclose(x,v) for x,v in zip(values,[math.log(4/3),math.log(2)]))
    return dict(shapes=shapes,ce=values)


def rules():
    captured=[]
    code,=[s for s in BASE.blocks(PAGES[409].read_bytes()).values() if 'for rate in (0.01, 0.05)' in s]
    exec(code.replace('            opt.step()', '            opt.step()\n            capture.append(pair.detach().tolist())'),{'capture':captured})
    assert len(captured)==200
    i=0
    results=[]
    for rate in (.01,.05):
        for adam in (False,True):
            theta=[0.,0.]
            m=[0.,0.]
            v=[0.,0.]
            points=[[1.,3.],[2.,5.],[4.,8.],[5.,11.]]
            errors=[]
            for step in range(1,51):
                residual=[theta[0]*x+theta[1]-y for x,y in points]
                grad=[sum(r*p[0] for r,p in zip(residual,points))/2,sum(residual)/2]
                for j,g in enumerate(grad):
                    change=g
                    if adam:
                        m[j]=.9*m[j]+.1*g
                        v[j]=.999*v[j]+.001*g*g
                        change=(m[j]/(1-.9**step))/(math.sqrt(v[j]/(1-.999**step))+1e-8)
                    theta[j]-=rate*change
                    errors.append(abs(theta[j]-captured[i][j]))
                i+=1
            assert max(errors)<1e-12
            results.append(dict(rate=rate,rule='AdamW' if adam else 'SGD',final=theta,maxError=max(errors)))
    return results


def modes(folder):
    # Run validation with mixed flags, stale gradients and then a deliberately invalid shape.
    obj=example(410,'def validation_mse')
    model=obj['model']
    model[2].eval()
    states=[m.training for m in model.modules()]
    x,y=obj['x'],obj['y']
    model(x).sum().backward()
    grads=[p.grad.clone() for p in model.parameters()]
    rng=torch.get_rng_state().clone()
    for fail in (False,True):
        try:
            obj['validation_mse'](model,x.repeat(1,2) if fail else x,y)
        except RuntimeError as e:
            assert fail and 'cannot be multiplied' in str(e)
        else:
            assert not fail
        assert states==[m.training for m in model.modules()]
        assert torch.equal(rng,torch.get_rng_state())
        assert all(torch.equal(p.grad,g) for p,g in zip(model.parameters(),grads,strict=True))
    lab=folder/'labs/16-validation-checkpoints'
    LAB.PROJECT.run(lab,'validation_checkpoints.py','--output','six')
    report=json.loads((lab/'six/report.json').read_bytes())
    reference=report['continuous']
    control=report['omitted_state_controls']['scheduler']
    assert control['first_parameter_difference_step']==5
    assert [reference[3]['lr_next'],control['history'][0]['lr_next']]==[.005,.01]
    assert reference[3]['after']==control['history'][0]['after']
    wrong=example(412,'old_model = nn.Linear')
    fixed=example(412,'old_model = nn.Linear',[
        ('SGD(old_model.parameters()', 'SGD(model.parameters()'),
        ('assert model_ids != optimizer_ids','assert model_ids == optimizer_ids'),
        ('assert torch.equal(model.weight, before)',
         'torch.testing.assert_close(model.weight, before - 0.1 * model.weight.grad)\nassert old_model.weight.grad is None')])
    w=[o['model'].weight.item() for o in (wrong,fixed)]
    assert w[0]==1 and math.isclose(w[1],.2)
    assert all(o['model'].weight.grad.item()==8 and o['old_model'].weight.grad is None for o in (wrong,fixed))
    bill=json.loads(LAB.PROJECT.run(folder/'labs/17-training-diagnostics','precision_bill.py')[0])
    sums=[sum(bill[k].values()) for k in ('after_first_step','after_clear')]
    assert sums==[972,736]
    return dict(mixedModeRestored=True,gradientAndRngUnchanged=True,nextLr=[.005,.01],weights=w,bytes=sums)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    torch.set_num_threads(1)
    assert torch.__version__=='2.8.0+cpu'
    with TemporaryDirectory(prefix='probe04-') as folder:
        folder=Path(folder)
        with ZipFile(LAB.load_archive(folder)) as z:
            z.extractall(folder)
        result=dict(torch=torch.__version__,python=sys.version.split()[0],weights=weights(),
                    regression=regression(folder),batches=batches(),updates=rules(),mode=modes(folder))
    assert not folder.exists()
    print(result['updates'],result['mode'])
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
