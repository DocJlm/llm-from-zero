"""Cache exact4.22 source needed to check adopted trust/default-value claims."""
from pathlib import Path
from urllib.parse import quote
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/seed-prover-primary-v1/semantics'
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[];versions=[]
def fetch(rel,url,kind):
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:raw=response.read();final=response.url
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    record={'path':p.relative_to(R).as_posix(),'url':final,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'kind':kind,'reading_state_at_acquisition':'unread'}
    rows.append(record)
    with (D/'semantics-acquisition-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
    print(rel,len(raw),flush=True);return raw
for repo,label in [('leanprover/lean4','lean4'),('leanprover-community/mathlib4','mathlib4')]:
    commit=json.loads(fetch(label+'/commit.json',f'https://api.github.com/repos/{repo}/commits/v4.22.0','version_metadata'))['sha']
    tree=json.loads(fetch(label+'/tree.json',f'https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1','repository_inventory'))
    assert tree.get('truncated') is False
    blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    if label=='lean4':
        wanted=['LICENSE','src/Init/Prelude.lean','src/Lean/Meta/Tactic/NativeDecide.lean',
                'src/Lean/Meta/Native.lean','src/Lean/Elab/Tactic/Decide.lean','src/Lean/Elab/Print.lean']
        extra=[x for x in blobs if x.endswith('.lean') and ('Native' in x or 'collectAxioms' in x)]
    else:
        wanted=['LICENSE','lean-toolchain','Mathlib/Data/Set/Card.lean',
                'Mathlib/Analysis/SpecialFunctions/Log/Basic.lean','Mathlib/Analysis/SpecialFunctions/Log/Deriv.lean',
                'Mathlib/Topology/Algebra/InfiniteSum/Defs.lean']
        extra=[]
    selected=[x for x in wanted if x in blobs]
    for path in selected:
        raw=fetch(label+'/'+path,f'https://raw.githubusercontent.com/{repo}/{commit}/'+quote(path,safe='/'),'source_text')
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[path]['sha']
    versions.append({'repo':repo,'tag':'v4.22.0','commit':commit,'selected':selected,'missing_requested':[x for x in wanted if x not in blobs],
                     'additional_discovered_paths_not_downloaded':extra})
with (D/'semantics-acquisition.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'versions':versions,'files':rows,'executed_or_installed':False,'read_credit_at_acquisition':0},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(versions))
