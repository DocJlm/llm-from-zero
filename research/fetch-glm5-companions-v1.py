"""Fetch only pinned small release files and a source tree for targeted RL inspection."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm5-primary-v1';M=R/'research/manifests/glm5-primary-v1.json'
m=json.loads(M.read_bytes())
def save():M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
def fetch(pair):
 name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'url':url,'requested_path':p.relative_to(R).as_posix(),'error':str(e),'state_when_acquired':'unavailable_not_read'}
def batch(tasks):
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for r in pool.map(fetch,tasks):m['sources'].append(r);save()
models=['GLM-5','GLM-5-FP8']
batch([(f'hf/{name}/metadata.json',f'https://huggingface.co/api/models/zai-org/{name}?blobs=true') for name in models]+
 [('slime/head.json','https://api.github.com/repos/THUDM/slime/commits/HEAD'),('pytorch/topk-2.14.html','https://docs.pytorch.org/docs/2.14/generated/torch.topk.html')])
tasks=[]
for name in models:
 j=json.loads((C/f'hf/{name}/metadata.json').read_bytes());rev=j['sha'];files={v['rfilename'] for v in j['siblings']}
 m.setdefault('model_entrypoints',[]).append({'repository':f'zai-org/{name}','revision':rev,'scope':'metadata identity and file inventory only'})
 for fn in ['config.json','generation_config.json','chat_template.jinja','tokenizer_config.json','README.md','LICENSE']:
  if fn in files:tasks.append((f'hf/{name}/{fn}',f'https://huggingface.co/zai-org/{name}/resolve/{rev}/{fn}'))
  else:m.setdefault('not_present_in_inventory',[]).append({'repository':f'zai-org/{name}','revision':rev,'file':fn})
h=json.loads((C/'slime/head.json').read_bytes());rev=h['sha'];m['repositories'].append({'repository':'THUDM/slime','revision':rev,'date':h['commit']['committer']['date'],'scope':'head SHA and tree inventory only'})
tasks.append(('slime/tree.json',f'https://api.github.com/repos/THUDM/slime/git/trees/{rev}?recursive=1'));batch(tasks);save()
print(json.dumps({'models':m['model_entrypoints'],'slime':m['repositories'][-1],'sources':len(m['sources']),'errors':[s for s in m['sources'] if 'error' in s]},ensure_ascii=False))
