from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/stable-diffcoder-primary-v1';op=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
for tag,name in [('v4.46.2','models/llama/modeling_llama.py'),('v5.3.0','models/llama/modeling_llama.py'),('v5.3.0','masking_utils.py'),('v5.3.0','cache_utils.py')]:
    url=f'https://raw.githubusercontent.com/huggingface/transformers/{tag}/src/transformers/{name}'
    with op.open(Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=55) as r:b=r.read()
    p=C/'library'/tag/Path(name).name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b)
    rows.append({'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'status_at_acquisition':'not_read'})
    print(p.name,tag,len(b),flush=True)
(D/'library-acquisition.json').write_text(json.dumps({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
