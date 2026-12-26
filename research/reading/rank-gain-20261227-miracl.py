from pathlib import Path
from urllib.request import urlopen
from hashlib import sha1,sha256
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json,time,re
from decimal import Decimal
REV='5be20db9509754dadad47689368639fcec739c00'
HOME='https://huggingface.co/'
def remote(url,limit=5000000):
    for attempt in range(3):
        try:
            with urlopen(url,timeout=23) as r:
                assert r.status==200
                raw=r.read(limit+1)
                assert 0<len(raw)<=limit
                return raw
        except OSError as e:
            if getattr(e,'code',None) in (401,403,429) or attempt==2:raise
            time.sleep(attempt+1)


def items():
    tree=json.loads(remote(HOME+'api/datasets/miracl/miracl/revision/'+REV+'?blobs=true'))
    assert tree['sha']==REV
    return {f['rfilename']:f for f in tree['siblings']}


def fetch(meta):
    path=meta['rfilename']
    assert meta['size']<=5_000_000
    data=remote(HOME+'datasets/miracl/miracl/resolve/'+REV+'/'+path,meta['size'])
    assert len(data)==meta['size']
    if 'lfs' in meta:
        assert sha256(data).hexdigest()==meta['lfs']['sha256']
    else:
        assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==meta['blobId']
    return data


SELF=Path(__file__).resolve()
PAPER=SELF.parents[1]/'bge-m3-v1/paper.json'


def inspect():
    catalog=items()
    meta=catalog['README.md']
    card=fetch(meta)
    lines=card.decode('utf8').split('## Dataset Statistics',1)[1]
    published={}
    for line in lines.splitlines():
        cells=[x.strip().replace(',','') for x in line.strip('| ').split('|')]
        if len(cells)==5 and re.fullmatch('[a-z]{2}',cells[0]) and all(c.isdigit() for c in cells[-2:]):
            assert cells[0] not in published
            published[cells[0]]=[int(c) for c in cells[-2:]]
    paper=json.loads(PAPER.read_bytes())
    languages=list(paper['rows'][0]['scores'])
    assert len(languages)==len(set(languages))==18 and len(paper['rows'])==5
    selected={k:v for k,v in catalog.items() if k.endswith('-dev.tsv')}
    assert len(selected)==36
    def one(lang):
        checks={}
        for kind in ['qrels','topics']:
            path=f'miracl-v1.0-{lang}/{kind}/{kind}.miracl-v1.0-{lang}-dev.tsv'
            r=selected[path]
            data=fetch(r)
            checks[kind]=dict(path=path,blob=r['blobId'],sha256=sha256(data).hexdigest(),bytes=len(data))
            records=data.decode('utf8').splitlines()
            if kind=='topics':
                topics=[x.partition('\t')[0] for x in records]
                assert all(x.partition('\t')[2].strip() for x in records)
                continue
            marks=Counter()
            labelled=set()
            hit=Counter()
            pairs=set()
            repeats=0
            for line in records:
                q,field,d,v=line.split('\t')
                assert q and d and field=='Q0' and v in ('0','1')
                marks[int(v)]+=1
                labelled.add(q)
                if (q,d) in pairs:repeats+=1
                pairs.add((q,d))
                hit[q]+=int(v)
        n=len(topics)
        q=set(topics)
        print(lang,n,len(labelled),sum(marks.values()),marks[1],repeats,len(q-hit.keys()),flush=True)
        return lang,dict(files=checks,topics=n,unique=len(q),judged=len(labelled),rows=sum(marks.values()),
                         pairs=len(pairs),positive=marks[1],negative=marks[0],unmatchedTopics=len(q-labelled),
                         unmatchedJudgments=len(labelled-q),empty=sum(not hit[x] for x in q),
                         reported=published.get(lang))
    with ThreadPoolExecutor(max_workers=3) as pool:
        stats=dict(pool.map(one,languages))
    rows=[]
    for row in paper['rows']:
        scores={k:Decimal(v) for k,v in row['scores'].items()}
        assert set(scores)==set(languages)
        def mean(weights):
            return sum(scores[k]*w for k,w in weights.items())/sum(weights.values())
        flat=mean({k:1 for k in languages})
        assert round(float(flat),5)==row['mean_of_displayed']
        per_query=mean({k:v['unique'] for k,v in stats.items()})
        per_mark=mean({k:v['rows'] for k,v in stats.items()})
        rows.append(dict(method=row['method'],equal=str(flat),weightedByQuery=str(per_query),weightedByJudgment=str(per_mark)))
    sums={k:sum(r[k] for r in stats.values()) for k in ['topics','unique','judged','rows','pairs','positive','negative',
                  'unmatchedTopics','unmatchedJudgments','empty']}
    diffs=[k for k,v in stats.items() if v['reported']!=[v['unique'],v['rows']]]
    total=sum(f['bytes'] for d in stats.values() for f in d['files'].values())
    return dict(program=sha256(SELF.read_bytes()).hexdigest(),source=REV,readme=sha256(card).hexdigest(),
                table=sha256(PAPER.read_bytes()).hexdigest(),stats=stats,total=sums,otherThanCard=diffs,tsvBytes=total,
                methods=rows,rerunRetrieval=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    result=inspect()
    print(result['total'],result['otherThanCard'],result['methods'][0],flush=True)
    dest=SELF.with_suffix('.json')
    if dest.exists():
        assert json.loads(dest.read_bytes())==result
    else:
        with dest.open('x',encoding='utf-8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
