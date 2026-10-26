"""Fixed official metric definitions and configuration only; no weight downloads."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-code-primary-v1/supplements'
op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[];models=[]
def fetch(rel,url):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:b=r.read()
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'})
    print(rel,len(b),flush=True);return b
sha='190faf16d175b5847b0af05d937872b1fb395942'
for name in ['README.md','prompts.py']:
    fetch('cruxeval/'+name,f'https://raw.githubusercontent.com/facebookresearch/cruxeval/{sha}/{name}')
for variant in ['Base','Instruct','Reasoning','Reasoning-bf16']:
    repo='ByteDance-Seed/Seed-Coder-8B-'+variant
    meta=json.loads(fetch(variant+'/metadata.json','https://huggingface.co/api/models/'+repo))
    rev=meta['sha'];names={x['rfilename'] for x in meta['siblings']}
    models.append({'repo':repo,'revision':rev,'files':sorted(names)})
    for name in ['config.json','tokenizer_config.json','generation_config.json']:
        if name in names:fetch(variant+'/'+name,f'https://huggingface.co/{repo}/resolve/{rev}/{name}')
obj={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cruxeval_commit':sha,'models':models,'files':rows,'weights_downloaded':0}
(D/'supplement-acquisition.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
