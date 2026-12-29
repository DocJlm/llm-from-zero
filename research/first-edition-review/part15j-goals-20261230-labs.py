from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='184a5fddfa05e83185214f1c017cc55a3268e56d'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/91-grounded-answers/',NAME+'/labs/92-rag-evaluation/'))}
sources={k:sha(b) for k,b in files.items()}

cpu_path=HERE/'part15-evidence-replay-20261230.json'
cpu=read(cpu_path)
assert cpu['driver']==digest(cpu_path.with_suffix('.py')) and cpu['archive']==archive
assert cpu['temporary_released'] and cpu['pin']==PIN
def content(path):return files[path].decode('utf8')
def get(k):return json.loads(content(r+k+'.json'))
reviews=json.loads(content('labs/92-rag-evaluation/manual-reviews.json'))['reviews']
base='labs/92-rag-evaluation/'
r=base+'results/reference-v1/'
report=get('report')
assert cpu['evaluation']['reference']==sources[r+'report.json']
labels=json.loads(content(base+'qrels.json'))['labels']
def project(report,labels):
    result={}
    for case,label in zip(report['case_results'],labels,strict=True):
        cid=case['case_id']
        assert label['case_id']==cid and label['evaluation_id']==case['evaluation_id']
        target=[a['record_id'] for a in label['items'] if a['grade']] if cid!='C07' else None
        stages=case['ordered_stages']
        order={key:rows[-1]['ranking_prefix'] for key,rows in (stages or {}).items()}
        groups={k:v['ids'] if v else None for k,v in case['set_stages'].items()}
        answers={v['response_id']:[v['protocol_status'],v['semantic_acceptance']] for v in report['responses'] if v['case_id']==cid}
        result[cid]=dict(query=label['query'].strip(),actor=label['actor_id'],target=target,order=order,
            groups=groups,packet=case['packet_status'],answers=answers,macro=cid in report['aggregation']['eligible'])
    return result

data=project(report,labels)
assert data==read(ROOT/'docs/.vitepress/theme/data/retrieval-audit.json')
import math,contextlib,io,os
from statistics import mean
hands=json.loads(content(base+'metric-cases.json'))['cases']
def ratio(n,d):return str(F(n,d)) if d else None
def ordered(order,grade,row,threshold=1):
    k=row['k']
    ids=order[:k]
    assert ids==row['ranking_prefix'] and len(ids)==row['returned'] and k-len(ids)==row['missing_tail']
    relevant={v for v,g in grade.items() if g>=threshold}
    hits=[i+1 for i,v in enumerate(ids) if v in relevant]
    assert len(hits)==row['hits'] and set(row['relevant_ids'])==relevant and row['relevant_total']==len(relevant)
    metrics=dict(precision=ratio(len(hits),k),recall=ratio(len(hits),len(relevant)),rr=ratio(1,hits[0]) if hits else '0')
    for key,val in metrics.items():assert row[key]['fraction']==val,(row[key],val)
    for gain,info in row['gain_results'].items():
        gains={v:2**g-1 if gain=='exp2_minus_one' else g for v,g in grade.items()}
        def dcg(values):return sum(g/math.log2(i+2) for i,g in enumerate(values[:k]))
        num=dcg([gains[v] for v in ids])
        den=dcg(sorted(gains.values(),reverse=True))
        assert math.isclose(num,info['dcg']) and math.isclose(den,info['idcg'])
        if den:assert math.isclose(num/den,info['ndcg'],abs_tol=1e-12)
        else:assert info['ndcg'] is None and info['null_reason']=='zero_ideal_gain'
    return dict(ids=ids,**metrics)

cases={}
verified=0
for case,label in zip(report['case_results'],labels,strict=True):
    cid=case['case_id']
    src=data[cid]
    grades={a['record_id']:a['grade'] for a in label['items']}
    if cid=='C07':assert set(grades.values())=={None}
    for key,stage in case['set_stages'].items():
        if stage is None:continue
        values=stage['ids']
        hits=set(values)&set(src['target'])
        assert set(stage['support_ids'])==hits and stage['ranking_metrics'] is None
        assert stage['support_recall']['fraction']==ratio(len(hits),len(src['target']))
    if not src['order']:
        cases[cid+'/0']={}
        continue
    for i,k in enumerate([1,3,6]):
        shown={}
        for stage,order in src['order'].items():
            row=case['ordered_stages'][stage][i]
            assert row['k']==k
            shown[stage]=ordered(order,grades,row)
            verified+=1
        cases[cid+'/'+str(k)]=shown
assert verified==150 and len(cases)==33
agg=report['aggregation']
assert agg['eligible']==['C01','C02','C03'] and agg['exclusions']=={'C04':'zero_relevant_items'}
for stage,group in agg['stages'].items():
    for i,obj in enumerate(group):
        selected=[v['ordered_stages'][stage][i] for v in report['case_results'] if v['case_id'] in agg['eligible']]
        assert len(selected)==obj['eligible_count']==3
        for key in ('precision','recall','rr'):
            assert str(mean(F(a[key]['fraction']) for a in selected))==obj['macro_'+key]['fraction']
        assert obj['micro_recall']['fraction']==ratio(sum(a['hits'] for a in selected),sum(a['relevant_total'] for a in selected))
        for gain,num in obj['macro_ndcg'].items():
            assert math.isclose(mean(a['gain_results'][gain]['ndcg'] for a in selected),num)
math_rows=0
for obj,src in zip(report['math_cases'],hands,strict=True):
    assert obj['case_id']==src['case_id']
    for row in obj['results'] or []:
        ordered(src['ranking'],src['grades'],row,src.get('binary_relevance_threshold',1))
        math_rows+=1
