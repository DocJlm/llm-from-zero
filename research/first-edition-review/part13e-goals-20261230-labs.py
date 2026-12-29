"""Cross-check the iteration selector, four schedules, attention isolation and archived call intervals."""
from copy import deepcopy
from fractions import Fraction as F
from importlib import import_module
from pathlib import Path
from statistics import median
import json
import subprocess
from part11_proof import ROOT,digest,listings,save,sha

PAGE='docs/zh-cn/course/13-inference-deployment/serving-schedule.md'
SELF=Path(__file__).resolve()
READER=import_module('part13-reader-replay-20261230')
JOBS=dict(A=(2,4,1),B=(3,1,1),C=(4,2,2))


def request(k,n,length=None):
    p,m,a=JOBS[k]
    return dict(id=k,arrival=a,state='READY' if n else 'NEW',max_total_tokens=length or p+m)


def schedule(select,policy,capacity):
    group=['AB','AC','AC','A'] if (policy,capacity)==('continuous',12) else ['AB','A','A','A','C','C']
    frames=[]
    for i,expected in enumerate(group):
        done={k:sum(k in earlier for earlier in group[:i]) for k in JOBS}
        live=[request(k,n) for k,n in done.items() if JOBS[k][2]<=i+1 and n<JOBS[k][1]]
        before=sum(r['max_total_tokens'] for r in live if r['state']=='READY')
        if policy=='locked' and before:live=[r for r in live if r['state']=='READY']
        old=deepcopy(live)
        chosen,new,planned=select(live,before,capacity,2)
        assert live==old and ''.join(chosen)==expected
        assert new==[(k,sum(JOBS[k][:2])) for k in expected if done[k]==0]
        assert planned<=capacity
        rows=[]
        released=0
        offsets=[0]
        wait=''
        for k,(p,m,a) in JOBS.items():
            previous=done[k]
            if k in chosen:
                width=p if not previous else 1
                offsets.append(offsets[-1]+width)
                done[k]+=1
                state='本轮完成' if done[k]==m else '本轮生成'
                if done[k]==m:released+=p+m
            else:
                width=0
                state='已完成' if previous==m else '尚未到达' if a>i+1 else '等待'
                if state=='等待':
                    assert k=='C' and (policy=='locked' or before+p+m>capacity)
                    wait='整批还没结束' if policy=='locked' else '还差 2 个预留槽'
            rows.append(dict(id=k,input=width,output=done[k],cached=p+done[k]-1 if done[k] else 0,status=state))
        remaining=sum(p+m for k,(p,m,a) in JOBS.items() if 0<done[k]<m)
        assert remaining==planned-released
        frames.append(dict(before=before,added=planned-before,freed=released,reserved=remaining,
                           offsets=offsets,rows=rows,wait=wait))
    assert sum(x['offsets'][-1] for x in frames)==13 and sum(done.values())==7
    return frames


def isolation():
    # Single head, scalar channels, zero logits. Separate and joint attention use the same values.
    keys=[('A',0,30),('A',1,60),('A',2,90)]+[('C',j,j+1) for j in range(4)]
    queries=keys[2:]
    visible=[]
    joined=[]
    crossed=[]
    for i,(name,q,_) in enumerate(queries):
        allowed=[j for j,(r,k,_) in enumerate(keys) if r==name and k<=q]
        visible.append(allowed)
        joined.append(F(sum(keys[j][2] for j in allowed),len(allowed)))
        crossed.append(F(sum(v for r,k,v in keys[:i+3]),i+3))
    assert joined==[60,1,F(3,2),2,F(5,2)] and crossed[1]==F(181,4)
    assert list(map(len,visible))==[3,1,2,3,4]
    return dict(visible=visible,joined=list(map(str,joined)),wrong=list(map(str,crossed)))


def intervals(record):
    summary=json.loads(record['summary.json'])
    raw={}
    for entry in summary['rounds']:
        name=entry['path']
        spans=[]
        for i in range(1,7):
            r=json.loads(record[f'attempt/{name}/Q{i:02}/outer-result.json'])
            assert r['task_id']==entry['id']+f'/Q{i:02}' and r['exit_code']==0
            begin,finish=r['subprocess_call_offset_seconds'],r['subprocess_return_offset_seconds']
            assert 0<=begin<finish<=entry['duration_seconds']
            spans.append([begin,finish])
        concurrency=max(sum(a<=t<b for a,b in spans) for t,end in spans)
        assert concurrency==entry['concurrency']
        raw[name]=spans
    x,y=raw['R01-A-C1'][:2]
    assert x[1]<y[0]
    u,v=raw['R02-B-C2'][:2]
    assert v[0]<u[0]<u[1]<v[1]
    assert [round(v[0],6),round(u[0],6)]==[.002974,.003154]
    assert [round(t,3) for pair in (x,y,u,v) for t in pair]==[.002,2.165,2.184,4.092,.003,3.590,.003,3.724]
    return raw


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    archive,files=READER.bundle(READER.BOOK)
    cpu,record=READER.bundle(READER.CPU)
    (scope,listing),=listings(PAGE,1)
    select=scope['select_iteration']
    other=[request('A',1),request('B',0,7),request('C',0,2)]
    assert select(other,6,12,3)==(['A'],[],6)
    assert select(other,6,12,0)==([],[],6)
    running=[dict(other[0],state='RUNNING'),other[2]]
    assert select(running,6,12,2)==(['C'],[('C',2)],8)
    assert select(other[1:],0,12,3)==(['B','C'],[('B',7),('C',2)],9)
    cases={f'{mode}-{cap}':schedule(select,mode,cap) for mode in ('continuous','locked') for cap in (12,10)}
    script="""import { reservationRounds } from './docs/.vitepress/theme/utils/batch-reservations.mjs'
    console.log(JSON.stringify(process.argv.slice(1).map(s=>s.split('-')).map(([k,c])=>reservationRounds(k,Number(c)))))"""
    actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',script,*cases],cwd=ROOT))
    assert actual==list(cases.values())
    stats=[F(t,n) for t,n in [(100,1),(400,4),(900,3)]]
    assert median(stats)==100 and sum(stats)/3==F(500,3) and F(1400,8)==175
    assert round(F(6810,185),1)==F(368,10)
    save(SELF,dict(pin=READER.PIN,archive=archive,extra=cpu,pages={PAGE:digest(ROOT/PAGE)},cases=cases,
             sources={k:sha(v) for k,v in files.items() if k.startswith('labs/81-inference-benchmark/')},
             spans=intervals(record),example=isolation(),listing=listing))
