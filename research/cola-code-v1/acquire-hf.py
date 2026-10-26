from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-code-v1/hf'
C.mkdir(exist_ok=False);op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
def fetch(rel,url):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as resp:b=resp.read()
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'kind':'config_or_metadata',
        'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'})
    return json.loads(b)
meta=fetch('metadata.json','https://huggingface.co/api/models/ByteDance-Seed/Cola-DLM')
revision=meta['sha'];names=[x['rfilename'] for x in meta['siblings']]
config_paths=[x for x in names if x.endswith('/config.json')]
assert set(config_paths)=={'cola_dit/config.json','cola_vae/config.json'},config_paths
for rel in config_paths: fetch(rel,f'https://huggingface.co/ByteDance-Seed/Cola-DLM/resolve/{revision}/{rel}')
(D/'hf-acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'revision':revision,'files':rows,'weight_downloads':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'revision':revision,'config_paths':config_paths,'metadata_only_other_files':names},ensure_ascii=False))
