from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/stable-diffcoder-primary-v1';SHA='ece1ffb526ee44fb6c9f212a8ef118d204cb9145'
op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));records=[]
def fetch(rel,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as response:b=response.read();final=response.url
    if kind=='PDF':assert b.startswith(b'%PDF')
    with p.open('xb') as f:f.write(b)
    records.append({'path':p.relative_to(R).as_posix(),'url':url,'resolved_url':final,'kind':kind,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'});print(rel,len(b),flush=True);return b
tree=json.loads(fetch('repo/tree.json',f'https://api.github.com/repos/ByteDance-Seed/Stable-DiffCoder/git/trees/{SHA}?recursive=1','repository_inventory'))
assert not tree['truncated']
for name in ['README.md','LICENSE']:
    fetch('repo/'+name,f'https://raw.githubusercontent.com/ByteDance-Seed/Stable-DiffCoder/{SHA}/{name}','source')
fetch('papers/stable-v2.pdf','https://arxiv.org/pdf/2601.15892v2','PDF')
fetch('papers/stable-abstract.html','https://arxiv.org/abs/2601.15892v2','HTML_metadata')
fetch('papers/cola-v1.pdf','https://arxiv.org/pdf/2605.06548v1','PDF')
obj={'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repository_commit':SHA,'files':records,'reading_credit_at_acquisition':0,'weights_downloaded':0,'upstream_code_executed':0}
(D/'acquisition.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print('Acquisition only; paper reading not implied.')
