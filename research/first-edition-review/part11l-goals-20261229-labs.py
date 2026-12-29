"""Pair all validation IDs, rebuild the 64 character probabilities and check the old episode summaries."""
from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
from part11_proof import ROOT,COURSE,read,digest,save,git,sha
SELF=Path(__file__).resolve()
PAGE=COURSE+'evaluating-reasoning-training.md'
TABLE=ROOT/'docs/.vitepress/theme/data/lab65-equations.json'
replay=import_module('part11-replay-65-20261229')
HW='research/manifests/leedl-hw12-20261213-replay.json'
DRIVER='research/reading/leedl-hw12-20261213-replay.py'


def episodes():
    data=git(replay.PIN,HW)
    hw=json.loads(data)
    assert sha(git(replay.PIN,DRIVER))==hw['driver'] and hw['seed']==543
    assert hw['packages']['gym']=='0.25.2'
    records=[]
    for case in hw['cases']:
        if case['cap']!=300:continue
        cols=[]
        for key in ['collected','replayed']:
            group=case[key]
            assert len(group['rows'])==5
            mean=math.fsum(r['collected'] for r in group['rows'])/5
            assert abs(mean-group['mean'])<1e-9
            cols.append(round(mean,2))
        first=case['collected']['rows'][0]
        assert first['first_done']==177 and round(first['valid_prefix_sum'],2)==272.65
        if case['mode']=='fixed':
            assert first['length']==301 and first['after_done_counts']=={'100.0':124}
            assert abs(first['collected']-first['valid_prefix_sum']-12400)<1e-9
        else:assert first['length']==177 and first['after_done']==0
        shared=sum(a['start']==b['start'] for a,b in zip(case['collected']['rows'],case['replayed']['rows'],strict=True))
        assert shared==sum(p['same_start'] for p in case['paired'])
        records.append([case['mode'],case['seed_each'],shared,*cols])
    assert records[:2]==[['fixed',False,1,10089.90,-177.52],['limit',False,5,262.36,262.36]]
    assert len(records)==4 and records[2][2]==records[3][2]==5
    return dict(pin=replay.PIN,source=sha(data),driver=hw['driver'],records=records)


def paired(main):
    result={}
    for evaluation in main['evaluations']:
        entries=evaluation['validation_equation']['records']
        assert len(entries)==16
        losses={x['id']:x for x in evaluation['validation_nll']['records'] if x['task']=='equation'}
        assert len(losses)==16 and set(losses)=={x['id'] for x in entries}
        for r in entries:
            key=r['id']
            row=result.setdefault(key,dict(id=key,prompt=r['prompt'],gold=r['gold'],chosen=r['symbols'][0],values=[]))
            assert row['prompt']==r['prompt'] and row['gold']==r['gold']
            assert r['symbols']==[row['chosen'],'<eos>'] and r['grade']['correct']==(row['chosen']==row['gold'])
            row['values'].append(losses[key]['content_nll'])
        nll=math.fsum(l['content_nll']+l['eos_nll'] for l in losses.values())/32
        assert abs(nll-evaluation['validation_nll']['summary']['equation']['mean_nll'])<1e-14
        for section,expected in [('retained_train_copy','511555'),('validation_copy','55')]:
            records=sorted(evaluation[section]['records'],key=lambda v:v['id'])
            assert ''.join(x['symbols'][0] for x in records)==expected
            assert [x['id'] for x in records]==['copy:'+str(i) for i in (range(6) if len(expected)==6 else (6,7))]
    assert [e['outer'] for e in main['evaluations']]==[0,4,8,12]
    cases=list(result.values())
    assert len(cases)==16 and sum(r['chosen']==r['gold'] for r in cases)==6
    losses=[r['values'] for r in cases]
    assert sum(v[0]>v[-1] for v in losses)==sum(v[0]<v[-1] for v in losses)==8
    assert [round(math.fsum(v[i] for v in losses)/16,3) for i in (0,3)]==[1.334,1.427]
    return cases


def exercises():
    assert [(8+F(f,10))/20 for f in [10,18]]==[F(45,100),F(49,100)]
    assert [(w*9+(1-w)*3)/10 for w in (F(1,2),F(3,4))]==[F(3,5),F(3,4)]
    assert [20-18,18-15,15-9,9]==[2,3,6,9] and F(15,20)*F(9,15)==F(9,20)
    first,second=[F(1,10)]*2,[F(1,100)]*8
    total=sum(first+second)
    assert [total/10,total/2,(sum(first)/2+sum(second)/8)/2]==[F(28,1000),F(14,100),F(55,1000)]
    assert sum(max(t) for t in product([F(55,100),F(65,100)],repeat=2))/4==F(5,8)
    assert 20*4*2==160 and F(9+5,20)-F(9+3,20)==F(1,10)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    exercises()
    trace=replay.SELF.with_suffix('.json')
    prior=read(trace)
    assert prior['driver']==digest(replay.SELF) and prior['released']
    with replay.unpack() as (top,archive,sources):
        assert archive==prior['archive'] and sources==prior['sources']
        main=read(top/replay.REF/'main/report.json')
        final=read(top/replay.REF/'checks/final-report.json')
        assert prior['matched']['main']['evaluations']==replay.key(main['evaluations'])
        assert prior['test']==replay.key(final['test']) and prior['total']==final['total_counts']
        assert len(final['test'])==1 and final['selection']['selected_outer']==0
        assert [sum(r['rewards']) for r in main['rollouts']]==[12,7,8,11,9,5,13,5,10,4,8,10]
        h=main['history'][-1]
        assert math.isclose(h['weighted_reference_kl'],h['reference_kl_token_mean']*32/48*.02,abs_tol=1e-15)
        cases=paired(main)
    if '--export' in sys.argv and not TABLE.exists():
        with TABLE.open('x',encoding='utf8',newline='\n') as out:
            out.write('[\n  '+',\n  '.join(json.dumps(c,ensure_ascii=False) for c in cases)+'\n]\n')
    assert read(TABLE)==cases
    browser=[[r['prompt'],r['gold'],r['chosen'],*[f"{math.exp(-n)*100:.2f}%" for n in r['values']]] for r in cases]
    assert browser[0][3:]==['68.07%','68.79%','75.06%','78.02%'] and browser[1][-1]=='20.73%'
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},archive=archive,sources=sources,replay=digest(trace),
                   episodes=episodes(),table=digest(TABLE),cases=browser))
