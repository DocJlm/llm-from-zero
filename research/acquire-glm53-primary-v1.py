"""Acquire public primary metadata and text; no weights or upstream execution."""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm53-primary-v1';D=R/'research/glm53-primary-v1';M=R/'research/manifests/glm53-primary-v1.json'
C.mkdir(exist_ok=False);D.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
for name in ['pw.py','capture-blog.py','browser-capture-blog.js']:
 s=(R/'research/glm-next-primary-v1'/name).read_text(encoding='utf-8').replace('glm-next-primary-v1','glm53-primary-v1').replace('glmnextresearch','glm53research')
 (D/name).write_bytes(s.encode())
m={'date':'2026-10-22','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),'sources':[],'weights_downloaded':0,'upstream_code_executed':False,'reading_status':'acquisition_only'}
tasks=[(f'blogs/{n}.html',f'https://z.ai/blog/{n}') for n in ['glm-5.3','glm-5.3-flash']]
models=['GLM-5.3','GLM-5.3-Flash','GLM-5.3-BF16','GLM-5.3-Flash-BF16']
tasks += [(f'hf/{n}/metadata.json',f'https://huggingface.co/api/models/zai-org/{n}?blobs=true') for n in models]
def fetch(t):
 name,url=t;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research'}),timeout=45) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
def batch(tasks):
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for row in pool.map(fetch,tasks):m['sources'].append(row);M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
batch(tasks);tasks=[]
for name in models:
 j=json.loads((C/f'hf/{name}/metadata.json').read_bytes());rev=j['sha'];files={f['rfilename'] for f in j['siblings']}
 m.setdefault('model_revisions',[]).append({'repository':f'zai-org/{name}','revision':rev,'files':len(files),'weight_shards':sum(f.endswith('.safetensors') for f in files),'scope':'metadata only'})
 for f in ['config.json','generation_config.json','tokenizer_config.json','chat_template.jinja','preprocessor_config.json','processor_config.json','README.md','LICENSE']:
  if f in files:tasks.append((f'hf/{name}/{f}',f'https://huggingface.co/zai-org/{name}/resolve/{rev}/{f}'))
batch(tasks)
print(json.dumps({'models':m['model_revisions'],'objects':len(m['sources']),'errors':[r for r in m['sources'] if 'error' in r]},ensure_ascii=False))
