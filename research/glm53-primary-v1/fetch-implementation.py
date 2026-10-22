from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];C=R/'.references/glm53-primary-v1';M=R/'research/manifests/glm53-primary-v1.json';m=json.loads(M.read_bytes())
def fetch(t):
 name,url=t;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research'}),timeout=45) as r:b=r.read();status=r.status;final=r.url
 p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
def add(row):m['sources'].append(row);M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
add(fetch(('transformers/commit.json','https://api.github.com/repos/huggingface/transformers/commits/main')))
rev=json.loads((C/'transformers/commit.json').read_bytes())['sha'];m['transformers_revision']=rev
add(fetch(('transformers/directory.json',f'https://api.github.com/repos/huggingface/transformers/contents/src/transformers/models/glm5_next?ref={rev}')))
files=json.loads((C/'transformers/directory.json').read_bytes());allowed=['configuration_glm5_next.py','modeling_glm5_next.py','processing_glm5_next.py','image_processing_glm5_next.py','video_processing_glm5_next.py']
tasks=[('transformers/'+x['name'],f'https://raw.githubusercontent.com/huggingface/transformers/{rev}/{x["path"]}') for x in files if x['name'] in allowed]
tasks += [('transformers/glm5_next.md',f'https://raw.githubusercontent.com/huggingface/transformers/{rev}/docs/source/en/model_doc/glm5_next.md'),('transformers/LICENSE',f'https://raw.githubusercontent.com/huggingface/transformers/{rev}/LICENSE')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,tasks):add(row)
print(json.dumps({'revision':rev,'directory_names':[x['name'] for x in files],'acquired':[x[0] for x in tasks]}))
