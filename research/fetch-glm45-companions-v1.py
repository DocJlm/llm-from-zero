"""Acquire fixed small release documents, never weights/tokenizer payloads or dependencies."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm45-primary-v1';P=R/'research/manifests/glm45-primary-v1.json';m=json.loads(P.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
def save():P.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
def fetch(pair):
    name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),name
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as r:b=r.read();final=r.url;status=r.status
        p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':sha(b),'state_when_acquired':'not_read'}
    except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
def batch(tasks):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(fetch,tasks):m['sources'].append(r);save()
ids=['GLM-4.5','GLM-4.5-Air','GLM-4.5-Base','GLM-4.5-Air-Base']
batch([(f'hf/{name}/metadata.json',f'https://huggingface.co/api/models/zai-org/{name}') for name in ids])
tasks=[];models=[]
for name in ids:
    data=json.loads((C/'hf'/name/'metadata.json').read_bytes());files={x['rfilename'] for x in data['siblings']};rev=data['sha'];models.append({'repository':data['id'],'revision':rev,'files':sorted(files),'reading_scope':'repository/revision/filename metadata only','weights_downloaded':0})
    selected=['config.json','LICENSE']
    if name in ids[:2]:selected+=['README.md','tokenizer_config.json','generation_config.json','chat_template.jinja']
    for n in selected:
        if n in files:tasks.append((f'hf/{name}/{n}',f'https://huggingface.co/{data["id"]}/resolve/{rev}/{n}'))
        else:m.setdefault('not_present_in_inventory',[]).append({'repository':data['id'],'revision':rev,'file':n})
m['model_entrypoints']=models
rev=m['repositories'][0]['revision']
for n in ['inference/trans_infer_cli.py','inference/api_request.py','requirements.txt']:
    tasks.append(('GLM-4.5/'+n,f'https://raw.githubusercontent.com/zai-org/GLM-4.5/{rev}/{n}'))
save();batch(tasks)
print(json.dumps({'acquisitions_total':len(m['sources']),'models':[{'id':x['repository'],'revision':x['revision']} for x in models],'errors':[x for x in m['sources'] if 'error' in x]},ensure_ascii=False))
