from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
from lab_archive_20261228 import PIN,source,extract,call,sha,save

SELF=Path(__file__).resolve()
import json
import re


def exercise(work):
    base='46-llama-routing'
    pack=extract(work,base,'model-family-experiments/model-family-experiments.zip',
                 prefix='model-family-experiments/',keep=lambda p:'/labs/46-llama-routing/' in p)
    folder=work/'labs'/base
    original={}
    for item in read(ROOT/'labs'/base/'sources.json')['sources']:
        src=ROOT/item['local_snapshot']
        assert digest(src)==item['sha256']
        original[src.name]=digest(src)
    log=call(work,'labs/'+base+'/checks.py')
    assert re.search(r'Ran 25 tests',log) and log.strip().endswith('OK')
    call(work,'labs/'+base+'/run_lab.py','--output','labs/'+base+'/results/mine.json')
    ref=read(folder/'results/reference-v2.json')
    got=read(folder/'results/mine.json')
    differences=[key for key in ref if got.get(key)!=ref[key]]
    print('changes compared with reference',differences,flush=True)
    assert set(got)==set(ref) and set(differences)<=set(['environment','positions','routing'])
    def near(a,b):
        if isinstance(a,dict):
            assert set(a)==set(b)
            for key in a:near(a[key],b[key])
        elif isinstance(a,list):
            assert len(a)==len(b)
            for x,y in zip(a,b):near(x,y)
        elif type(a) is float:assert abs(a-b)<1e-12,(a,b)
        else:assert a==b
    for k in got:
        if k!='environment':near(ref[k],got[k])
    test=call(folder,'-c',PROBE)
    probe=json.loads(test)
    assert probe['grad'][0]==got['routing']['router_gradient'] and probe['grad'][1] is None
    assert probe['sameOutput'] and probe['sameExpertGradient'] and probe['expertNonzero']
    assert probe['biases']==[3.,1.5] and probe['unseen']==[0.,0.]
    return dict(pack=pack,originals=original,checks=25,reference=digest(folder/'results/reference-v2.json'),
                rerun=digest(folder/'results/mine.json'),differentKeys=differences,environment=got['environment'],
                mse=[got['routing'][k] for k in ('before_mse','after_mse')],probe=probe)


PROBE="""
import json
import torch
import mechanisms as m
from torch.nn.functional import scaled_dot_product_attention as sdpa
torch.set_num_threads(1)
x,r,a,b,c=m.example()
target=torch.tensor([[.1,.3],[-.2,.4],[.5,-.1]],dtype=m.DTYPE)
def trial(stop):
    gate=r.clone().requires_grad_()
    left=a.clone().requires_grad_()
    scores=x@gate
    chosen=scores.argmax(1)
    outputs=[]
    for t,e in enumerate(chosen.tolist()):
        u=scores[t,e].sigmoid()*x[t]
        outputs.append(.25*x[t]+m.expert(u.detach() if stop else u,left[e],b[e],c[e]))
    pred=torch.stack(outputs)
    loss=(pred-target).square().mean()
    grad,expert=torch.autograd.grad(loss,(gate,left),allow_unused=True,materialize_grads=False)
    return pred,grad,expert,chosen
p,g,w,ids=trial(False)
q,h,v,_=trial(True)
assert torch.equal(p,m.route(x,r,a,b,c)[0]) and g.abs().sum()>0
assert ids.tolist()==[0,1,0]
kv=torch.tensor([0.,0.,0.,3.,3.,3.],dtype=m.DTYPE).reshape(1,1,6,1)
zeros=torch.zeros_like(kv)
mask=m.visibility([5],list(range(6)),'chunk')
retained=[64*(2*t+6*((t-1)%3+1)) for t in range(1,13)]
masks=0
for length in range(1,13):
    for start in range(length):
        lhs=m.visibility(list(range(start,length)),list(range(length)),'chunk')
        rhs=torch.tensor([[k<=p and k//3==p//3 for k in range(length)] for p in range(start,length)])
        assert torch.equal(lhs,rhs)
        masks+=1
pred=[sdpa(zeros[:,:,:1],zeros,kv,attn_mask=a).item() for a in (mask,None)]
print(json.dumps(dict(grad=[g.tolist(),None if h is None else h.tolist()],sameOutput=torch.equal(p,q),
                      unseen=g[:,2].tolist(),expertNonzero=bool(w.abs().sum()>0),sameExpertGradient=torch.equal(w,v),
                      biases=pred,retainedBytes=retained,checkedMasks=masks,materializeGrads=False)))
"""


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='llama-mask-') as w:report=exercise(Path(w).resolve())
    assert not Path(w).exists()
    save(SELF,['llama-routing'],report)
    print(report['environment'],report['probe'])
