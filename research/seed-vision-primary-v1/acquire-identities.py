from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}));rows=[];repos=[]
def fetch(rel,url,kind,blob=None):
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit','Accept':'application/vnd.github+json' if 'api.github.com' in url else '*/*'}),timeout=55) as response:data=response.read();resolved=response.url
    if blob:assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
    row={'path':p.relative_to(R).as_posix(),'url':url,'resolved_url':resolved,'kind':kind,'bytes':len(data),
         'sha256':hashlib.sha256(data).hexdigest(),'reading_state_at_acquisition':'unread'}
    if blob:row['git_blob_sha1']=blob
    rows.append(row)
    with (D/'identity-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(rel,len(data),flush=True)
    return data
for label,repo,selected in [('seedvl','ByteDance-Seed/Seed1.5-VL',['README.md','LICENSE']),
                            ('bagel','ByteDance-Seed/Bagel',['README.md','LICENSE','TRAIN.md','EVAL.md'])]:
    prefix='code/'+label+'/'
    info=json.loads(fetch(prefix+'repository.json','https://api.github.com/repos/'+repo,'repository_metadata'))
    head=json.loads(fetch(prefix+'head.json',f'https://api.github.com/repos/{info["full_name"]}/commits/{info["default_branch"]}','version_metadata'))
    revision=head['sha']
    tree=json.loads(fetch(prefix+'tree.json',f'https://api.github.com/repos/{info["full_name"]}/git/trees/{revision}?recursive=1','repository_inventory'))
    assert not tree.get('truncated');inventory={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    actual=[]
    for name in selected:
        if name not in inventory:continue
        fetch(prefix+name,f'https://raw.githubusercontent.com/{info["full_name"]}/{revision}/{name}','repository_file',inventory[name]['sha']);actual.append(name)
    repos.append({'requested':repo,'canonical':info['full_name'],'commit':revision,'selected':actual,'inventory_not_automatically_read':True})
model='ByteDance-Seed/BAGEL-7B-MoT'
meta=json.loads(fetch('model/bagel/metadata.json','https://huggingface.co/api/models/'+model,'model_metadata'))
names={x['rfilename'] for x in meta['siblings']};selected=[]
for name in ['README.md','config.json','llm_config.json','vit_config.json','generation_config.json']:
    if name in names:
        fetch('model/bagel/'+name,f'https://huggingface.co/{model}/resolve/{meta["sha"]}/{name}','model_text');selected.append(name)
with (D/'identities.json').open('x',encoding='utf-8',newline='\n') as f:json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'repositories':repos,'model':{'id':meta['id'],'revision':meta['sha'],'selected':selected},'files':rows,'weight_downloads':0,'code_execution':False},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'repositories':repos,'model_revision':meta['sha'],'selected_model_files':selected}))
