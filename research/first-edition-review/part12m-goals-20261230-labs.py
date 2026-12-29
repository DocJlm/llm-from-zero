"""Reconstruct dependencies, live sets and update boundaries from the four saved event lists."""
from pathlib import Path
from fractions import Fraction as F
import ast
import json
import re
import sys
from part11_proof import ROOT,read,sha,digest,save
from part12_parallel import record,lab,unpack

PAGE='docs/zh-cn/course/12-training-systems/pipeline-parallel-training.md'
SELF=Path(__file__).resolve()
TABLE=ROOT/'docs/.vitepress/theme/data/pipeline-live.json'
FRAME=ROOT/'docs/public/labs/pipeline-schedules-reference-v1.html'


def inspect_case(plan,item):
    timeline=item['timeline']
    policy=item['schedule']
    dur,=[c for c in plan['cases'] if c['id']==item['case_id']]
    events={e['id']:e for e in timeline['events']}
    assert len(events)==len(timeline['events'])==64 and len(item['checks'])==6
    assert all(c['status']=='passed' for c in item['checks'])
    def event(s,v,m):return f's{s}/{v}{m}'
    ranges=[]
    busy=[]
    for s in range(4):
        f=[f'F{i}' for i in range(8)]
        b=[f'B{i}' for i in range(8)]
        w=4-s
        if policy=='fill_drain_fifo_backward':queue=f+b
        else:
            assert policy=='synchronous_1f1b'
            queue=f[:w]+[a for pair in zip(b,f[w:]) for a in pair]+b[8-w:]
        assert queue==timeline['queues'][s]
        last=None
        work=0
        for symbol in queue:
            ph,m=symbol[0],int(symbol[1])
            label=event(s,ph,m)
            rec=events[label]
            assert (rec['stage'],rec['phase'],rec['microbatch'],rec['logical_version'])==(s,ph,m,0)
            preds={last} if last else set()
            if ph=='F' and s>0:preds.add(event(s-1,'F',m))
            if ph=='B':
                preds.add(event(s,'F',m))
                if s<3:preds.add(event(s+1,'B',m))
            assert sorted(preds)==sorted(rec['predecessors']),label
            assert rec['start']==max((events[k]['end'] for k in preds),default=0)
            cost=dur['forward_duration' if ph=='F' else 'backward_duration'][s]
            assert rec['end']-rec['start']==rec['duration']==cost and rec['status']=='completed'
            if dur['id']=='balanced' and policy=='synchronous_1f1b' and ph=='B':
                assert rec['end']==12-2*s+3*m
            work+=cost
            last=label
        busy.append(work)
        ranges.append([[events[event(s,'F',m)]['start'],events[event(s,'B',m)]['end']] for m in range(8)])
    T=max(r['end'] for r in events.values())
    assert timeline['logical_update_boundary']==dict(time=T,from_version=0,to_version=1,
        backward_events_completed=32,numeric_optimizer_calls=0)
    stats=timeline['stats']
    assert stats['busy_by_stage']==busy and T==stats['makespan']
    assert stats['total_device_idle']==4*T-sum(busy) and stats['idle_by_stage']==[T-x for x in busy]
    units=plan['saved_activation_bytes_per_microbatch_by_stage']
    intervals=timeline['activation_intervals']
    assert len(intervals)==32
    for row in intervals:
        s=row['stage']
        assert [row['start'],row['end']]==ranges[s][row['microbatch']] and row['bytes']==units[s]
    by_time={x['time']:x for x in timeline['activation_snapshots']}
    assert len(by_time)==len(timeline['activation_snapshots'])
    # Snapshots are taken for every event boundary, even when no slot changes.
    assert set(by_time)=={rec[k] for rec in events.values() for k in ('start','end')}
    peaks=[0]*4
    totals=[]
    for tick in range(T+1):
        active=[[i for i,(lo,hi) in enumerate(stage) if lo<=tick<hi] for stage in ranges]
        counts=list(map(len,active))
        sizes=[u*n for u,n in zip(units,counts)]
        if tick in by_time:
            assert by_time[tick]==dict(time=tick,active_microbatches=active,counts=counts,bytes=sizes)
        peaks=list(map(max,peaks,counts))
        totals.append(sum(sizes))
    assert totals[-1]==0 and peaks==stats['inflight_peaks']
    assert [n*u for n,u in zip(peaks,units)]==stats['payload_peaks_bytes']
    view=[[e['id'],e['start'],e['end'],e['predecessors']] for e in sorted(events.values(),key=lambda v:(v['start'],v['stage'],v['id']))]
    return ranges,dict(time=T,events=view,totals=totals,idle=stats['total_device_idle'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,r=record(75)
    page=(ROOT/PAGE).read_text('utf8')
    code=re.findall(r'^```python\n(.*?)^```$',page,re.S|re.M)
    assert len(code)==2
    schedule=ast.parse(code[0])
    assert [v.value.value for v in ast.walk(schedule) if isinstance(v,ast.keyword) and v.arg=='scale_grads']==[False]
    plan=ast.literal_eval(ast.parse(code[1]).body[0].value)
    assert all(plan[k]==r['fixture'][k] for k in plan)
    with unpack(75) as (top,_,_):
        assert (top/lab(75)/'results/reference-v1/timeline.html').read_bytes()==FRAME.read_bytes()
    frame=json.loads(FRAME.read_text('utf8').split('id="saved-data" type="application/json">')[1].split('</script>')[0])
    assert frame['cases']==r['cases'] and frame['fixture']==r['fixture']
    table=[]
    cases={}
    for i,item in enumerate(r['cases']):
        ranges,cases[str(i)]=inspect_case(plan,item)
        table.append(ranges)
    assert [c['time'] for c in cases.values()]==[33,33,57,53]
    assert [c['idle'] for c in cases.values()]==[36,36,108,92]
    assert [c['totals'][12] for c in list(cases.values())[:2]]==[1280,480]
    assert F(9,24)==F(3,8) and F(9,33)==F(3,11)
    if '--export' in sys.argv and not TABLE.exists():
        with TABLE.open('x',encoding='utf8',newline='\n') as out:
            out.write('[\n  '+',\n  '.join(json.dumps(row) for row in table)+'\n]\n')
    assert read(TABLE)==table
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},cases=cases,table=digest(TABLE),
                   frame=digest(FRAME),code=[sha(c.encode()) for c in code]))
