"""Record evaluation-asset HEAD responses and fixed environment metadata; no assets downloaded."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,build_opener,ProxyHandler
from urllib.parse import urlsplit,urlunsplit
import hashlib,json,re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-dit/c-sources-v1'
CACHE=ROOT/'.references/multimodal-dit/c-assets-v1'
OUT=ROOT/'research/manifests/multimodal-dit-c-assets-v1.json'
assert not CACHE.exists() and not OUT.exists();CACHE.mkdir(parents=True)
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
r={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'metadata and HEAD only, not reading or full environment lock',
   'files':[],'heads':[],'asset_body_bytes_read':0,'complete':False}
def save():OUT.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def clean(url):
    s=urlsplit(url);return urlunsplit((s.scheme,s.netloc,s.path,'',''))
readme=(BASE/'guided-diffusion/evaluations/README.md').read_text('utf-8')
source=(BASE/'guided-diffusion/evaluations/evaluator.py').read_text('utf-8')
urls=[re.search(r'https://[^)]+/256/VIRTUAL_imagenet256_labeled\.npz',readme).group(),
      re.search(r'https://[^)]+/512/VIRTUAL_imagenet512\.npz',readme).group(),
      re.search(r'INCEPTION_V3_URL = "([^"]+)"',source).group(1)]
for url in urls:
    row={'url':url,'method':'HEAD','body_bytes_read':0,'downloaded_sha256':None}
    try:
        with opener.open(Request(url,method='HEAD'),timeout=30) as response:
            row.update(status=response.status,final_url=clean(response.url),headers={k:response.headers.get(k) for k in ['Content-Length','ETag','Last-Modified','Content-Type','Content-MD5']})
    except Exception as e:row.update(error=type(e).__name__,message=str(e))
    r['heads'].append(row);save();print(json.dumps(row),flush=True)
for package,version in [('diffusers','0.35.2'),('tensorflow-cpu','2.12.0'),('numpy','1.23.5'),('scipy','1.10.1')]:
    url=f'https://pypi.org/pypi/{package}/{version}/json'
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=30) as response:
        body=response.read(1500001);assert len(body)<=1500000
    p=CACHE/f'{package}-{version}.json';p.write_bytes(body)
    r['files'].append({'path':p.relative_to(ROOT).as_posix(),'url':url,'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'reading_state':'metadata_acquired_not_environment_resolved'})
    save();print(json.dumps({'metadata':p.name,'bytes':len(body)}),flush=True)
r['complete']=True;save()
