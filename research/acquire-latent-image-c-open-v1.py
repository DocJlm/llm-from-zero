"""Acquire public metadata and small text only; HEAD weights without reading bodies."""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit,urlunsplit
import json
import hashlib

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-latent-image/c-open-v1'
MANIFEST=ROOT/'research/manifests/multimodal-latent-image-c-open-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m=dict(started_at=datetime.now(timezone.utc).isoformat(),files=[],http_heads=[],failures=[],
       model_weight_body_bytes_read=0,image_datasets_downloaded=False,reading_claim=False,complete=False)


def save():MANIFEST.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))


def fetch(rel,url):
    try:
        with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-audit/1.0'}),timeout=40) as r:
            b=r.read(2000001);final=r.url;mime=r.headers.get('Content-Type');status=r.status
        assert len(b)<=2000000
        p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        m['files'].append(dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),
            url=url,final_url=final,mime=mime,http_status=status,reading_status='acquired_not_read'))
        save();return json.loads(b) if rel.endswith('.json') else None
    except Exception as exc:m['failures'].append(dict(url=url,path=rel,error=repr(exc)));save();return None


for url in ['https://ommer-lab.com/files/latent-diffusion/nitro/cin/model.ckpt']:
    row=dict(url=url,method='HEAD',body_bytes_read=0)
    try:
        with urlopen(Request(url,method='HEAD',headers={'User-Agent':'llm-from-zero-source-audit/1.0'}),timeout=40) as r:
            parts=urlsplit(r.url)
            row.update(http_status=r.status,final_url_without_query=urlunsplit((parts.scheme,parts.netloc,parts.path,'','')),
                headers={k:r.headers.get(k) for k in ['Content-Length','ETag','Last-Modified','Accept-Ranges','Content-Type']})
    except Exception as exc:row['error']=repr(exc)
    m['http_heads'].append(row);save();print(json.dumps(row),flush=True)
models=fetch('compvis-ldm-model-search.json','https://huggingface.co/api/models?author=CompVis&search=ldm&limit=100&full=true')
if models is not None:print(json.dumps(dict(author_models=[x.get('id') for x in models])),flush=True)
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(files=len(m['files']),heads=len(m['http_heads']),failures=len(m['failures']),weight_body_bytes=0)))
