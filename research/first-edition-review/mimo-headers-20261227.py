"""Check the 20 pinned header directories. Only request the length and subsequent JSON."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
import time
import requests
from part17_reader_zip import ROOT,HERE,read,digest

SELF=Path(__file__).resolve()
REVIEW=HERE/'mimo-distribution-20261227.json'
MANIFEST=ROOT/'research/manifests/huggingface--mimo-7b.json'


def unique(pairs):
    row=dict(pairs)
    assert len(row)==len(pairs)
    return row


def bounded(url,start,stop):
    for trial in range(3):
        try:
            wanted=f'bytes={start}-{stop-1}'
            with requests.get(url,headers={'Range':wanted,'Accept-Encoding':'identity'},stream=True,timeout=40) as response:
                if response.status_code in (429,500,502,503,504):
                    time.sleep(2+trial*3)
                    continue
                assert response.status_code==206,(url,response.status_code)
                match=re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)',response.headers['Content-Range'])
                assert match and (int(match[1]),int(match[2]))==(start,stop-1)
                assert response.url.startswith('https://') and int(response.headers['Content-Length'])==stop-start
                raw=response.raw.read(stop-start)
                assert len(raw)==stop-start
                return raw,int(match[3])
        except requests.RequestException:
            time.sleep(3+trial*2)
    raise RuntimeError('Failed bounded read: '+url)


def describe(job):
    url,names=job
    head,length=bounded(url,0,8)
    n=int.from_bytes(head,'little')
    assert 0<n<=51864-8
    data,repeated=bounded(url,8,8+n)
    assert length==repeated
    meta=json.loads(data,object_pairs_hook=unique)
    assert meta.pop('__metadata__',{}).get('format')=='pt'
    assert names==set(meta)
    end=0
    scalars=Counter()
    mtp=0
    for key in sorted(meta,key=lambda k:meta[k]['data_offsets'][0]):
        row=meta[key]
        a,b=row['data_offsets']
        assert type(a)==type(b)==int and end==a and b>a
        assert all(type(d)==int and d>0 for d in row['shape'])
        count=prod(row['shape'])
        assert b-a==count*{'BF16':2,'F16':2,'F32':4}[row['dtype']]
        end=b
        scalars[row['dtype']]+=count
        if key.startswith('model.mtp_layers.'):mtp+=count
    assert n+8+end==length
    print(url.split('/')[4],url.split('/')[-1][:11],n,len(meta),length,flush=True)
    return dict(url=url,time=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                file=length,json=n,header=n+8,payload=end,fields=len(meta),elements=scalars,mtp=mtp,
                headerSHA256=sha256(head+data).hexdigest(),ranges=[[0,7],[8,n+7]])


def run():
    proof=read(REVIEW)
    assert proof['hfManifest']==digest(MANIFEST)
    jobs=[]
    for row,prev in zip(read(MANIFEST)['models'],proof['models'],strict=True):
        assert row['repository']==prev['repo'] and row['commit']==prev['old']
        entry,=[f for f in row['files'] if f['path']=='model.safetensors.index.json']
        idx=ROOT/entry['cache_path']
        assert digest(idx)==entry['sha256']
        items=read(idx)['weight_map']
        assert len(items)==451
        base='https://huggingface.co/'+row['repository']+'/resolve/'+row['commit']+'/'
        for part in sorted(set(items.values())):
            assert re.fullmatch('model-0000[1-4]-of-00004[.]safetensors',part)
            jobs.append((base+part,{k for k,v in items.items() if v==part}))
    assert len(jobs)==20
    with ThreadPoolExecutor(max_workers=3) as pool:
        shards=list(pool.map(describe,jobs))
    models={}
    for i,row in enumerate(proof['models']):
        data=shards[i*4:i*4+4]
        totals={k:sum(r[k] for r in data) for k in ('file','json','header','payload','fields','mtp')}
        assert totals['payload']==row['declaredBytes'] and totals['file']==row['listedShardBytes']
        assert totals['header']==totals['json']+32==totals['file']-totals['payload']
        assert totals['fields']==451 and totals['mtp']==210790400
        count=Counter()
        for r in data:count.update(r['elements'])
        assert sum(count.values())==7833409536
        models[row['repo']]=dict(shards=data,totals=totals,elements=count)
        print(row['repo'],count,totals,flush=True)
    return dict(script=digest(SELF),prior=digest(REVIEW),models=models,requestedPayload=False,
                headerBytes=sum(r['header'] for r in shards),weightsMeasured=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    result=run()
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
