"""Lab175: check the two Micro widths at the crossing, then fork one of two requests."""
from pathlib import Path
from io import BytesIO
import sys
import ast
from hashlib import sha256
import json
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZipFile

import torch
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
MANIFEST=ROOT/'research/manifests/granite4-20261114.json'
M=read(MANIFEST)
D=ROOT/M['snapshot']
ARTICLES=['docs/zh-cn/'+x+'.md' for x in ('papers/granite-4','labs/hybrid-history','models/granite-4')]
PIN='d8f3ee9db6accf309bd1b4663452443366218a84'
PATH='docs/public/labs/hybrid-history/hybrid-history.zip'
SRC=ROOT/'labs/175-hybrid-history'


def verify(entry):
    p=D/entry['file']
    assert digest(p)==entry['sha256'] and p.stat().st_size==entry['bytes']
    return p


def cache_type():
    p,=[verify(v) for v in M['sources'] if v['file']=='modeling_granitemoehybrid.py']
    cls,=[n for n in ast.parse(p.read_text('utf8')).body
          if isinstance(n,ast.ClassDef) and n.name=='HybridMambaAttentionDynamicCache']
    assert not cls.bases and not cls.decorator_list
    methods=[n for n in cls.body if isinstance(n,ast.FunctionDef)]
    assert {n.name for n in methods}=={'__init__','update','get_seq_length','reorder_cache'}
    assert not any(n.decorator_list for n in methods)
    context={'torch':torch}
    exec(compile('from __future__ import annotations\n'+ast.unparse(cls),p.name,'exec'),context)
    return context[cls.name],digest(p),[cls.lineno,cls.end_lineno]


def configs(lab):
    result={}
    for spec in M['models']:
        rec,=[f for f in spec['files'] if f['file'].endswith('--config.json')]
        cfg=read(verify(rec))
        item=spec['repository'].split('granite-4.0-')[-1]
        p=lab[item]
        assert rec['url']==p['source']
        assert cfg['num_hidden_layers']==len(cfg['layer_types'])==p['layers']==40
        assert cfg['num_key_value_heads']==p['kv_heads']
        assert cfg['hidden_size']//cfg['num_attention_heads']==p['head_size']
        assert cfg['layer_types'].count('attention')==p['attention_layers']
        assert cfg['mamba_expand']*cfg['hidden_size']==p['inner']
        assert cfg['max_position_embeddings']==p['limit']==131072
        for k,j in [('state_size','d_state'),('conv_kernel','d_conv'),('groups','n_groups'),
                    ('ssm_heads','n_heads'),('ssm_head_size','d_head')]:
            assert cfg['mamba_'+j]==p[k]
        cfg['layers_block_type']=cfg['layer_types']
        result[item]=SimpleNamespace(**cfg)
    assert result.keys()==lab.keys()
    return result


def calc_type(work):
    data=subprocess.check_output(['git','show',PIN+':'+PATH],cwd=ROOT)
    with ZipFile(BytesIO(data)) as z:
        assert not z.testzip()
        assert set(z.namelist())=={'hybrid-history/'+s for s in (
            'LICENSE.md','THIRD_PARTY_NOTICES.md','README.md','check.py','profiles.json','run.py')}
        for name in ['README.md','check.py','run.py','profiles.json']:
            part=z.read('hybrid-history/'+name)
            assert part==(SRC/name).read_bytes()
            (work/name).write_bytes(part)
    report=subprocess.check_output([sys.executable,'-B','-S','check.py'],cwd=work).decode().strip()
    assert '530' in report
    # Only the project's own short CPU calculator. No upstream imports.
    env={'__file__':str(work/'run.py'),'__name__':'lab175'}
    exec(compile((work/'run.py').read_bytes(),'run.py','exec'),env)
    return env['ledger'],env['profiles'](),sha256(data).hexdigest(),report


def totals(cache,batch):
    groups=[]
    for blocks in (cache.key_cache,cache.value_cache,cache.conv_states,cache.ssm_states):
        assert len(blocks)==40 and all(t.device.type=='cpu' and t.size(0)==batch for t in blocks)
        groups.append(sum(t.numel()*t.element_size() for t in blocks))
    k,v,memory,state=groups
    return dict(kv_bytes=k+v,conv_bytes=memory,ssm_bytes=state,total_bytes=sum(groups))


def branch(cache):
    groups=(cache.key_cache,cache.value_cache,cache.conv_states,cache.ssm_states)
    for g,blocks in enumerate(groups):
        for i,t in enumerate(blocks):
            if not t.numel():continue
            target=t.view(2,-1)
            target[0,0]=g*100+i
            target[1,0]=g*100+i+50
    cache.reorder_cache(torch.tensor([1,1,0],dtype=torch.long))
    groups=(cache.key_cache,cache.value_cache,cache.conv_states,cache.ssm_states)
    tests=[]
    for g,blocks in enumerate(groups):
        passed=0
        for i,t in enumerate(blocks):
            assert t.size(0)==3
            if not t.numel():continue
            target=t.view(3,-1)
            a=g*100+i
            assert target[:,0].tolist()==[a+50,a+50,a]
            target[0,0]=-1
            assert target[:,0].tolist()==[-1,a+50,a]
            passed+=1
        tests.append(passed)
    return tests


def cpu():
    kind,source,span=cache_type()
    rows={}
    with TemporaryDirectory(prefix='book-history-') as location:
        ledger,ps,checksum,check=calc_type(Path(location))
        conf=configs(ps)
        for item in ('micro','h-micro'):
            cfg=conf[item]
            p=ps[item]
            tracker=kind(cfg,2,dtype=torch.float16,device='cpu')
            assert len(tracker.transformer_layers)==p['attention_layers']
            snapshots=[]
            for n,count in [(528,528),(529,1),(530,1)]:
                shape=(2,p['kv_heads'],count,p['head_size'])
                for i in tracker.transformer_layers:
                    tracker.update(torch.full(shape,float(i+1),dtype=torch.float16),
                                   torch.full(shape,-float(i+1),dtype=torch.float16),i)
                assert tracker.get_seq_length()==n
                row=totals(tracker,2)
                assert row==ledger(p,n,2,2)
                snapshots.append([n,row])
            passed=branch(tracker)
            assert sum(passed)==80
            after=totals(tracker,3)
            assert after==ledger(p,530,3,2)
            rows[item]=dict(lengths=snapshots,branched=after,checks=passed)
            del tracker
        assert rows['micro']['lengths'][1][1]['total_bytes']==rows['h-micro']['lengths'][1][1]['total_bytes']==86671360
        deltas=[a[1]['total_bytes']-b[1]['total_bytes'] for a,b in
                zip(rows['h-micro']['lengths'],rows['micro']['lengths'],strict=True)]
        assert deltas==[147456,0,-147456]
    assert not Path(location).exists()
    return dict(source=source,lines=span,torch=torch.__version__,observed=rows,delta=deltas,check=check,
                zip=checksum,removed=True,modelForward=False,gpu=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    torch.set_num_threads(1)
    result=dict(driver=digest(SELF),manifest=digest(MANIFEST),commit=PIN,
                pages={n:digest(ROOT/n) for n in ARTICLES},cpu=cpu())
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,result)
    assert read(out)==result
    print(result['cpu'])
