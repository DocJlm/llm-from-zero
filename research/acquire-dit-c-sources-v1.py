"""Acquire bounded public metadata/source, and HEAD large weights; never read weight bodies."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, build_opener, ProxyHandler
from urllib.parse import urlsplit, urlunsplit
import hashlib
import json
import traceback

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.references/multimodal-dit/c-sources-v1'
OUT=ROOT/'research/manifests/multimodal-dit-c-sources-v1.json'
assert not CACHE.exists() and not OUT.exists()
CACHE.mkdir(parents=True)
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897','http':'http://127.0.0.1:7897'}))
report={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'acquisition only, not reading',
        'files':[],'large_asset_heads':[],'failures':[],'weight_body_bytes_read':0,'complete':False}
def save():OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def clean(url):
    s=urlsplit(url);return urlunsplit((s.scheme,s.netloc,s.path,'',''))
def get(url,name,limit=1500000):
    req=Request(url,headers={'User-Agent':'llm-from-zero-source-audit','Accept':'application/json,text/plain,*/*'})
    with opener.open(req,timeout=30) as response:
        data=response.read(limit+1);assert len(data)<=limit,(name,'bounded source exceeded limit')
        status=response.status;final=clean(response.url)
    path=CACHE/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report['files'].append({'path':path.relative_to(ROOT).as_posix(),'url':url,'final_url':final,'status':status,
                            'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_state':'acquired_not_read'})
    save();print(json.dumps({'acquired':name,'bytes':len(data)}),flush=True)
    return data
def js(url,name):return json.loads(get(url,name))
def resolve(repo,ref,name):
    d=js(f'https://api.github.com/repos/{repo}/git/ref/{ref}',name+'-ref.json');obj=d['object']
    if obj['type']=='tag':obj=js(obj['url'],name+'-tag.json')['object']
    assert obj['type']=='commit';return obj['sha']
def head(url,name):
    row={'name':name,'url':url,'method':'HEAD','body_bytes_read':0,'sha256_downloaded_body':None}
    try:
        with opener.open(Request(url,method='HEAD',headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=30) as response:
            row.update(status=response.status,final_url=clean(response.url),headers={k:response.headers.get(k) for k in ['Content-Length','ETag','Last-Modified','Content-Type','x-linked-size','x-linked-etag']})
    except Exception as exc:row.update(error=type(exc).__name__,message=str(exc))
    report['large_asset_heads'].append(row);save();print(json.dumps({'head':name,'status':row.get('status'),'error':row.get('error')}),flush=True)
try:
    report['guided_diffusion_commit']=resolve('openai/guided-diffusion','heads/main','guided-diffusion')
    report['diffusers_tag']='v0.35.2'
    report['diffusers_commit']=resolve('huggingface/diffusers','tags/v0.35.2','diffusers')
    g=report['guided_diffusion_commit'];d=report['diffusers_commit']
    for name in ['evaluations/README.md','evaluations/evaluator.py','evaluations/requirements.txt','LICENSE']:
        get(f'https://raw.githubusercontent.com/openai/guided-diffusion/{g}/{name}','guided-diffusion/'+name)
    for name in ['LICENSE','src/diffusers/models/autoencoders/autoencoder_kl.py','src/diffusers/models/autoencoders/vae.py',
                 'src/diffusers/models/unets/unet_2d_blocks.py','src/diffusers/models/attention_processor.py',
                 'src/diffusers/models/resnet.py','src/diffusers/models/upsampling.py','src/diffusers/models/modeling_utils.py',
                 'docs/source/en/api/models/autoencoderkl.md']:
        get(f'https://raw.githubusercontent.com/huggingface/diffusers/{d}/{name}','diffusers/'+name)
    report['vae_models']=[]
    for model in ['sd-vae-ft-ema','sd-vae-ft-mse']:
        meta=js(f'https://huggingface.co/api/models/stabilityai/{model}?blobs=true',model+'/metadata.json')
        rev=meta['sha'];report['vae_models'].append({'repo':'stabilityai/'+model,'revision':rev,'weight_downloaded':False})
        for name in ['config.json','README.md']:
            get(f'https://huggingface.co/stabilityai/{model}/resolve/{rev}/{name}',model+'/'+name)
        for entry in meta['siblings']:
            if entry['rfilename'] in ['LICENSE','LICENSE.md','LICENSE.txt']:
                get(f'https://huggingface.co/stabilityai/{model}/resolve/{rev}/'+entry['rfilename'],model+'/'+entry['rfilename'])
        for name in ['diffusion_pytorch_model.bin','diffusion_pytorch_model.safetensors']:
            if any(e['rfilename']==name for e in meta['siblings']):head(f'https://huggingface.co/stabilityai/{model}/resolve/{rev}/{name}',model+'/'+name)
    for size in [256,512]:head(f'https://dl.fbaipublicfiles.com/DiT/models/DiT-XL-2-{size}x{size}.pt',f'DiT-XL-2-{size}x{size}.pt')
    report['complete']=True
except Exception as exc:
    report['failures'].append({'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()});raise
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat();save()
