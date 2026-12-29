from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/checking-answer-evidence.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')

from itertools import product,combinations
bank='labs/82-task-evaluation/'
sheet='research/first-edition-review/part14-cpu-sheet/'
used=[bank+'cases.jsonl',bank+'outputs.jsonl',bank+'judgments.jsonl',sheet+'E12.json',sheet+'grades.json']
rows=lambda k:[json.loads(b) for b in files[k].splitlines()]
questions={v['item_id']:v for v in rows(used[0])}
e10,e11,e12=[questions[key] for key in ('E10','E11','E12')]
c,=e10['materials']
assert c==e11['materials'][0] and c['material_id']=='C01' and c['material_version']=='card-v1'
assert c['content'] in page and c['content']=='这份小练习采用L(w)=(w−3)²，初值w=5，学习率0.25。没有记录批大小或数据来源。'
for q in [e10,e11]:
    assert c['content'] in q['messages'][1]['content']
assert '按一次普通梯度下降' in e10['messages'][1]['content'] and '普通梯度下降' not in c['content']
match=lambda v:v['item_id']=='E11' and v['attempt_id']=='authored-04'
o,=[v for v in rows(used[1]) if match(v)]
j,=[v for v in rows(used[2]) if match(v)]
assert o['origin']==j['origin']=='authored_example' and j['quality_pass'] is True
grad=2*(5-3)
delta=-F('0.25')*grad
assert grad==4 and delta==-1 and 5+delta==4
sentences=dict(re.findall(r'^\| (S[123]) \| (.*?) \|$',page,re.M))
spans=re.findall(r'^\| (C[1-6]) \| (S[123])：“([^”]+)” \|',page,re.M)
assert len(sentences)==3 and [x[0] for x in spans]==['C'+str(i) for i in range(1,7)]
assert [s for s,v in sentences.items() if '[C01]' in v]==['S2','S3']
for k,line,text in spans:assert sentences[line].count(text)==1
assert len(re.findall(r'^\| R[1-6] \|',page,re.M))==6
assert 'original_span: '+spans[3][2] in page and 'support_type: derived' in page
assert all(k in page for k in ['hypothetical-c01-v1','revised-c01-v1','not_established','not_checkable','pending','contradicted'])
card=e12['materials'][0]
assert card['material_id']=='C02' and '2个协议完成' in card['content'] and '没有设备采样记录' in card['content']
answer=json.loads(files[used[3]])
assert answer['request']['messages']==e12['messages']
choice,=json.loads(answer['body'])['choices']
body=choice['message']['content']
assert choice['finish_reason']=='length' and '3个有效答案' in body and '没有设备采样记录' in body
g,=[v for v in json.loads(files[used[4]])['rows'] if v['item_id']=='E12']
assert sha(body.encode())==g['answer_sha256'] and g['criteria']==[False,True,False]
assert g['substantive_error'] and not g['quality_pass']
assert {1+u for u in (0,1)}=={1,2}

cases={}
kinds=['直接记录']*2+['推导支持']*2+['尚未建立']*2
for i in range(64):
    mask=i^(i>>1)
    flags=[bool(mask&(1<<j)) for j in range(6)]
    done=sum(flags)
    supported=sum(flags[:4])
    bounds=[supported+sum(xs) for xs in product([0,1],repeat=6-done)]
    cases['c'+str(mask)]=dict(flags=flags,labels=[label if t else '待核' for t,label in zip(flags,kinds)],
                              checked=done,insufficient=done-supported,low=min(bounds),high=max(bounds))
assert len(cases)==64 and cases['c31']['low']==4 and cases['c55']['low']==3
assert cases['c63']['high']==cases['c63']['low']==4 and cases['c0']['checked']==0
parts={'A':{1},'B':{2},'D':{1,2}}
whole=lambda subset:set().union(*(parts[k] for k in subset))=={1,2}
contribution={}
for size in [1,2,3]:
    for selected in combinations(parts,size):
        contribution[''.join(selected)]=[k for k in selected if whole(selected) and
                                         (whole([k]) or not whole(set(selected)-{k}))]
assert contribution['AB']==['A','B'] and contribution['ABD']==['D']
extras=dict(spans=spans,card=c,answer=sha(body.encode()),contribution=contribution)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
