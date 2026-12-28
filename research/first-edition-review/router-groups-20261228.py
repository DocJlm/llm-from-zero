"""Run just the frozen Mistral4 top-k class with synthetic logits, no external weights."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import torch
import torch.nn as nn
import torch.nn.functional as F

from part17_reader_zip import ROOT, read, write, digest

SELF=Path(__file__).resolve()
SRC=ROOT/'.references/mistral-general-adopted-v1'
HF=SRC/'transformers/src/transformers/models/mistral4'
SNAPSHOTS={}


def snapshot(p,sha,record='mistral-general-adopted-v1-phase1'):
    stamp=digest(p)
    assert stamp==sha and stamp in (ROOT/'research/manifests'/(record+'.json')).read_text('utf8')
    SNAPSHOTS[p.name]=stamp
    return p.read_text('utf8')


def load():
    text=snapshot(HF/'modeling_mistral4.py','b2f15da2b1a1bd0fc2ff4259bb5dc3b796d5f19ceb610bed7a3479e74fc787c4')
    cfg=HF/'configuration_mistral4.py'
    assert '"num_local_experts": "n_routed_experts"' in snapshot(cfg,digest(cfg))
    file=SRC/'hf/Mistral-Small-4-119B-2603/config.json'
    config=json.loads(snapshot(file,'113ea221dcf0dc7adc2af52ad84933a5830b663b679a4753a78a98f757de8737'))['text_config']
    cls,=[v for v in ast.parse(text).body if isinstance(v,ast.ClassDef) and v.name=='Mistral4TopkRouter']
    assert not cls.decorator_list and [f.name for f in cls.body]==['__init__','forward']
    namespace={'torch':torch,'nn':nn,'F':F}
    exec(compile(ast.Module(body=[cls],type_ignores=[]),'frozen_router','exec'),namespace)
    return namespace[cls.name],config


@torch.no_grad()
def probe(cls,n,g,k,keep,width,logits,scale=1.0):
    # Feed [1,0,...,0], putting the chosen logits in the first column of the synthetic router.
    cfg=SimpleNamespace(num_experts_per_tok=k,num_local_experts=n,hidden_size=width,
                  routed_scaling_factor=scale,n_group=g,topk_group=keep,norm_topk_prob=True)
    layer=cls(cfg).to(device='cpu',dtype=torch.float64)
    layer.weight[:,0].copy_(logits)
    x=torch.zeros(1,width,dtype=torch.float64)
    x[0,0]=1
    raw,weights,index=layer(x)
    torch.testing.assert_close(logits,raw[0],rtol=0,atol=0)
    order=index[0].argsort()
    ids=index[0][order]
    received=weights[0][order]
    torch.testing.assert_close(received,logits[ids].softmax(0)*scale,atol=1e-14,rtol=0)
    return dict(experts=n,groups=g,kept=keep,k=k,width=width,ids=ids.tolist(),weights=received.tolist())


def band():
    one=ROOT/'.references/mistral-early-code-v1/mistral7b-release/one_file_ref.py'
    body=snapshot(one,'9aa56d7ce49ac63d70bf9ac9da19dd58fa3e20756dd0ee3b94150863af83ad5c','mistral-early-code-v1')
    assert 'torch.triu(mask, diagonal=-self.args.sliding_window)' in body
    observations=[]
    for w in (1,3,4,8,16,32):
        n=2*w+1
        # Reimplement just the band shown at lines 253-262, no model forward.
        source=torch.triu(torch.tril(torch.ones(n,n)),diagonal=-w).log().isfinite()
        lesson=torch.triu(torch.tril(torch.ones(n,n)),diagonal=1-w).bool()
        changes=(source!=lesson).nonzero().tolist()
        assert changes==[[q,q-w] for q in range(w,n)]
        observations.append(dict(w=w,queries=n,extra=len(changes),first=changes[0]))
    return observations


def main():
    torch.set_num_threads(1)
    cls,c=load()
    assert c['norm_topk_prob'] and c['routed_scaling_factor']==1.0
    assert (c['n_group'],c['topk_group'],c['n_routed_experts'],c['num_experts_per_tok'])==(1,1,128,4)
    example=torch.tensor([40.,1.,30.,29.],dtype=torch.float64).log()
    grouped=probe(cls,4,2,2,1,1,example)
    single=probe(cls,4,1,2,1,1,example)
    assert grouped['ids']==[2,3] and single['ids']==[0,2]
    logits=(torch.arange(128,dtype=torch.float64)+1).log()
    small=probe(cls,c['n_routed_experts'],c['n_group'],c['num_experts_per_tok'],c['topk_group'],
                c['hidden_size'],logits,c['routed_scaling_factor'])
    assert small['ids']==[124,125,126,127]
    assert (c['kv_lora_rank']+c['qk_rope_head_dim'])*c['num_hidden_layers']==11520
    assert 2*c['hidden_size']**2==33554432
    value=dict(program=digest(SELF),torch=torch.__version__,device='cpu',dtype='float64',threads=1,
               teaching=grouped,single=single,config=small,band=band(),files=SNAPSHOTS)
    path=SELF.with_suffix('.json')
    if path.exists():assert read(path)==value
    else:write(path,value)
    print(grouped,single,small)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    main()
