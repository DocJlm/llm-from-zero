from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')

import csv,math
from statistics import mean,variance,quantiles
from itertools import product
from io import StringIO
from collections import Counter

bank='labs/82-task-evaluation/'
lab='labs/83-text-code-scoring/'
used=['research/reading/retention-review-fixture.json','research/retention-review-statistical-check-v2.json',
      bank+'blueprint.csv',bank+'outputs.jsonl',bank+'judgments.jsonl',lab+'fixtures.json',lab+'results/reference-v1/report.json']
a,r=[json.loads(files[k]) for k in used[:2]]
assert a['paired_tasks']==r['inputs']['paired']
metrics=r['paired_metrics']
units={}
for name,group in a['paired_tasks'].items():
    data=[]
    for pair,cell in zip([(1,1),(1,0),(0,1),(0,0)],['both_correct','before_only','after_only','both_wrong'],strict=True):
        data.extend([pair]*group[cell])
    units[name]=data
units['pooled_micro']=units['old']+units['new']
for key,data in units.items():
    x,y=zip(*data)
    item=metrics[key]
    assert len(data)==item['n']
    for name,hits in [('before_accuracy',sum(x)),('after_accuracy',sum(y)),('net_accuracy_change',sum(y)-sum(x))]:
        assert F(item[name]['fraction'])==F(hits,len(data))
    assert item['gain_count']==data.count((0,1)) and item['loss_count']==data.count((1,0))
for k in ['before_accuracy','after_accuracy','net_accuracy_change']:
    assert (F(metrics['old'][k]['fraction'])+F(metrics['new'][k]['fraction']))/2==F(metrics['macro_equal_task_weight'][k]['fraction'])
assert math.isclose((1-r['zero_error_bound']['upper_error_probability'])**20,.05)
def pair_variance(pairs):
    x,y=zip(*pairs)
    avg=lambda row:F(sum(row),len(row))
    var=lambda row:sum((t-avg(row))**2 for t in row)/(len(row)-1)
    cov=sum((u-avg(x))*(v-avg(y)) for u,v in pairs)/(len(pairs)-1)
    differences=[v-u for u,v in pairs]
    assert avg(differences)==-F(1,12)
    assert var(differences)==var(x)+var(y)-2*cov
    return str(var(differences))
spread=[pair_variance(units['old']),pair_variance([(1,1)]*7+[(1,0)]+[(0,0)]*4)]
assert spread==['59/132','1/12']
index={v['item_id']:v for v in csv.DictReader(StringIO(files[used[2]].decode()))}
assert len(index)==12 and index['E10']['material_ids']==index['E11']['material_ids']=='C01'
assert index['Q01']['group_id']==index['E07']['group_id']=='gradient-step'
def records(k):
    entries=[json.loads(row) for row in files[k].splitlines()]
    keyed={(v['item_id'],v['attempt_id']):v for v in entries}
    assert len(entries)==len(keyed)==4
    return keyed
outputs=records(used[3])
grades=records(used[4])
assert outputs.keys()==grades.keys()
assert [grades[k]['review_state'] for k in sorted(outputs,key=lambda k:k[1])]==['pass','fail','fail','pass']
assert all(outputs[k]['origin']=='authored_example' and k[0] in index for k in grades)
fixture,saved=[json.loads(files[k]) for k in used[-2:]]
for s,t in zip(fixture['text_records'],saved['text'],strict=True):
    assert s['id']==t['id'] and s['state']==t['state'] and s['raw']==t['raw']
assert saved['text'][-2]['raw']=='' and saved['text'][-1]['max_by_metric'] is None

vectors=[(1,0),(-1,),(1,1,0)]
cases={}
items=[]
groups=[]
for picks in product(range(3),repeat=3):
    batches=[vectors[i] for i in picks]
    flat=sum(batches,())
    means=[F(sum(v),len(v)) for v in batches]
    item=F(sum(flat),len(flat))
    group=mean(means)
    items.append(item)
    groups.append(group)
    key=''.join(str(i+1) for i in picks)
    cases[key]=dict(differences='、'.join('+1' if v==1 else str(v) for v in flat),count=len(flat),total=sum(flat),
                    item=str(item),means='、'.join(map(str,means)),group=str(group))
assert Counter(items)[F(1,3)]==6 and Counter(items)[-1]==1
assert sorted(items)[:2]==[-1,F(-1,4)] and sorted(items)[-2:]==[F(5,8),F(2,3)]
def ends(xs):
    result=quantiles(xs,n=40,method='inclusive')
    return [str(result[0]),str(result[-1])]
assert ends(items)==['-41/80','307/480'] and ends(groups)==['-27/40','227/360']
assert F(1,27)>F(1,40)
se2=[variance([F(v,10) for v in scores])/2 for scores in [[5,5],[0,10]]]
assert se2==[0,F(1,4)]
unknown=sorted(set(F(1+p+q,10) for p,q in product([-1,0,1],repeat=2)))
assert unknown[0]==-F(1,10) and unknown[-1]==F(3,10)
assert F(1,20)/20==F(1,400)<F(1,100)
extras=dict(spread=spread,itemR7=ends(items),groupR7=ends(groups),se2=list(map(str,se2)),missing=list(map(str,unknown)))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
