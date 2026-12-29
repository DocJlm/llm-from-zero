"""Replay the numeric contract, extend its boundaries and count draws by subset."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from math import factorial,prod
import json
from part11_proof import ROOT,COURSE,digest,listings,save,git,sha
from part11_evidence import record

SELF=Path(__file__).resolve()
PAGE=COURSE+'answer-verifiers.md'
LAB='labs/63-answer-verifiers/'


def draws():
    out=[]
    for n in range(1,5):
        unit=factorial(n)*factorial(4-n)
        for score in (3,2,1):
            seen=won=empty=0
            for subset in combinations('ABCD',n):
                if 'A' in subset:
                    seen+=unit
                    if 'B' not in subset or score<2:won+=unit
                    elif score==2:won+=unit//2
                elif 'B' not in subset:empty+=unit
            out.append([n,score,seen,won,seen-won,empty])
    assert [r[3] for r in out if r[1]==3]==[6,8,6,0]
    return out


def checker(info,report):
    def pinned(name):
        data=git(info['pin'],LAB+name)
        assert sha(data)==info['sources'][LAB+name]
        return data
    scope={}
    exec(compile(pinned('checker.py'),LAB+'checker.py','exec'),scope)
    fixture=json.loads(pinned('fixtures.json'))
    tasks={t['id']:t for t in fixture['tasks']}
    def grade(text,task='sum'):
        return scope['grade'](tasks[task],text,fixture['contract'])
    states={}
    for item,saved in zip(fixture['cases'],report['results']['cases'],strict=True):
        text=scope['case_text'](item)
        r=grade(text,item['task'])
        assert r==saved['result'] and r['status']==item['expected']
        assert saved['id']==item['id'] and text==saved['text']
        assert F(r['reward']['total'])==int(r['correct'])+F(int(r['format_ok']),10)
        if r['format_ok']:
            task=tasks[item['task']]
            gap=abs(F(task['gold'])-F(r['value'])*F(task['units'][r['unit']]))
            assert F(r['absolute_error'])==gap and (gap<=F(r['threshold']))==r['correct']
        states[item['id']]=r['status']
    assert len(states)==36 and Counter(states.values())==dict(correct=17,incorrect=5,invalid_number=7,
        format_error=2,ambiguous=2,unit_mismatch=2,too_long=1)
    extra=[('sum','答案：'+'0'*23+'4','correct'),('sum','答案：'+'0'*24+'4','invalid_number'),
           ('sum','㍿'*256+'\n答案：4','too_long'),('sum','甲'*1019+'\n答案：4','correct'),
           ('sum','甲'*1020+'\n答案：4','too_long'),('sum','答案：４\n答案:4','ambiguous'),
           ('sum','答案：4'+'米'*8,'unit_mismatch'),('sum','答案：4'+'米'*9,'invalid_number'),
           ('sum','答案：.5','invalid_number'),('sum','答案：4/0','invalid_number'),
           ('sum','','format_error'),('measurement','答案：1002.1 厘米','incorrect'),
           ('measurement','答案：10.02元','unit_mismatch'),('measurement','答案：998cm','correct')]
    for task,text,status in extra:assert grade(text,task)['status']==status
    assert grade(extra[2][1])['stage']=='normalized_length'
    try:grade(None)
    except TypeError:pass
    else:raise AssertionError('Missing result silently graded')
    table=json.loads((ROOT/'docs/.vitepress/theme/data/fraction-rewards.json').read_bytes())
    trace=json.loads((ROOT/'research/manifests/self-qwen3-checks-20261214.json').read_bytes())
    rows=[r for r in trace['evidence']['rewards']['illustrative_sums'] if r['gold']=='4']
    assert len(table)==len(rows)==8
    for t,s in zip(table,rows,strict=True):
        r=grade('答案：'+t['field'])
        assert t['state']==r['status'] and t['value']==r.get('value')
        assert t['lab']==[float(F(r['reward'][k])) for k in ('format','correctness','total')]
        assert [t['field'],t['first'],t['parts'],t['sum']]==[s[k] for k in ('field','numeric_capture','parts','sum')]
    return dict(statuses=states,extraCases=len(extra),missing='TypeError',fractions=table)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,rep=record(63)
    (scope,listing),=listings(PAGE,1)
    assert listing['output']==['501/50 1/50 1/50 correct']
    a,b=[F(9,10)]*3,[F(99,100),F(3,4)]
    assert prod(a)==F(729,1000)<prod(b)==F(297,400) and min(a)>min(b)
    save(SELF,dict(**info,pages={PAGE:digest(ROOT/PAGE)},listings=[listing],cases=draws(),
                   prm=[str(prod(a)),str(prod(b))],**checker(info,rep)))
