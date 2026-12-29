from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/designing-task-evaluation.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')

import csv
from io import StringIO
from itertools import product
from collections import Counter

bank='labs/82-task-evaluation/'
old='labs/81-inference-benchmark/cases.json'
sheet='research/first-edition-review/part14-cpu-sheet/'
used=sorted(k for k in files if k.startswith((bank,sheet)) or k==old)
get=lambda k:json.loads(files[k])
rows=lambda name:[json.loads(b) for b in files[bank+name+'.jsonl'].splitlines()]
paper=rows('cases')
rules=get(bank+'rubric.json')['items']
questions=get(old)['cases']
blueprint=list(csv.DictReader(StringIO(files[bank+'blueprint.csv'].decode())))
plan=get(sheet+'plan.json')
grades=get(sheet+'grades.json')['rows']
assert len(used)==23 and len(questions)==6
assert len(set(plan['items']))==12 and [t['item_id'] for t in paper]==plan['items']
assert plan['attempts_per_item']==1 and all(sha(files[bank+k])==v for k,v in plan['hashes'].items())
assert plan['request_defaults']==dict(model='qwen3-06b-q8',seed=42,temperature=0,max_tokens=256,n=1,stream=False)
finished=[]
passed=[]
screen=[]
tasks={}
for i,(q,r,b,g) in enumerate(zip(paper,rules,blueprint,grades,strict=True)):
    k=q['item_id']
    assert k==r['rubric_id']==b['item_id']==g['item_id'] and len(r['criteria'])==3
    assert q['task_id']==r['task_id']==b['task_id'] and q['group_id']==b['group_id']
    assert q['diagnostic_tags']==b['diagnostic_tags'].split('|')
    assert q['messages'][0]==dict(role='system',content='你是一名中文学习助手。')
    assert len(q['messages'])==2 and q['messages'][1]['role']=='user'
    user=q['messages'][1]['content']
    if i<6:
        source=questions[i]
        assert k==source['id'] and user==source['question'] and r['reject_examples']==source['reject_examples']
        assert [v['text'] for v in r['criteria']]==source['criteria']
    for card in q['materials']:
        assert card['content'] in user and card['content'] in page and card['material_id']==b['material_ids']
    tasks[k]=q['task_id']
    answer=get(sheet+k+'.json')
    assert answer['item_id']==k and answer['request']==dict(plan['request_defaults'],messages=q['messages'])
    body=json.loads(answer['body'])
    assert answer['http']==200 and 'error' not in body
    choice,=body['choices']
    text=choice['message']['content']
    assert choice['message']['role']=='assistant' and text.strip() and sha(text.encode())==g['answer_sha256']
    if choice['finish_reason']=='stop':finished.append(k)
    else:assert k=='E12' and choice['finish_reason']=='length'
    assert len(g['criteria'])==3 and g['quality_pass']==(all(g['criteria']) and not g['substantive_error'])
    if g['quality_pass']:passed.append(k)
    if sum(g['criteria'])>=2:screen.append(k)
    if k=='Q06':assert '响应内容是否完整、是否有错误信息，以及是否符合预期' in text
    if k=='E07':assert '已经正确应用了学习率 0.1' in text and '2.4' in text
assert Counter(tasks.values())==dict(T1=6,T2=3,T3=3) and paper[9]['materials']==paper[10]['materials']
assert passed==['Q05','Q06','E11'] and len(finished)==11 and screen==['Q01','Q05','Q06','E07','E11']
examples={}
for answer,judgment in zip(rows('outputs'),rows('judgments'),strict=True):
    for field in ['item_id','attempt_id','case_version','origin','output_protocol_version']:
        assert answer[field]==judgment[field]
    assert answer['origin']=='authored_example' and answer['output_text'] in page
    assert judgment['judgment_version']=='judgment-v1' and judgment['rubric_version']=='rubric-v1'
    flags=[v['passed'] for v in judgment['criterion_results']]
    assert judgment['quality_pass']==(all(flags) and not judgment['substantive_errors'])
    examples[answer['item_id']+'/'+answer['attempt_id']]=flags+[judgment['quality_pass']]
assert list(examples.values())==[[True]*4,[False,False,True,False],[True,True,True,False],[True]*4]

cases={}
for q,e in product(range(3),range(2)):
    open_ids=(['Q06'] if q==2 else [])+(['E12'] if e else [])
    known=[k for k in passed if k!='Q06' or q==0]
    possible=[]
    for pending in product([True,False],repeat=len(open_ids)):
        include=known+[k for k,v in zip(open_ids,pending) if v]
        possible.append(len(set(include)&set(finished)))
    cases[f'{q}-{e}']=dict(pending=open_ids,eligible=known,graded=12-len(open_ids),low=min(possible),high=max(possible))
assert F(2,6)/3+F(1,3)/3==F(2,9)
assert F(2,6)/3+F(1,2)/3==F(5,18)

def label(value):
    return str(float(f'{value*100:.2f}')).removesuffix('.0')+'%'

def scores(t,missing):
    weight=F(t,60)
    share=(1-weight)/2
    def score(first,second,third):return weight*F(first,6)+share*F(second+third,3)
    pairs=[(score(6,1,x),score(3,2,y)) for x,y in (product(range(4),repeat=2) if missing else [(1,2)])]
    diffs=[x-y for x,y in pairs]
    verdict='甲领先' if min(diffs)>0 else '乙领先' if max(diffs)<0 else '两者同分' if set(diffs)=={0} else '还无法排定名次'
    assert verdict==(('甲领先' if t>=35 else '还无法排定名次') if missing else ('甲领先' if t>24 else '乙领先' if t<24 else '两者同分'))
    def interval(v):return ' – '.join(map(label,sorted({float(min(v)),float(max(v))})))
    return [label(float(weight)),label(float(share)),*[interval(v) for v in zip(*pairs)],verdict]

ticks=[0,20,24,30,34,35,36,60]
checks={(t,m):scores(t,m) for t,m in product(range(61),[0,1])}
extras=dict(scores={f'{t}-{m}':v for (t,m),v in checks.items() if t in ticks},examples=examples,
            finished=finished,passed=passed,screen=screen,completeWeightCases=61,missingWeightCases=61*16)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
