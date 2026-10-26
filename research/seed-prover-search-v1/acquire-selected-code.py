from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from urllib.parse import quote
import hashlib,json,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
tree=json.loads((C/'code/bfs2/tree.json').read_bytes())
blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
commit='ada0f976e95b09e0b9efa8f171fdf4b09e161ba0'
selected=[n for n in blobs if n=='setup.py' or n.startswith('src/') and
          (n.endswith(('.py','.yaml','.sh')) or n.startswith('src/data/demo_'))]
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[]
for name in selected:
    url=f'https://raw.githubusercontent.com/ByteDance-Seed/BFS-Prover-V2/{commit}/'+quote(name,safe='/')
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:raw=response.read()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[name]['sha']
    p=C/'code/bfs2'/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    row={'path':p.relative_to(R).as_posix(),'url':url,'kind':'repository_file',
      'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':blobs[name]['sha'],
      'reading_state_at_acquisition':'unread'}
    rows.append(row)
    with (D/'selected-code-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(name,len(raw),flush=True)
with (D/'selected-code-acquisition.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'commit':commit,'files':rows,'code_execution':False,'full_reading_credit':0},f,indent=2);f.write('\n')
