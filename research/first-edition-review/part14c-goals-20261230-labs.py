from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/14-evaluation-reliability/scoring-text-and-code.md'
reader=import_module('part14-reader-replay-20261230')
if not __debug__:raise ValueError('Enable assertions')
archive,files=reader.bundle()
page=(ROOT/PAGE).read_text('utf8')

from itertools import combinations,permutations
from math import comb
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
import sys

folder='labs/83-text-code-scoring/'
used=sorted(k for k in files if k.startswith(folder))
assert len(used)==6
saved=json.loads(files[folder+'results/reference-v1/report.json'])
fixture=json.loads(files[folder+'fixtures.json'])
sweep=HERE/'part14-filter-20261230.py'
full=read(sweep.with_suffix('.json'))
assert full['driver']==digest(sweep) and full['source']==sha(files[folder+'scoring.py'])
assert full['released'] and full['archive']==archive
assert full['ids']==fixture['code_task']['implementation_ids']
cases={str(i):row for i,row in enumerate(full['counts'])}
assert len(cases)==9 and full['totals']==[6725601,6725601,2015539,345751]
for n in range(9):
    good=sum(comb(n,k)*comb(4,k)*3**(n-k) for k in range(min(n,4)+1))
    assert cases[str(n)]==[7**n]*2+[6**n,good]
assert full['first']['positive_only_bug']['values']==[0]
assert full['first']['sorted_unique_bug']['values']==[0,0]
with TemporaryDirectory(prefix='reader-code-') as tmp:
    top=Path(tmp)
    for k in used:
        p=top/k
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(files[k])
    sys.path.insert(0,str(top/folder))
    import scoring
    assert Path(scoring.__file__)==top/folder/'scoring.py'
    assert [fn([0,0]) for fn in scoring.FUNCTIONS.values()]==[[0,0],[0,0],[],[0]]
    new=top/folder/'results/my-run/report.json'
    run(top,folder+'run_lab.py','--out',str(new.relative_to(top)))
    report=read(new)
    def clean(obj):return {k:v for k,v in obj.items() if k not in ['created_utc','python']}
    assert clean(saved)==clean(report)
assert not top.exists()
blocks=re.findall(r'^\x60{3}python\n(.*?)^\x60{3}$',page,re.M|re.S)
assert len(blocks)==6
env=dict(prediction=' 北京 ',reference='北京')
assert not eval(blocks[0],env) and eval(blocks[1],env)
with redirect_stdout(StringIO()) as out:exec(blocks[2],env)
assert out.getvalue().strip()=='2/3 1 4/5'
for src in blocks[4:]:exec(src,env)
for name,fn in scoring.FUNCTIONS.items():
    for v in fixture['code_task']['tests']:
        a=list(v['input'])
        b=list(a)
        assert env[name](a)==fn(b) and a==b==v['input']


def sequences(tokens):
    return {tuple(tokens[i] for i in idx) for n in range(len(tokens)+1) for idx in combinations(range(len(tokens)),n)}


def fraction(obj):
    value=F(obj['numerator'],obj['denominator'])
    assert float(value)==obj['value']
    return value


cells=0
metrics={}
for text in saved['text']:
    key=text['id']
    if key=='T08':
        assert text['state']=='missing' and text['per_reference'] is None and text['max_by_metric'] is None
        continue
    assert text['state']=='completed'
    pred=text['tokens']
    checked=[]
    for row in text['per_reference']:
        ref=row['tokens']
        overlap,lcs=row['overlap'],row['lcs_beta1']
        assert overlap['matched']==sum((Counter(pred)&Counter(ref)).values())
        env.update(predicted=pred,reference=ref)
        exec(blocks[3],env)
        assert env['table']==lcs['table']
        for i,values in enumerate(env['table']):
            for j,value in enumerate(values):
                assert value==max(map(len,sequences(pred[:i]) & sequences(ref[:j])))
                cells+=1
        pairs=lcs['pairs']
        assert len(pairs)==lcs['length']==lcs['table'][-1][-1]
        for name,arr in [('prediction_index',pred),('reference_index',ref)]:
            ids=[pair[name] for pair in pairs]
            assert ids==sorted(set(ids)) and [arr[i] for i in ids]==[pair['token'] for pair in pairs]
        for info,m in [(overlap,overlap['matched']),(lcs,lcs['length'])]:
            assert fraction(info['precision'])==(F(m,len(pred)) if pred else 0)
            assert fraction(info['recall'])==F(m,len(ref)) and fraction(info['f1'])==F(2*m,len(pred)+len(ref))
        checked.append(dict(raw_exact=int(row['raw_exact']),normalized_exact=int(row['normalized_exact']),
                            overlap_f1=fraction(overlap['f1']),lcs_beta1_f1=fraction(lcs['f1'])))
    metrics[key]={}
    for name,hit in text['max_by_metric'].items():
        i=max(range(len(checked)),key=lambda i:checked[i][name])
        assert hit['reference_id']==text['per_reference'][i]['reference_id']
        assert fraction(hit['score'])==checked[i][name]
        metrics[key][name]=str(checked[i][name])
assert metrics['T03']['overlap_f1']=='4/5' and metrics['T04']['lcs_beta1_f1']=='1/2'
assert metrics['T07']['overlap_f1']=='0' and metrics['T06']['raw_exact']=='1'
assert [(v['prediction_index'],v['reference_index']) for v in saved['text'][3]['per_reference'][0]['lcs_beta1']['pairs']]==[(0,0),(1,3)]
trials=[t for g in saved['code'] for fn in g['implementations'] for t in fn['tests']]
assert len(trials)==20 and all(len(t['checks'])==5 for t in trials)
assert [[fn['passed_all'] for fn in g['implementations']] for g in saved['code']]==[[True]*4,[True,True,False,False]]
pairs=list(combinations(range(1,5),2))
assert [p for p in pairs if set(p).isdisjoint({1,3})]==[(2,4)] and len(pairs)==6
assert F(2,2+18)==F(1,10)

ner=ROOT/'research/reading/base-ner-spans-20261212.json'
dev=read(ner)['counts']['dev']['counts']
assert read(ner)['script']==digest(ner.with_suffix('.py'))
assert [dev[k] for k in ['rows','annotations','nonoverlap_max','forward_decoded','reversed_decoded']]==[5000,26081,22620,22393,21555]
assert dev['annotations']-dev['nonoverlap_max']==3461 and dev['nonoverlap_max']-dev['forward_decoded']==227
names=['蓝桥（地名）','蓝桥书店（店名）','书店（类别）']
spans=[{1,2},{1,2,3,4},{3,4}]
scores={}
for count in (2,3):
    for i,order in enumerate(permutations(range(count))):
        visible=[v for j,v in enumerate(order) if all(spans[v].isdisjoint(spans[u]) for u in order[j+1:])]
        found='、'.join(names[v] for v in sorted(visible))
        lost='、'.join(names[v] for v in order if v not in visible)
        scores[f'{count}-{i}']=[found,lost,f'F1 = {2*len(visible)}/{len(visible)+count}']
extras=dict(scores=scores,metrics=metrics,cells=cells,blocks=list(map(lambda t:sha(t.encode()),blocks)),
            trials=len(trials),sweep=digest(sweep.with_suffix('.json')),spans=digest(ner))
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,
               sources={k:sha(files[k]) for k in used},cases=cases,**extras))
