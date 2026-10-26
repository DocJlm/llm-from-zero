from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/stable-diffcoder-primary-v1';op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[];models=[]
def fetch(rel,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:b=r.read()
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'});print(rel,len(b),flush=True);return b
fetch('repo/Stable_DiffCoder.pdf','https://raw.githubusercontent.com/ByteDance-Seed/Stable-DiffCoder/ece1ffb526ee44fb6c9f212a8ef118d204cb9145/Stable_DiffCoder.pdf','PDF')
for variant,revision in [('Base','main'),('Instruct','main'),('Base-old','1a32eee228720b745e3d5a1eb838907e4aa48482'),('Instruct-old','b5fd5dc011d47ab6d3669fe6fed8c172b9cd7f39')]:
    repo='ByteDance-Seed/Stable-DiffCoder-8B-'+variant.split('-')[0]
    meta=json.loads(fetch('hf/'+variant+'/metadata.json',f'https://huggingface.co/api/models/{repo}/revision/{revision}','model_metadata'));sha=meta['sha'];names=[x['rfilename'] for x in meta['siblings']]
    models.append({'variant':variant,'repo':repo,'revision':sha,'files':names})
    for name in names:
        if name in ['README.md','config.json','generation_config.json','tokenizer_config.json','special_tokens_map.json'] or name.endswith('.py'):
            fetch('hf/'+variant+'/'+name,f'https://huggingface.co/{repo}/resolve/{sha}/{name}','source' if name.endswith(('.md','.py')) else 'configuration')
obj={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'models':models,'files':rows,'weights_downloaded':0,'upstream_code_executed':0}
(D/'config-acquisition.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print('Metadata/config/code cached, not automatically read.')
