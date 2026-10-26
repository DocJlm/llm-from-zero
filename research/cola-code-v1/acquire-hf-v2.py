"""Use the actual metadata paths, retaining the failed discovery attempt."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-code-v1/hf'
meta_path=C/'metadata.json';meta=json.loads(meta_path.read_bytes());revision=meta['sha']
assert revision=='c1eafdd9cfd8064aeb917d569ef70a075b353eed'
names={x['rfilename'] for x in meta['siblings']}
paths=['cola_dlm/cola_dit/config.json','cola_dlm/cola_vae/config.json','params.json']
assert set(paths)<=names
def rec(path,url):
    b=path.read_bytes()
    return {'path':path.relative_to(R).as_posix(),'url':url,'kind':'config_or_metadata',
        'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'}
rows=[rec(meta_path,'https://huggingface.co/api/models/ByteDance-Seed/Cola-DLM')]
op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
for rel in paths:
    url=f'https://huggingface.co/ByteDance-Seed/Cola-DLM/resolve/{revision}/{rel}'
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as resp:b=resp.read()
    json.loads(b);p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)
    rows.append(rec(p,url))
(D/'hf-acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'revision':revision,'files':rows,'weight_downloads':0,'v1_failure':'Metadata discovered nested cola_dlm/ prefix; no model file fetched in v1.'},
    ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'revision':revision,'files':len(rows),'weight_downloads':0},ensure_ascii=False))
