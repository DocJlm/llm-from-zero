"""Verify same-time storage aliasing and compare zero gradients with absent gradients."""
from contextlib import chdir,redirect_stdout
from importlib import import_module
from io import StringIO
from pathlib import Path
import ast
import re
import torch
from part11_proof import ROOT,digest,read,save,sha

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/training-memory-lifecycle.md'
TABLE=ROOT/'docs/.vitepress/theme/data/training-storage.json'
replay=import_module('part12-replay-66-20261229')


def identity(row):
    t=row['tensor']
    assert t['logical_bytes']==t['numel']*{'torch.int64':8,'torch.float64':8,'torch.bool':1,'torch.float32':4}[t['dtype']]
    return t['device'],t['storage_address_in_this_process'],t['storage_bytes']


def storage(obs):
    rows=[]
    for checkpoint in obs['phase_snapshots']:
        owned=checkpoint['known_owned_tensors']
        retained=checkpoint['packed_wrappers_reachable']
        first=set(map(identity,owned))
        second=set(map(identity,retained))
        sizes=[sum(k[-1] for k in group) for group in (first,second,first|second,first&second)]
        for n,z in zip(['known_owned_storages','packed_reachable_storages','known_plus_packed_storages'],sizes[:3]):
            assert z==checkpoint[n]['unique_storage_bytes_at_this_checkpoint']
        categories={}
        for r in owned:
            k=r['category']
            categories[k]=categories.get(k,0)+r['tensor']['logical_bytes']
        assert categories==checkpoint['category_logical_bytes']
        assert sizes[3]==sizes[0]+sizes[1]-sizes[2]
        rows.append(dict(phase=checkpoint['phase'],update=checkpoint['update'],categories=categories,
                         entries=checkpoint['optimizer_state_entries'],owned=sizes[0],packed=sizes[1],union=sizes[2]))
    assert read(TABLE)==rows and len(rows)==11
    assert [rows[1][k] for k in ('owned','packed','union')]==[16200,33096,35792]
    assert [rows[i+5]['union']-rows[i]['union'] for i in range(1,6)]==[31092,31092,0,0,0]
    return rows


def snippets(obs):
    code=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(code)==3
    result=[]
    for i,src in enumerate(code):
        scope={}
        out=StringIO()
        if i==0:
            p=torch.nn.Parameter(torch.ones(1,dtype=torch.float64))
            scope['optimizer']=torch.optim.AdamW([p],foreach=False,fused=False)
            for j,line in enumerate(src.splitlines()):
                p.grad=torch.ones_like(p)
                exec(compile(line,PAGE,'exec'),scope)
                if j==0:assert p.grad is None
                else:assert p.grad is not None and not bool(p.grad.any())
            exec(compile(src,PAGE,'exec'),scope)
            assert p.grad is None
        else:
            with redirect_stdout(out):exec(compile(src,PAGE,'exec'),scope)
        result.append(dict(sha256=sha(src.encode()),output=out.getvalue().splitlines()))
    assert result[1]['output']==['True 1 0.2 False','False 2 0.18 True']
    for line,row in zip(result[2]['output'],obs['phase_snapshots'],strict=True):
        update,phase,payload=line.split(' ',2)
        assert int(update)==row['update'] and phase==row['phase']
        assert ast.literal_eval(payload)==row['category_logical_bytes']
    return result


def views():
    p=torch.nn.Parameter(torch.tensor([[-1,0,1],[2,-2,.5]],dtype=torch.float64))
    v=p[:,1:]
    d=v.detach()
    assert v.data_ptr()==d.data_ptr()==p.data_ptr()+8
    assert sum(t.numel()*t.element_size() for t in (p,v,d))==112
    assert len({t.untyped_storage().data_ptr() for t in (p,v,d)})==1
    del p
    assert v.untyped_storage().nbytes()==d.untyped_storage().nbytes()==48 and torch.equal(v,d)
    stages=[[40,0,0,100,0],[40,40,0,60,0],[40,40,80,0,20],[40,0,80,100,0]]
    assert max(map(sum,stages))==220 and sum(map(max,zip(*stages,strict=True)))==280


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert str(torch.__version__)=='2.8.0+cpu'
    views()
    prior=replay.SELF.with_suffix('.json')
    trace=read(prior)
    assert trace['driver']==digest(replay.SELF) and trace['released']
    with replay.unpack() as (top,archive,sources),chdir(top):
        assert trace['archive']==archive and trace['sources']==sources
        obs=read(top/replay.REF/'observed.json')
        assert replay.key(replay.normalized(obs))==trace['matched']['observed']
        cases=storage(obs)
        listings=snippets(obs)
    save(SELF,dict(archive=archive,sources=sources,replay=digest(prior),table=digest(TABLE),cases=cases,
                   listings=listings,pages={PAGE:digest(ROOT/PAGE)},scalarCalls=4,scalarUpdates=3))
