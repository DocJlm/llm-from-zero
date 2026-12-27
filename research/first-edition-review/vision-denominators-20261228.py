"""Count only published labels and turns. No inference, web services or dataset images."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from statistics import correlation
import json
import subprocess

import pyarrow.parquet as pq
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF=Path(__file__).resolve()
BASE='0f898e97d95b8bf86c5dfb1faf8493145c2bc773'
INPUTS={}
MANIFESTS={}


def record(key):
    path=ROOT/'research/manifests'/(key+'-20261114.json' if key!='pixtral' else 'pixtral-12b-primary-v1.json')
    MANIFESTS[path.name]=digest(path)
    return read(path)


def verify(path,entry):
    assert digest(path)==entry['sha256'],path.name
    INPUTS[path.relative_to(ROOT/'.references').as_posix()]=entry['sha256']
    return path


def published(key):
    doc=record(key)
    return verify(ROOT/doc['snapshot'],doc)


def prior():
    out={}
    for stem in ('pixtral','mistral-ocr','glimmer-grounding'):
        path='docs/zh-cn/papers/'+stem+'.md'
        data=subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT)
        out[path]=sha256(data).hexdigest()
    return out


def pixtral():
    r=record('pixtral')
    paths={n:verify(ROOT/r['snapshot']/n,r['source_files'][n]) for n in (
        'dataset-eval-00000-of-00001.parquet','mm_mt_bench.py','paper.pdf','rope.py','image-tokenizer.py')}
    data=pq.ParquetFile(paths['dataset-eval-00000-of-00001.parquet'])
    groups=Counter()
    interactions=[]
    for row in data.read(columns=['category','conversation']).to_pylist():
        c=row['category']
        messages=json.loads(row['conversation'])
        n=len(messages)//2
        assert [m['role'] for m in messages]==['user','assistant']*n
        assert messages[0]['content'][0]['type']=='image'
        groups[c,n]+=1
        interactions.extend((c,t) for t in range(1,n+1))
    cats=Counter(c for c,t in interactions)
    turns=Counter(t for c,t in interactions)
    assert list(turns.items())==[(1,92),(2,23),(3,5),(4,1)]
    assert cats==dict(charts=30,tables=29,pdf_pages=21,diagrams=30,misc=11)
    assert len(interactions)==121 and groups['diagrams',4]==1
    k=len(cats)+len(turns)
    matrix={c:[groups[c,i] for i in turns] for c in sorted(cats)}
    def effects(c,t):
        return F(1,len(interactions)), (F(1,cats[c])+F(1,turns[t]))/k
    # Recompute group means directly after changing one response.
    def averages(scores):
        values=[]
        for field,labels in enumerate([cats,turns]):
            for code,count in labels.items():
                values.append(F(sum(v for pair,v in zip(interactions,scores,strict=True) if pair[field]==code),count))
        return F(sum(scores),len(scores)), sum(values)/len(values)
    for i,(c,t) in enumerate(interactions):
        scores=[5]*len(interactions)
        scores[i]+=1
        assert tuple(x-5 for x in averages(scores))==effects(c,t)
    assert tuple(sum(effects(c,t)[j] for c,t in interactions) for j in (0,1))==(1,1)
    scores=[5]*121
    last=interactions.index(('diagrams',4))
    assert interactions[last-3:last]==[('diagrams',t) for t in (1,2,3)]
    scores[last]+=1
    scores[last-3]-=1
    micro,macro=averages(scores)
    assert micro==5 and macro-5==F(91,828)
    # Table 2, require both printed values and one row per model.
    pairs=[(6.05,1076),(5.45,1040),(4.79,1032),(5.46,1000),(5.93,1111),
           (4.95,992),(6.59,1104),(5.50,1071),(7.72,1208),(7.50,1189)]
    pearson=correlation(*zip(*pairs))
    assert round(pearson,3)==.939
    return dict(groups=matrix,counts=dict(cats),byTurn=list(turns.values()),checked=len(interactions),
                oneMore={c:[str(effects(c,t)[1]) if (c,t) in interactions else None for t in turns]
                         for c in matrix},shift=[str(micro-5),str(macro-5)],pairs=list(map(list,pairs)),
                pearson=round(pearson,10),sampleGradesOnly=True)


def coordinate():
    ev=record('screenspot-pro-eval')
    for x in ev['files']:
        if x['path']=='eval_screenspot_pro.py':
            verify(ROOT/ev['snapshot']/x['path'],x)
            break
    else:raise AssertionError()
    published('screenspot-pro-paper')
    published('meta-muse-glimmer-methodology')
    r=record('screenspot-pro-data')
    directory=ROOT/r['snapshot']
    names=read(verify(directory/r['image_list']['path'],r['image_list']))
    all_rows=[]
    # Table 1, v1 p. 4, columns Icons and Texts in filename order.
    printed=[(44,36),(7,27),(15,56),(23,21),(7,43),(13,51),(31,26),(19,12),(11,59),
             (19,31),(23,42),(19,74),(43,19),(25,26),(25,57),(24,28),(38,40),(32,13),
             (14,63),(41,8),(6,29),(32,48),(9,32),(22,33),(47,34),(15,69)]
    files=sorted((x for x in r['files'] if x['path'].startswith('annotations/')),key=lambda x:x['path'])
    for x,counts in zip(files,printed,strict=True):
        values=read(verify(directory/x['path'],x))
        assert Counter(v['ui_type'] for v in values)==dict(zip(['icon','text'],counts))
        all_rows.extend(values)
    paths={'images/'+v['img_filename'] for v in all_rows}
    assert len(paths)==len(all_rows)==1581 and paths<=set(names) and len(set(names))==len(names)==1585
    assert len({v['id'] for v in all_rows})==len(all_rows)
    failures=[]
    examples=[]
    outside=[]
    for v in all_rows:
        l,t,r,b=v['bbox']
        w,h=v['img_size']
        assert l<r and t<b
        if not (0<=l and r<=w and 0<=t and b<=h):
            outside.append([v['id'],v['bbox'],v['img_size']])
        for offset in [F(1,10),F(1,2)]:
            # A diagnostic constructed from the label, never a prediction.
            x,y=l+offset*(r-l),t+offset*(b-t)
            assert 0<=x<=w and 0<=y<=h and l<=x<=r and t<=y<=b
            px,py=x*1000/w,y*1000/h
            u,vv=(a+F(1,2) for a in (px,py))
            i,j=int(u),int(vv)
            xx,yy=F(i*w,1000),F(j*h,1000)
            inside=l<=xx<=r and t<=yy<=b
            assert inside==(l/w<=i/1000<=r/w and t/h<=j/1000<=b/h)
            if not inside:
                assert offset==F(1,10)
                failures.append(v['ui_type'])
                examples.append(dict(id=v['id'],size=[w,h],box=[l,t,r,b],full=[str(x),str(y)],
                                     grid=[i,j],back=[str(xx),str(yy)]))
    assert Counter(failures)==dict(icon=3,text=1)
    assert outside==[['inventor_windows_60',[135,-1,151,19],[3840,1080]]]
    return dict(rows=len(all_rows),files=len(files),unused=len(names)-len(paths),
                types=dict(Counter(v['ui_type'] for v in all_rows)),outside=outside,
                exact=2*len(all_rows),middleMisses=0,tenthMisses=examples,fromPredictions=False)


def ocr():
    source=record('mistral-ocr-api')
    for key in ['release3.html','release4.html','release3-2.webp','release3-3.webp',
                'release3-4.webp','release4-1.webp','release4-2.webp']:
        verify(ROOT/source['snapshot']/key,source['files'][key])
    # Numbers transcribed from the chart. No raw vote counts released there.
    values=[823,745,700,664,657]
    rate=F(sum(values),50)
    assert rate==F(7178,100)
    return dict(printedTenths=values,equalWeightPercent=str(rate),pooledPercent=None)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    result=dict(program=digest(SELF),baseline=BASE,pages=prior(),pixtral=pixtral(),point=coordinate(),
                ocr=ocr(),manifests=MANIFESTS,inputs=INPUTS,upstreamCodeRun=False)
    output=SELF.with_suffix('.json')
    if not output.exists():write(output,result)
    assert read(output)==result
    print(result['pixtral']['groups'],result['point']['types'],result['ocr'])
