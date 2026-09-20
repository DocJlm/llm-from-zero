"""Freeze public model metadata, card and small configuration files; never fetch weights."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
MODELS=['OLMo-2-0425-1B','OLMo-2-1124-7B','OLMo-2-1124-13B','OLMo-2-0325-32B',
        'Olmo-3-1025-7B','Olmo-3-1125-32B','Olmo-3-32B-Think']


def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero research'}),timeout=40) as response:
        data=response.read(2_000_001)
    if len(data)>2_000_000:raise ValueError('small-text limit exceeded')
    return data


def acquire(name):
    directory=ROOT/'.references/olmo-family/model-cards'/name
    assert not directory.exists(),directory
    metadata_url=f'https://huggingface.co/api/models/allenai/{name}'
    raw=fetch(metadata_url); metadata=json.loads(raw); revision=metadata['sha']
    directory.mkdir(parents=True)
    (directory/'metadata.json').write_bytes(raw)
    records=[]
    for filename in ['README.md','config.json']:
        url=f'https://huggingface.co/allenai/{name}/resolve/{revision}/{filename}'
        try: data=fetch(url)
        except HTTPError as error:
            records.append(dict(model=name,url=url,revision=revision,http_status=error.code,status='unavailable_not_read'))
            continue
        p=directory/filename;p.write_bytes(data)
        records.append(dict(id=name+'/'+filename,model=name,url=url,revision=revision,path=str(p.relative_to(ROOT)),
                            sha256=sha256(data).hexdigest(),bytes=len(data),lines=len(data.splitlines()),status='acquired_not_read'))
    return dict(model=name,revision=revision,metadata_url=metadata_url,metadata_path=str((directory/'metadata.json').relative_to(ROOT)),
                metadata_sha256=sha256(raw).hexdigest(),acquired_utc=datetime.now(timezone.utc).isoformat(),sources=records)


with ThreadPoolExecutor(max_workers=3) as pool: records=list(pool.map(acquire,MODELS))
with (ROOT/'research/manifests/olmo-model-cards.json').open('x',encoding='utf8') as out:json.dump(dict(models=records),out,ensure_ascii=False,indent=2)
print(json.dumps([dict(model=r['model'],revision=r['revision'],files=[(s.get('id'),s.get('lines'),s['status']) for s in r['sources']]) for r in records],indent=2))
