from pathlib import Path
import concurrent.futures,hashlib,json,re,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm-next-primary-v1';M=R/'research/manifests/glm-next-primary-v1.json';m=json.loads(M.read_bytes());tasks=[]
for name in ['GLM-5.1','GLM-5.2']:
 j=json.loads((C/f'hf/{name}/metadata.json').read_bytes());rev=j['sha'];files={f['rfilename'] for f in j['siblings']}
 m.setdefault('model_revisions',[]).append({'repository':f'zai-org/{name}','revision':rev,'scope':'SHA and inventory only'})
 for f in ['config.json','generation_config.json','tokenizer_config.json','chat_template.jinja','README.md','LICENSE']:
  if f in files:tasks.append((f'hf/{name}/{f}',f'https://huggingface.co/zai-org/{name}/resolve/{rev}/{f}'))
for name in ['glm-5.1','glm-5.2','glm-5.3','glm-5.3-flash']:
 html=(C/f'blogs/{name}.html').read_text(encoding='utf-8');src=re.search(r'<script[^>]+src="([^"]+)"',html).group(1)
 tasks.append((f'blogs/{name}.bundle.js','https://z.ai'+src))
tasks.append(('bebop-v1/paper.html','https://arxiv.org/html/2606.12370v1'))
def fetch(pair):
 name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 try:
  with urllib.request.urlopen(url,timeout=60) as r:b=r.read();status=r.status
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,tasks):m['sources'].append(row);M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'models':m['model_revisions'],'objects':len(m['sources']),'errors':[s for s in m['sources'] if 'error' in s]},ensure_ascii=False))
