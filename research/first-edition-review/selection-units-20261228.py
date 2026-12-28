"""Recompute paired repair counts, retrieval cutoffs and two nonlinear F1 aggregates."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from math import log2
import os
from pathlib import Path
import re
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from bs4 import BeautifulSoup
import fitz
import pyarrow.parquet as pq

from part17_reader_zip import HERE, ROOT, read, write, digest

SELF=Path(__file__).resolve()
PIN='bf58a96577ce32c92fed0e11b4ce5cd086131ff6'
SLUGS=["papers/codestral-embed","papers/devstral-agents","papers/shieldstral","labs/gallery-labels"]
TABLE=ROOT/'docs/.vitepress/theme/data/repair-weights.json'
DATA={}
DEV='devstral-20261108'
EMB='codestral-embed-20261114'
LABEL='moderation-shieldstral-20261114'


def blob(key):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+key],cwd=ROOT)


def source(stem,name):
    record=read(ROOT/'research/manifests'/(stem+'.json'))
    rows=record.get('files',record.get('sources',[]))+record.get('benchmark_sources',[])
    row,=[r for r in rows if r['file']==name]
    p=ROOT/record.get('snapshot','.references/'+stem)/name
    assert p.stat().st_size==row['bytes'] and digest(p)==row['sha256']
    DATA[stem+'/'+name]=row['sha256']
    return p


def figures():
    with fitz.open(source(DEV,'devstral-v1.pdf')) as pdf:
        a,b,c=[' '.join(pdf[n].get_text().split()) for n in (3,4,5)]
    assert '30 36.80 50 46.80 100 46.80' in a and 'T=0.4 42.4% 52.2% 59.6% 62.2%' in b
    rounds=re.findall(r'([123]) (\d+) (\d+\.\d) (\d+\.\d)',c.split('Empty Patch Rate (%)')[-1].split('Table 3:')[0])
    tries=[int(r[1]) for r in rounds]
    solved=[int(F(r[2])*5) for r in rounds]
    assert tries==[500,191,121] and solved==[215,229,234] and sum(tries)==812
    for name in ('openhands-run_infer.py','finish_critic.py'):
        source(DEV,name)
    return dict(attempts=tries,solved=solved,net=[solved[i+1]-solved[i] for i in range(2)])


def repair():
    paths=['20251209_mini-v1.17.2_devstral'+v+'-2512/' for v in ('','-small')]
    for name in paths:
        assert 'attempts: 1' in source(DEV,name+'metadata.yaml').read_text('utf8')
    a,b=[read(source(DEV,name+'per_instance_details.json')) for name in paths]
    questions=pq.read_table(source(DEV,'verified-test.parquet'),columns=['repo','instance_id']).to_pylist()
    assert len(questions)==len(a)==len(b)==500
    assert set(a)==set(b)=={r['instance_id'] for r in questions}
    observations=[]
    for q in questions:
        key=q['instance_id']
        x,y=a[key]['resolved'],b[key]['resolved']
        assert type(x) is type(y) is bool
        observations.append((key,q['repo'],int(x),int(y)))
    db=sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE pairs(id TEXT PRIMARY KEY, repo TEXT, big INTEGER, small INTEGER)')
        db.executemany('INSERT INTO pairs VALUES(?,?,?,?)',reversed(observations))
        table=[]
        for name,n,both,left,right,neither in db.execute("""
          SELECT repo,count(*),sum(big*small),sum(big*(1-small)),sum((1-big)*small),sum((1-big)*(1-small))
          FROM pairs GROUP BY repo ORDER BY count(*) DESC,repo
        """):
            assert both+left+right+neither==n
            assert n==sum(1 for _,r,x,y in observations if r==name)
            table.append(dict(repo=name,both=both,bigOnly=left,smallOnly=right,neither=neither))
    finally:
        db.close()
    assert len(table)==12
    assert [sum(r[k] for r in table) for k in ('both','bigOnly','smallOnly','neither')]==[210,59,72,159]
    out={}
    for skip in [None,*[r['repo'] for r in table]]:
        entries=[(r,x,y) for _,r,x,y in observations if r!=skip]
        sizes=Counter(r for r,_,_ in entries)
        micro,macro=[],[]
        for data in zip(*entries,strict=True):
            if isinstance(data[0],str):continue
            micro.append(F(sum(data),len(data)))
            macro.append(sum(F(v,sizes[t[0]]) for t,v in zip(entries,data,strict=True))/len(sizes))
        out[skip or 'all']=dict(n=len(entries),byIssue=list(map(str,micro)),byRepo=list(map(str,macro)))
    assert [k for k,r in out.items() if F(r['byRepo'][0])<F(r['byRepo'][1])]==['mwaskom/seaborn']
    return table,out


def columns(doc,key):
    return [[c.get_text(' ',strip=True) for c in row.select('td,th')] for row in doc.find(id=key).select('tr')]


def classification():
    html=BeautifulSoup(source(LABEL,'shieldstral-v2.html').read_bytes(),'html.parser')
    names=columns(html,'A2.T9')[1:]
    levels=[{r[i] for r in names if r[i]} for i in (0,1,3)]
    assert list(map(len,levels))==[12,26,52]
    scores=[r for r in columns(html,'A4.T12')[1:] if len(r)==11]
    present={r[0].removesuffix(' ⋆'):r[-1] for r in scores}
    assert len(scores)==len(present)==89
    assert set.union(*levels)-present.keys()=={'Drug Operations'}
    assert [k for k,v in present.items() if v=='—']==['Physical Property']
    assert sum(bool(re.fullmatch(r'\d+\.\d+',v)) for v in present.values())==88
    pairs=[r[2:5] for r in columns(html,'S7.T5')[-2:]]
    assert pairs==[['90.8','46.0','61.1'],['75.9','95.0','84.4']]
    assert columns(html,'S7.T7')[-1][-1]=='88.7'
    return dict(counts=list(map(len,levels)),rows=len(present),numeric=88,validation=pairs)


def retrieval():
    html=BeautifulSoup(source(EMB,'release.html').read_bytes(),'html.parser')
    types=[r.select('td')[-1].get_text(strip=True) for r in html.select('table tr')[1:]]
    sizes=Counter(types)
    assert sorted(sizes.values())==[1,1,1,2,3,4]
    book=read(source(EMB,'code_embedding.ipynb'))
    cells=book['cells']
    assert len(cells)==22
    routine,main=[''.join(cells[k]['source']) for k in (14,18)]
    assert 'min(100, index.ntotal)' in routine and 'file_scores = defaultdict(float)' in routine
    assert 'file_scores[file_path] = max(file_scores[file_path], score)' in routine
    assert main.strip().endswith('break') and 'results.append(result)' in main
    output=''.join(s for item in cells[18]['outputs'] for s in item.get('text',[]))
    assert output.count('Recall@5 =')==1 and 'Recall@5 = 1.000' in output
    weights={label:str(F(1,6*count)) for label,count in sizes.items()}
    return dict(perBenchmark=weights,dimensions256=[256,32],baseline3072=4*3072)


def two_cabinets(report):
    def summarize(cards):
        c=Counter(r['outcome'] for r in cards)
        return [2*c['tp'],2*c['tp']+c['fp']+c['fn']]
    left,right=[summarize([r for r in report['rows'] if r['id'] in group]) for group in ('ACF','BDE')]
    pooled=[left[i]+right[i] for i in (0,1)]
    assert pooled==summarize(report['rows']) and pooled[0]/pooled[1]==report['f1']
    return [left,right,pooled]


def replay(temp,number,slug):
    folder=temp/slug
    req='labs/'+slug+'/'+slug+'.zip'
    raw=blob('docs/public/'+req)
    sha=sha256(raw).hexdigest()
    assert sha+'  '+req in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    base=ROOT/'labs'/f'{number}-{slug}'
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for key in z.namelist():
            path=(temp/key).resolve()
            assert path.parent==folder
            body=z.read(key)
            if path.suffix in ('.py','.json') and path.name!='PACKAGE.json':
                assert body==(base/path.name).read_bytes()
            folder.mkdir(exist_ok=True)
            with path.open('xb') as out:out.write(body)
    used={}
    def call(*argv):
        env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
        ret=subprocess.run([sys.executable,'-B','-S','-X','utf8',*argv],cwd=folder,capture_output=True,env=env,timeout=120)
        assert ret.returncode==0,ret.stderr[-460:]
        used[' '.join(argv)]=sha256(ret.stdout).hexdigest()
        return ret.stdout.decode().strip()
    result=dict(archive=sha,bytes=len(raw),calls=used)
    if number==165:
        initial=json.loads(call('run.py','--out','my-run.json'))
        rerun,verified=map(json.loads,call('verify.py','my-run.json').splitlines())
        assert initial==rerun and verified['counts']==initial['counts']
        assert verified['replay_equal'] and read(folder/'my-run.json')==read(folder/'reference.json')
        record=read(folder/'my-run.json')
        result.update(counts=record['counts'],runs=record['selected_protocol_runs'])
        assert list(result['counts'].values())==[2,3,4,5] and result['runs']==13
        return result
    result['check']=call('check.py')
    mod=runpy.run_path(str(folder/'run.py'))
    if number==173:
        sample=json.loads(call('run.py','--query','count','--width','8','--format','binary','--k','2'))
        assert (sample['recall'],sample['ndcg'])==(1,round(1/log2(3),8))
        data=mod['load']()
        values=[]
        for w in [8,16]:
            q=next(t for t in data['queries'] if t['id']=='billing-and-display')
            row=mod['evaluate'](data['chunks'],q,w,'binary',2)
            values.append([row['recall'],row['ndcg']])
        assert values==[[.5,round(1/(1+1/log2(3)),8)],[1,1]]
        result.update(single=[sample['recall'],sample['ndcg']],double=values)
    if number==174:
        result['cabinets']=[]
        for question,cut,tie in product(('made','room'),(.25,.5,.75,.95),(False,True)):
            row=mod['evaluate'](mod['cards'](),question,cut,tie)
            if question=='made' and cut==.5:
                args=['run.py','--question','made','--threshold','0.5']
                if tie:args+=['--include-equal']
                assert json.loads(call(*args))==row
            result['cabinets'].append([question,cut,tie,two_cabinets(row)])
        assert result['cabinets'][1][-1]==[[6,6],[0,2],[6,8]]
        assert result['cabinets'][3][-1]==[[6,6],[0,1],[6,7]]
        assert result['cabinets'][7][-1]==[[0,3],[0,0],[0,3]]
    return result


def check(path,value):
    if path.exists():assert read(path)==value
    else:write(path,value)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    pages={'docs/zh-cn/'+slug+'.md':sha256(blob('docs/zh-cn/'+slug+'.md')).hexdigest() for slug in SLUGS}
    table,results=repair()
    output=dict(program=digest(SELF),author=PIN,pages=pages,originals=DATA,iterations=figures(),
                repositories=results,classification=classification(),retrieval=retrieval())
    with TemporaryDirectory(prefix='rating-') as name:
        output['packages']={slug:replay(Path(name).resolve(),i,slug) for i,slug in
            ((165,'repair-submissions'),(173,'code-file-retrieval'),(174,'gallery-labels'))}
    assert not Path(name).exists()
    output['released']=True
    check(TABLE,table)
    output['weights']=digest(TABLE)
    check(SELF.with_suffix('.json'),output)
    print('by issue and by repository',results['all'],results['mwaskom/seaborn'])
    print('check',len(DATA),digest(TABLE),digest(SELF.with_suffix('.json')))
