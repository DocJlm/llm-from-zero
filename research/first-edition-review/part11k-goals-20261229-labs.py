"""Count tensor bytes and use closed forms for the five-batch teaching schedule."""
from importlib import import_module
from itertools import product
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import re
from part11_proof import ROOT,COURSE,read,digest,listings,save

SELF=Path(__file__).resolve()
PAGE=COURSE+'rl-resource-costs.md'
replay=import_module('part11-replay-65-20261229')
G=2**30


def schedules():
    cases=[]
    for overlap,refresh,seconds in product([False,True],[1,2,3],[12,20,28]):
        rows=[]
        period=max(20,seconds)
        for i in range(5):
            refresh_batch=i-i%refresh
            if overlap:
                start=i*20
                train=20+i*period
                published=max(0,(20*refresh_batch-20-seconds)//period+1)
            else:
                start=i*(20+seconds)
                train=start+20
                published=refresh_batch
            rows.append([start,start+20,train,train+seconds,17+published,17+i,i-published])
        total=rows[-1][3]
        cases.append([overlap,refresh,seconds,total,total*(8 if overlap else 4),max(r[-1] for r in rows),rows])
    assert cases[0][3:6]==[160,640,0] and cases[9][3:6]==[112,896,1]
    assert cases[11][-1][-1][2]==132 and cases[11][-1][-1][1]==100
    return cases


def bytes_and_positions(scope):
    assert sum(scope['prompts'])==104
    def count(x):return [sum(x),len(x)*max(x)-sum(x),len(x)*max(x)]
    assert count(scope['responses'])==[296,344,640] and count(scope['inputs'])==[680,568,1248]
    alt=[*scope['responses']]
    alt[15]=18
    other=[p+v-1 for p,v in zip([p for p in scope['prompts'] for i in range(4)],alt,strict=True)]
    assert count(alt)==[294,282,576] and count(other)==[678,506,1184]
    assert (2*3+6*2)*680*10**9==12_240_000_000_000
    d=32
    layer=d*d*4+2*d*128+4*d
    parameters=3*64*d+2*layer+2*d
    assert layer==12416 and parameters==31040
    assert 4*39*d*4==19968 and 640*(8+4+4+1)+32*8==11136
    assert 32*20*64000*4==163840000
    small_cache=2*2*8*40*4*8*4
    assert small_cache==163840 and 6*parameters*4+small_cache==908800
    states=[7*10**9*16,14*10**9+10**7*16]
    states.extend([states[1]+14*10**9,states[1]+10**7*4])
    assert [round(v/G,3) for v in states]==[104.308,13.188,26.226,13.225]
    assert 2*32*8*128*2048*8*2==2*G
    cases=[]
    for c,t in product([8,16,32],[2048,3072,4096]):
        cache=c*t*48*1024
        total=16_000_000_000+2_000_000_000*2+cache
        cases.append([c,t,cache,total,24*G-total])
    assert [r[:2] for r in cases if r[-1]<0]==[[32,4096]]
    return cases,dict(parameters=parameters,smallCache=small_cache,states7B=states,
                      shortened=[count(alt),count(other)])


def reverse_order():
    page=(ROOT/PAGE).read_text('utf8')
    code=re.findall(r'^```python\n(.*?)^```$',page,re.M|re.S)[1]
    code=code.replace('answer("甲", version), answer("乙", version)','answer("乙", version), answer("甲", version)')
    code=code.replace('("甲", 17), ("乙", 17)','("乙", 17), ("甲", 17)')
    out=StringIO()
    with redirect_stdout(out):exec(compile(code,PAGE,'exec'),{})
    assert out.getvalue().splitlines()==["完成顺序 ['乙', '甲']", "收齐的结果 [('乙', 17), ('甲', 17)]",'更新后 18']
    return out.getvalue().splitlines()


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    trace=replay.SELF.with_suffix('.json')
    prior=read(trace)
    assert prior['released'] and prior['driver']==digest(replay.SELF)
    with replay.unpack() as (top,archive,sources):
        assert sources==prior['sources'] and archive==prior['archive']
        execution=read(top/replay.REF/'main/execution.json')
        assert execution['counts']==prior['counts']['main_execution']
        assert execution['counts']['rollout_responses']==192
    (scope,lengths),(_,order)=listings(PAGE,2)
    assert order['output']==["完成顺序 ['乙', '甲']", "收齐的结果 [('甲', 17), ('乙', 17)]",'更新后 18']
    cases,memory=bytes_and_positions(scope)
    save(SELF,dict(archive=archive,sources=sources,replay=digest(trace),pages={PAGE:digest(ROOT/PAGE)},
                   cases=cases,scores=schedules(),memory=memory,listings=[lengths,order],reversed=reverse_order()))
