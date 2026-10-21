"""Pin official historical README, model metadata and small configs; never fetch weights."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/chatglm-primary-v1';M=R/'research/manifests/chatglm-primary-v1.json';m=json.loads(M.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
def save():M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def fetch(pair):
    name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),p
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as response:raw=response.read();final=response.url;status=response.status
        p.write_bytes(raw);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':sha(raw),'state_when_acquired':'not_read'}
    except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
def acquire(tasks):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(fetch,tasks):m['sources'].append(row);save()
repos={x['repository'].split('/')[1]:x for x in m['repositories']}
tasks=[]
for name in repos:
    tasks.append((name+'/LICENSE',f"https://raw.githubusercontent.com/zai-org/{name}/{repos[name]['revision']}/LICENSE"))
tasks.append(('GLM-4/README_zh_240605.md',f"https://raw.githubusercontent.com/zai-org/GLM-4/{repos['GLM-4']['revision']}/README_zh_240605.md"))
models=['chatglm-6b','chatglm2-6b','chatglm3-6b','glm-4-9b','glm-4-9b-chat','glm-4-9b-chat-1m','glm-4v-9b']
tasks.extend([('hf/'+name+'/metadata.json',f'https://huggingface.co/api/models/THUDM/{name}') for name in models]);acquire(tasks)
tasks=[];m['model_entrypoints']=[]
for name in models:
    meta=json.loads((C/'hf'/name/'metadata.json').read_bytes());repo=meta.get('id',meta.get('modelId'));rev=meta['sha']
    m['model_entrypoints'].append({'requested_repository':'THUDM/'+name,'resolved_repository':repo,'revision':rev,'siblings':[x['rfilename'] for x in meta.get('siblings',[])],'weights_downloaded':0,'metadata_read_scope':'id/revision/file-name inventory only'})
    tasks.append(('hf/'+name+'/config.json',f'https://huggingface.co/{repo}/resolve/{rev}/config.json'))
save();acquire(tasks)
print(json.dumps({'new_sources':len(models)*2+5,'model_entrypoints':m['model_entrypoints'],'errors':[x for x in m['sources'] if 'error' in x]},ensure_ascii=False))
