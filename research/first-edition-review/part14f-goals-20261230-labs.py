from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/checking-model-judges.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')
bank='labs/82-task-evaluation/'
used=[bank+n for n in ['cases.jsonl','task-spec.md','outputs.jsonl','judgments.jsonl','rubric.json']]
sheet='research/first-edition-review/part14-cpu-sheet/'
used.extend([sheet+'E07.json',sheet+'grades.json'])
get=lambda f:json.loads(files[f])
lines=lambda n:[json.loads(l) for l in files[bank+n+'.jsonl'].splitlines()]
tasks={v['item_id']:v for v in lines('cases')}
rubrics={v['rubric_id']:v for v in get(bank+'rubric.json')['items']}
prompts=re.findall(r'^\x60{3}text\n(.*?)^\x60{3}$',page,re.S|re.M)
single,pair=[json.loads(s) for s in re.findall(r'^\x60{3}json\n(.*?)^\x60{3}$',page,re.S|re.M)]
assert len(prompts)==3 and prompts[1].startswith('你负责') and prompts[2].startswith('你负责')
items={'E07':{k:v for k,v in single.items() if k!='candidate_answer'}}
assert items['E07']['original_messages']==tasks['E07']['messages']
assert [v['text'] for v in single['criteria']]==[v['text'] for v in rubrics['E07']['criteria']]
for key in ('Q05','E11'):
    t,r=tasks[key],rubrics[key]
    items[key]=dict(item_id=key,rubric_version='rubric-v1',original_messages=t['messages'],materials=t['materials'],
                    conditions={k:t['conditions'][k] for k in ('allowed_knowledge','tools','conversation','output_constraints')},
                    criteria=r['criteria'],substantive_error_examples=r['reject_examples'])
answers={}
for x in lines('outputs'):
    label='O'+x['attempt_id'][-2:]
    answers[label]=dict(item=x['item_id'],origin=x['attempt_id'],text=x['output_text'])
new_text=dict(re.findall(r'^\*\*(O0[5-8])，[^\n]+\n\n> ([^\n]+)$',page,re.M))
for label,key in zip(['O05','O06','O07','O08'],['Q05','E11','E07','E07']):
    answers[label]=dict(item=key,origin='chapter-1406',text=new_text[label])
assert single['candidate_answer']==answers['O02']['text']
assert pair==dict(mode='pair_content_v1',candidates=[dict(label=k,text=answers[v]['text']) for k,v in zip('AB',['O01','O02'])])
source=dict(single=prompts[1].strip(),pair=prompts[2].strip(),items=items,answers=answers)
from itertools import product
from fractions import Fraction
import subprocess
plan_source=ROOT/'docs/.vitepress/theme/utils/judge-plan-source.json'
assert read(plan_source)==source
assert items['E11']['materials'][0]['content'] in items['E11']['original_messages'][1]['content']
assert all(x['original_messages']==tasks[k]['messages'] for k,x in items.items())
prior={(v['item_id'],v['attempt_id']):v for v in lines('judgments')}
assert [prior[(v['item'],v['origin'])]['review_state'] for v in list(answers.values())[:4]]==['pass','fail','fail','pass']
example=get(sheet+'E07.json')
grade,=[g for g in get(sheet+'grades.json')['rows'] if g['item_id']=='E07']
answer=json.loads(example['body'])['choices'][0]['message']['content']
assert sha(answer.encode())==grade['answer_sha256'] and grade['criteria']==[False,True,True]
assert grade['substantive_error'] and not grade['quality_pass'] and '已经正确应用了学习率' in answer
pairs={'J01':('O01','O02'),'J02':('O05','O03'),'J03':('O04','O06'),'J04':('O07','O08')}
program="""import {makePlan} from './docs/.vitepress/theme/utils/judge-order.mjs'
import {readFileSync} from 'node:fs'
const p=makePlan(JSON.parse(readFileSync(0,'utf8')))
process.stdout.write(JSON.stringify(p,null,2)+'\\n')
"""
blob=subprocess.check_output(['node','--input-type=module','-e',program],input=plan_source.read_bytes(),cwd=ROOT)
plan=json.loads(blob)
assert plan['instructions']==dict(single=source['single'],pair=source['pair'])
assert all(plan[x] is None for x in ['judge','sampling','seed','output_limit'])
assert len(plan['slots'])==32 and len(plan['payloads'])==16
slots={v['id']:v for v in plan['slots']}
assert len(slots)==32 and plan['origins']=={k:dict(item=v['item'],origin=v['origin']) for k,v in answers.items()}
for i,v in slots.items():
    name=v['payload']
    assert i==name+'-'+str(v['repeat']) and v['repeat'] in (1,2)
    assert v['status']=='not_run' and v['raw_response'] is v['usage'] is v['parsed'] is None
    payload=plan['payloads'][name]
    assert not re.search('authored-0|quality_pass|review_state|chapter-1406',json.dumps(payload))
    if v['mode']=='single':
        assert v['mapping']=={'answer':name}
        assert payload==dict(items[answers[name]['item']],candidate_answer=answers[name]['text'])
    else:
        label,order=name.split('-')
        a,b=pairs[label]
        assert order in ['AB','BA'] and v['mode']=='pair'
        assert v['mapping']==dict(zip(order,[a,b])) and answers[a]['item']==answers[b]['item']
        assert payload==dict(items[answers[a]['item']],mode='pair_content_v1',
                             candidates=[dict(label=side,text=answers[v['mapping'][side]]['text']) for side in 'AB'])
assert plan['payloads']['O02']==single
assert plan['payloads']['J01-AB']==dict(items['E07'],**pair)
order_groups=[(key+'-AB-'+rep,key+'-BA-'+rep) for key in pairs for rep in '12']
repeat_groups=[(k+'-1',k+'-2') for k in plan['payloads']]
assert len(order_groups)==8 and len(repeat_groups)==16
assert all(x in slots and y in slots for x,y in order_groups+repeat_groups)
assert sum('J01-BA-1' in t for t in order_groups+repeat_groups)==2
cases={}
for a,b in product(range(5),repeat=2):
    labels=['A','B','平局','无法判断','解析失败']
    f=slots['J01-AB-1']['mapping'].get(labels[a],labels[a])
    r=slots['J01-BA-1']['mapping'].get(labels[b],labels[b])
    complete=a<3 and b<3
    cases[f'{a}-{b}']=[labels[a],labels[b],f,r,('一致' if f==r else '分歧') if complete else '缺少完整对照',
                      ('1 / 1' if f==r else '0 / 1') if complete else '未定义']
assert sum(row[-1]=='1 / 1' for row in cases.values())==3
assert sum(row[-1]=='未定义' for row in cases.values())==16
extras=dict(plan=digest(plan_source),scores=dict(sha256=sha(blob),bytes=len(blob),slots=len(slots)),
            groups=dict(order=order_groups,repeat=repeat_groups))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
