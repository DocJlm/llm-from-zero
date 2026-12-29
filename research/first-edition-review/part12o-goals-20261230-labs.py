"""Run the two standalone listings and exercise the async loop with real and failed saves."""
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import ast
import json
import re
import shutil
import subprocess
import sys

from part11_proof import ROOT,digest,save,sha
from part12_parallel import REPLAY,record,unpack,lab

PAGE='docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md'
SELF=Path(__file__).resolve()


def budget():
    mib=2**20
    N,K=2**20,16
    output=[]
    for count,div,seconds,act,temp,copies in [(1,1,12,8,0,0),(2,1,8,4,0,2),(2,2,10,4,1,3)]:
        space=4*(4*N//div+K)+(act+temp+2)*mib
        sent=copies*(count-1)*4*N//count
        output.append([space,sent,seconds,seconds*count])
    assert [a-64 for a,*_ in output]==[n*mib for n in [26,22,15]]
    assert [s for a,s,*_ in output]==[0,4*mib,6*mib]
    data={}
    for i,cap in enumerate([15*mib,15*mib+64,22*mib,24*mib,27*mib]):
        for j,limit in enumerate([11,15,18,20]):
            rows=[]
            ok=[]
            for name,(need,_,seconds,usage) in zip('ABC',output):
                cost=usage if j else seconds
                fits=need<=cap and cost<=limit
                if fits:ok.append((seconds,name))
                rows.append([cap-need,cost,fits])
            data[f'{i}-{j}']=[limit,rows,min(ok)[1] if ok else None]
    return output,data


def run(top,file,src,*args):
    script=top/file
    if not script.exists():script.write_text(src,'utf8')
    assert script.read_text('utf8')==src
    return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',file,*args],
                                    cwd=top,encoding='utf8',timeout=30).splitlines()


def pair(top,src):
    first=run(top,'resume_pair.py',src,'save')
    saved=json.loads((top/'step1.json').read_bytes())
    assert saved==dict(step=1,cursor=2,w=2,v=-4)
    replay=run(top,'resume_pair.py',src,'compare')
    assert replay[1:3]==first[1:] and len(first)==3 and len(replay)==12
    rows=[]
    for j,label in enumerate(['完整','清空动量','跳过一批','两处都改']):
        assert replay[3*j]==label
        steps=[]
        for i,line in enumerate(replay[3*j+1:3*j+3]):
            k,a,b,g,v,w=line.split()
            ids=list(ast.literal_eval(a+b))
            start=2+2*(j//2+i)
            assert int(k)==2+i and ids==[start,start+1]
            steps.append([ids,*map(float,[g,v,w])])
        rows.append(steps)
    assert [[a[-1],b[-1]] for a,b in rows]==[[3,4],[2,3],[4,3],[3,2]]
    return rows


def boundary(top,src):
    out=run(top,'read_boundary.py',src)
    assert out[0]=='reference-v1 failed' and out[4]=='reference-linux-v1 complete'
    calls=[[int(line.split()[-1]) for line in out[i:i+3]] for i in (1,5)]
    assert calls==[[2,0,0],[2,2,2]]
    assert out[8:]==['保存时的步号 3','0 [8, 8, 8]','1 [5, 5, 5]']
    return out

def saves(top,src):
    import torch
    import torch.distributed.checkpoint as dcp
    assert torch.__version__=='2.8.0+cpu' and not torch.distributed.is_initialized()
    compiled=compile(src,PAGE,'exec')
    # Single process, two successive snapshots of the same ordinary tensor storage.
    tensor=torch.tensor([0,0])
    paths=[top/'first',top/'last']
    exec(compiled,dict(checkpoint_ids=paths,app={'state':tensor},
                       train_one_update=lambda:tensor.add_(torch.tensor([1,2]))))
    tensor.zero_()
    loaded=[]
    for p in paths:
        dst=torch.full_like(tensor,-1)
        dcp.load({'app':{'state':dst}},checkpoint_id=p)
        loaded.append(dst.tolist())
    assert loaded==[[1,2],[2,4]]
    traces=[]
    for update_fail,save_fail,expected in [(False,0,[]),(True,0,['update']),(False,1,['save1']),
                                          (False,2,['save2']),(True,1,['update','save1'])]:
        events=[]
        class Observed(Future):
            def result(self,timeout=None):
                events.append('wait'+str(self.n))
                return super().result(timeout)
        def submit(state,checkpoint_id):
            events.append('save'+str(checkpoint_id))
            f=Observed()
            f.n=checkpoint_id
            if save_fail==checkpoint_id:f.set_exception(OSError('save'+str(save_fail)))
            else:f.set_result(None)
            return f
        def step():
            events.append('step')
            if update_fail and len(events)>1:raise ValueError('update')
        with patch.object(dcp,'async_save',submit):
            errors=[]
            try:exec(compiled,dict(checkpoint_ids=[1,2],app={},train_one_update=step))
            except ExceptionGroup as e:errors=[str(ex) for ex in e.exceptions]
            except (OSError,ValueError) as e:errors=[str(e)]
        assert errors==expected
        assert events==['step','save1','step','wait1']+([] if update_fail or save_fail==1 else ['save2','wait2'])
        traces.append([events,errors])
    return dict(torch=str(torch.__version__),loaded=loaded,injected=traces)


if __name__=='__main__':
    if not __debug__ or sys.version_info<(3,11):raise ValueError('Use Python 3.11+ with assertions')
    info,_=record(72)
    other,_=record(73)
    info['sources'].update(other['sources'])
    info['other']=digest(REPLAY.with_name(REPLAY.name+'-73.json'))
    src=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    a,b,c=src
    with unpack(72) as (top,_,_),unpack(73) as (two,_,_):
        shutil.copytree(two/lab(73),top/lab(73))
        scores=pair(top,a)
        evidence=boundary(top,c)
        snapshots=saves(top,b)
    assert not top.exists() and not two.exists()
    table,cases=budget()
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},table=table,cases=cases,scores=scores,
                   listings=[sha(s.encode()) for s in src],boundary=evidence,checkpoints=snapshots))
