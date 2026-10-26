from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/cola-primary-v1';sha='7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c';op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
def fetch(rel,url,kind):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as response:b=response.read()
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'kind':kind,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'});print(rel,len(b),flush=True)
fetch('repo/tree.json',f'https://api.github.com/repos/ByteDance-Seed/Cola-DLM/git/trees/{sha}?recursive=1','repository_inventory')
for name in ['README.md','README_zh.md','LICENSE','NOTICE','pyproject.toml','requirements.txt']:
    fetch('repo/'+name,f'https://raw.githubusercontent.com/ByteDance-Seed/Cola-DLM/{sha}/{name}','source')
fetch('paper-abstract.html','https://arxiv.org/abs/2605.06548v1','version_metadata')
(D/'acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repository_commit':sha,'files':rows,'weights_downloaded':0},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
