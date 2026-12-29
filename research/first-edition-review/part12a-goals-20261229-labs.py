"""Run the three printed blocks with their actual prerequisites and check the phase records."""
from contextlib import chdir,redirect_stdout
from importlib import import_module
from io import StringIO
from pathlib import Path
import json
import re
import sys
import weakref
import torch
from part11_proof import ROOT,digest,read,save,sha

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/12-training-systems/training-step-execution.md'
TABLE=ROOT/'docs/.vitepress/theme/data/lab66-moments.json'
replay=import_module('part12-replay-66-20261229')


def printed(top,obs):
    code=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(code)==3
    sys.path.insert(0,str(top/replay.LAB))
    module=import_module('observe')
    cfg=read(top/replay.LAB/'config.json')
    decoder=module.load_decoder()
    torch.set_default_dtype(torch.float32)
    decoder.configure_cpu(cfg['seed'])
    model=decoder.TinyDecoder(decoder.Config(**cfg['model']))
    seq=torch.tensor(cfg['sequences'],dtype=torch.long)
    inputs,targets=seq[:,:-1].clone(),seq[:,1:].clone()
    opts=dict(cfg['optimizer'])
    opts['betas']=tuple(opts['betas'])
    optimizer=torch.optim.AdamW(model.parameters(),**opts)
    scope=dict(model=model,optimizer=optimizer,inputs=inputs,targets=targets,torch=torch,
               weakref=weakref,packed_refs=[],language_loss=decoder.language_loss)
    result=[]
    for i,src in enumerate(code):
        if i==1:optimizer.zero_grad(set_to_none=True)
        out=StringIO()
        with redirect_stdout(out):
            exec(compile(src,PAGE,'exec'),scope)
        result.append(dict(sha256=sha(src.encode()),output=out.getvalue().splitlines()))
        if i<2:
            expected=obs['updates'][i]
            assert scope['loss'].item()==expected['loss'] and module.values(scope['logits'])==expected['logits']
            assert module.numerical_state(model,optimizer,True)==expected['before_step' if i else 'after_step']
        if i==1:assert len(scope['packed_refs'])==63 and all(r() is None for r in scope['packed_refs'])
    assert result[2]['output']==[f"{x['module']} {x['output']['shape']}" for x in obs['module_events'] if x['update']==1]+[
        f"{r['update']} {r['phase']} {r['optimizer_state_entries']}" for r in obs['phase_snapshots']]
    sys.path.pop(0)
    return result


def moments(obs):
    result=[]
    for item in obs['phase_snapshots']:
        n=item['update']
        g=sum(r['category']=='gradients' for r in item['known_owned_tensors'])
        held='retained_outputs' in item['category_logical_bytes']
        phase=item['phase']
        assert held==(phase not in ('initialized','drop_outputs'))
        assert g==(29 if phase in ('backward','optimizer_step') else 0)
        result.append(dict(round=n,phase=phase,gradient=g,entries=item['optimizer_state_entries'],
                           retained=held,loss=obs['updates'][n-1]['loss'] if held else None))
    assert len(result)==11
    return result


def matrix():
    x=[[1.,2.],[3.,4.]]
    w=[[1.,-1.],[.5,2.]]
    def loss():
        return sum(x[i][j]*w[j][i] for i in range(2) for j in range(2))
    assert loss()==7
    for param,other in [(x,w),(w,x)]:
        for i in range(2):
            for j in range(2):
                param[i][j]+=.125
                plus=loss()
                param[i][j]-=.25
                minus=loss()
                param[i][j]+=.125
                assert (plus-minus)/.25==other[j][i]


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    matrix()
    trace=replay.SELF.with_suffix('.json')
    prior=read(trace)
    assert prior['driver']==digest(replay.SELF) and prior['released']
    with replay.unpack() as (top,archive,sources),chdir(top):
        assert archive==prior['archive'] and sources==prior['sources']
        obs=read(top/replay.REF/'observed.json')
        assert replay.key(replay.normalized(obs))==prior['matched']['observed']
        data=moments(obs)
        listings=printed(top,obs)
        first=obs['phase_snapshots'][1]
        saved=first['packed_reachable_storages']
        assert saved['logical_bytes_sum']==34568 and saved['unique_storage_bytes_at_this_checkpoint']==33096
        assert obs['phase_snapshots'][6]['known_plus_packed_storages']['unique_storage_bytes_at_this_checkpoint']==66884
        assert 66884-35792==1936*8*2+29*4==31092
    if '--export' in sys.argv and not TABLE.exists():
        with TABLE.open('x',encoding='utf8',newline='\n') as f:
            f.write('[\n  '+',\n  '.join(json.dumps(x) for x in data)+'\n]\n')
    assert read(TABLE)==data
    save(SELF,dict(archive=archive,sources=sources,pages={PAGE:digest(ROOT/PAGE)},listings=listings,cases=data,
                   replay=digest(trace),table=digest(TABLE),exampleCalls=dict(forward=2,backward=2,step=1,targets=16)))
