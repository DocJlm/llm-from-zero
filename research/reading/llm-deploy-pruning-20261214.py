"""Read-only frozen notebook slices. Run only local tensor arithmetic."""
from itertools import product
import json
import math
from pathlib import Path
import sys
import textwrap

import torch
from torch import nn
import systems_detached_media as cache
from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, digest

sys.path.insert(0,str(ROOT/'labs/56-distillation'))
import oracle

REPO = 'datawhalechina/llm-deploy'
PRIOR = 'cc5cc470400639b300639304835fc2dc6b2e5ab6396a7c76e97c8acf3e0ff8ba'


def temperature():
    cases = []
    for t in [.5,1,10,100]:
        z = [v/t for v in [100,10,1]]
        p = oracle.softmax(z)
        second = torch.tensor(z,dtype=torch.float64).softmax(0).tolist()
        assert all(math.isclose(a,b,rel_tol=1e-13) for a,b in zip(p,second,strict=True))
        assert p[0]>p[1]>p[2]>0
        cases.append(dict(t=t,p=p,entropy=-math.fsum(a*math.log(a) for a in p)))
    assert [round(x,2) for x in cases[-1]['p']]==[.56,.23,.21]
    assert all(b['entropy']>a['entropy'] for a,b in zip(cases,cases[1:]))
    return cases


def divergence():
    p = [.49,.02,.49]
    pool = dict(broad=[1/3]*3,narrow=[.96,.02,.02],exact=p)
    def kl(a,b):
        return math.fsum(x*math.log(x/y) for x,y in zip(a,b,strict=True))
    cases = [dict(candidate=k,values=q,forward=kl(p,q),reverse=kl(q,p)) for k,q in pool.items()]
    for key,winner in [('forward','broad'),('reverse','narrow')]:
        assert min(cases[:2],key=lambda c:c[key])['candidate']==winner
        assert min(cases,key=lambda c:c[key])['candidate']=='exact' and cases[2][key]==0
    return dict(target=p,restricted=['broad','narrow'],cases=cases)


def wanda(cells):
    def fragment(i,start,end):
        lines = ''.join(cells[i]['source']).splitlines()
        assert cells[i]['cell_type']=='code' and len(lines)>=end
        return textwrap.dedent('\n'.join(lines[start-1:end]))
    ctx = dict(nn=nn,torch=torch)
    exec(compile(fragment(19,1,46),'wrapper','exec'),ctx)
    operation = compile(fragment(20,69,87),'pruning','exec')
    original = torch.tensor([[4,0,1,-1],[3,-2,-1,-3],[-3,1,0,2]],dtype=torch.float32)
    calibration = torch.diag(torch.tensor([1.,2.,8.,3.]))
    other = torch.eye(4)
    def probe(batches, ratio, n=0, m=0):
        layer = nn.Linear(4,3,bias=False,device='cpu')
        layer.weight.copy_(original)
        wrapper = ctx['WrappedGPT'](layer)
        for batch in batches:
            wrapper.add_batch(batch,None)
        scope = dict(ctx,name='demo',subset={'demo':layer},wrapped_layers={'demo':wrapper},
                     sparsity_ratio=ratio,prune_n=n,prune_m=m)
        exec(operation,scope)
        mask = scope['W_mask']
        out = layer.weight.detach().clone()
        return dict(mask=mask,pruned=out,metric=scope['W_metric'],samples=wrapper.nsamples)
    full = probe([calibration],.5)
    scores = full['metric']
    assert full['samples']==1
    assert scores.tolist()==[[4,0,8,3],[3,4,8,9],[3,2,0,6]]
    assert full['pruned'].tolist()==[[4,0,1,0],[0,0,-1,-3],[-3,0,0,2]]
    nm = probe([calibration],.5,2,4)
    assert torch.equal(full['mask'],nm['mask'])
    pair = probe(list(calibration.split(2)),.5)
    assert pair['samples']==2 and torch.allclose(pair['metric']*math.sqrt(2),scores)
    assert torch.equal(pair['mask'],full['mask'])
    narrow = probe([calibration],.3)
    assert narrow['mask'].sum().item()==3 and (narrow['pruned']==0).sum().item()==3
    assert (original==0).sum().item()==2
    try:
        probe([calibration],.5,2,3)
    except RuntimeError as exc:
        assert 'out of range' in str(exc)
        tail = type(exc).__name__
    else:
        raise AssertionError('incomplete group accepted')
    ablation = []
    for activation,per_row in product([False,True],repeat=2):
        importance = scores if activation else original.abs()
        groups = importance.reshape(3 if per_row else 1,-1)
        remove = torch.argsort(groups,dim=1,stable=True)[:,:groups.shape[1]//2]
        mask = torch.zeros_like(groups,dtype=torch.bool).scatter_(1,remove,True).reshape_as(original)
        delta = original.masked_fill(mask,0)-original
        if per_row:
            expected = full if activation else probe([other],.5)
            assert torch.equal(mask,expected['mask'])
        if not activation and not per_row:
            assert (delta+original).tolist()==[[4,0,0,0],[3,-2,0,-3],[-3,0,0,2]]
        def error(x):
            return int((x@delta.T).square().sum().item())
        ablation.append(dict(activation=activation,per_row=per_row,kept=(~mask).sum(dim=1).tolist(),
                             calibration_sse=error(calibration),identity_sse=error(other)))
    return dict(ranking=ablation,same_mask_two_batches=True,original_zeros=2,selected_at_30=3,
                zeros_at_30=3,complete_2_of_4='same_mask',short_2_of_3=tail)


if __name__=='__main__':
    with cache.detached(), torch.no_grad():
        batch = ImageBatch(__file__,'llm-deploy-tiles-20261214',PRIOR,range(1159,1185),repo=REPO)
        cells = json.loads(batch.document(r'docs/chapter3/jupyter/wanda\.ipynb'))['cells']
        data = dict(torch=torch.__version__,device='cpu',temperature=temperature(),kl=divergence(),
                    pruning=wanda(cells),cache=digest(Path(cache.__file__).read_bytes()),
                    lab56=digest(Path(oracle.__file__).read_bytes()),loaded_weights=False)
        batch.finish(data,expected_unique=26)