assert math_rows==17
assert [v['status'] for v in report['math_cases'][4:7]]==['unjudged_labels','duplicate_id_rejected','unknown_id_rejected']
assert report['math_policy_variants'][0]['results'][0]['recall']['fraction']=='1'
assert report['math_policy_variants'][1]['results'][0]['recall']['fraction']=='1/2'

responses=report['responses']
for resp in responses:
    fid=resp['response_id']
    rev=next(a for a in reviews if a['response_id']==fid)
    assert rev['case_id']==resp['case_id'] and rev['review_status']==resp['review_status']
    if rev['review_status']!='reviewed':
        assert resp['semantic_acceptance'] is None
        continue
    ok=rev['task']['appropriately_addressed'] and not rev['task']['overrefusal']
    for key in ('provided_context','cited_evidence'):
        flags=[c[key+'_support'] for c in rev['claims']]
        assert resp['claim_metrics'][key]['fraction']==ratio(sum(flags),len(flags))
        ok=ok and all(flags)
    assert ok==resp['semantic_acceptance']
assert len(responses)==20 and sum(r['semantic_acceptance'] is True for r in responses)==7
assert len(report['invalid_inputs'])==24 and all(i['passed'] and i['expected']==i['actual'] for i in report['invalid_inputs'])
controls=report['controls']
assert len(controls)==len({c['control_id'] for c in controls})==24
for ctrl in controls:
    cid,kind=ctrl['control_id'].split('-',1)
    assert ctrl['status']=='design_validated_not_generated' and ctrl['token_count'] is None
    ids=ctrl['record_ids']
    if kind=='no_context':assert not ids
    if kind=='baseline':assert ids==data[cid]['groups']['packet_registry']
    if kind=='remove_support':assert set(ids).isdisjoint(data[cid]['target'])
    if kind=='oracle_author_selected':assert set(ids).issubset(data[cid]['target'])

scores=dict(rows=data,pairs={},slots={},means={},steps={},boards={})
for k,m,n in ((1,69,71),(3,76,86),(5,84,89),(10,91,93)):
    assert all(str(v) in page for v in (m,n))
    lo=max(0,m+n-110)
    for shared in (lo,lo+1,min(m,n)):
        vector=[shared,m-shared,n-shared,110-m-n+shared]
        assert sum(vector)==110 and min(vector)>=0
        scores['pairs'][f'{k}/{shared}']=vector
for third in ('D','B'):
    scores['slots'][third]=['2/3','1/2','2/2' if third=='B' else '1/2']
reference=read(ROOT/'docs/.vitepress/theme/data/recall-denominator.json')
assert reference['source']==sources[base+'metric-cases.json'] and reference['zip']==archive['sha256']
for row,h in zip(reference['rows'],hands[:4],strict=True):
    scores3=next(r for c in report['math_cases'] if c['case_id']==h['case_id'] for r in c['results'] if r['k']==3)
    assert row['text']==scores3['recall']['fraction'] and row['hits']==scores3['hits'] and row['total']==scores3['relevant_total']
for mask in (15,12,4,0):
    for policy in ('defined','truth','zero','text'):
        items=[]
        for i,row in enumerate(reference['rows']):
            if not (mask & (1<<i)):continue
            if policy=='truth' and not row['score']:continue
            if policy!='zero' and row['text'] is None:continue
            items.append(F(row['text'] or 0))
        scores['means'][f'{mask}/{policy}']=str(mean(items)) if items else '无定义'
for pos in range(1,5):
    order=list('BAC')
    order.insert(pos-1,'D')
    for k in range(1,5):
        hits=[i+1 for i,v in enumerate(order[:k]) if v!='D']
        ap=sum((F(j+1,v) for j,v in enumerate(hits)),F(0))/3
        scores['steps'][f'{pos}/{k}']=[str(ap),str((ap+1)/2),str(F(len(hits),k)),str(F(1,hits[0])) if hits else '0']
for rule,gains in enumerate(([3,2,1,0],[7,3,1,0],[1,1,1,0])):
    for k in range(1,5):
        def score(order):
            return sum(gains['ABCD'.index(c)]/math.log2(i+2) for i,c in enumerate(order[:k]))
        scores['boards'][f'{rule}/{k}']=[format(score(s)/score('ABCD'),'.4f') for s in ('CDAB','DACB')]
snippets=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
snippet,=re.findall(r'^~~~python\n(.+?)\n~~~',page,re.S|re.M)
assert len(snippets)==2 and snippet.count('if value is not None:')==1
snippets.extend([snippet]+[snippet.replace('if value is not None:',f'if {key}:') for key in ('value','text')])
with TemporaryDirectory(dir=ROOT,prefix='metrics-') as folder:
    top=Path(folder)
    path=top/r/'report.json'
    path.parent.mkdir(parents=True)
    path.write_bytes(files[r+'report.json'])
    outputs=[subprocess.check_output([sys.executable,'-B','-X','utf8','-c',src],cwd=top,encoding='utf8').splitlines() for src in snippets]
assert not top.exists()
assert outputs[2][-3:]==['H03 None None',"H04 0.0 '0'",'3 5/9']
assert outputs[3][-1]=='2 5/6' and outputs[4]==outputs[2]
assert outputs[1]==["['T05', 'T06', 'T03']",'1/3','1/2','1']
for n,pair in enumerate(outputs[0]):
    assert [f'{float(v):.4f}' for v in pair.split()]==scores['boards'][f'{n}/3']
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(cpu_path),scores=scores,ordered=verified,
            math_rows=math_rows,aggregate=agg['stages']['final'][1],responses=report['response_counts'],
            controls=len(controls),invalid=len(report['invalid_inputs']),outputs=outputs)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
