"""Fixed public code/model metadata only; no weights or source execution."""
from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
from urllib.parse import quote
from urllib.error import HTTPError
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[];failures=[];repos=[]
def fetch(rel,url,kind):
    try:
        with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as resp:
            data=resp.read();final=resp.url
    except HTTPError as exc:
        failures.append({'url':url,'status':exc.code,'reading_credit':0});print('HTTP',exc.code,url,flush=True);return None
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
    row={'path':p.relative_to(R).as_posix(),'url':url,'resolved_url':final,'kind':kind,
         'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_state_at_acquisition':'unread'}
    rows.append(row)
    with (D/'code-acquisition-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(rel,len(data),flush=True);return data
for repo,label in [('ByteDance-Seed/lean4-agent','delta'),('ByteDance-Seed/BFS-Prover-V2','bfs2')]:
    info=fetch(f'code/{label}/repository.json',f'https://api.github.com/repos/{repo}','repository_metadata')
    if info is None:continue
    metadata=json.loads(info);canonical=metadata['full_name'];branch=metadata['default_branch']
    head=json.loads(fetch(f'code/{label}/head.json',f'https://api.github.com/repos/{canonical}/commits/{branch}','version_metadata'))['sha']
    tree=json.loads(fetch(f'code/{label}/tree.json',f'https://api.github.com/repos/{canonical}/git/trees/{head}?recursive=1','repository_inventory'))
    assert not tree.get('truncated')
    blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    chosen=[n for n in ['README.md','LICENSE','LICENSE.txt','pyproject.toml','requirements.txt','lakefile.lean','lakefile.toml','lean-toolchain'] if n in blobs]
    for name in chosen:
        raw=fetch(f'code/{label}/'+name,f'https://raw.githubusercontent.com/{canonical}/{head}/'+quote(name,safe='/'),'repository_file')
        assert raw is not None and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[name]['sha']
    repos.append({'requested':repo,'canonical':canonical,'commit':head,'selected':chosen,'inventory_not_automatically_read':True})
hf='ByteDance-Seed/BFS-Prover-V1-7B'
raw=fetch('models/bfs1/metadata.json','https://huggingface.co/api/models/'+hf,'model_metadata')
if raw:
    m=json.loads(raw);commit=m['sha'];siblings={x['rfilename'] for x in m['siblings']}
    for name in ['README.md','config.json','generation_config.json']:
        if name in siblings:fetch('models/bfs1/'+name,f'https://huggingface.co/{hf}/resolve/{commit}/{name}','model_text')
with (D/'code-acquisition.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'repositories':repos,'files':rows,'failures':failures,'weight_downloads':0,'code_execution':False},f,ensure_ascii=False,indent=2);f.write('\n')
