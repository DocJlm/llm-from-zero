"""Fetch pinned small metadata/config/templates and selected reward companions, never weights."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glmv-primary-v1';M=R/'research/manifests/glmv-primary-v1.json'
m=json.loads(M.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
def save():M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def fetch(pair):
 name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=60) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':sha(b),'state_when_acquired':'not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
def batch(tasks):
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for row in pool.map(fetch,tasks):m['sources'].append(row);save()
models=['GLM-4.1V-9B-Thinking','GLM-4.1V-9B-Base','GLM-4.5V','GLM-4.6V','GLM-4.6V-Flash']
batch([(f'hf/{n}/metadata.json',f'https://huggingface.co/api/models/zai-org/{n}') for n in models])
tasks=[]
for n in models:
 d=json.loads((C/f'hf/{n}/metadata.json').read_bytes());rev=d['sha'];names=[x['rfilename'] for x in d['siblings']]
 m.setdefault('model_entrypoints',[]).append({'repository':d['id'],'revision':rev,'files':names,'reading_scope':'id/revision/file inventory only','weights_downloaded':0})
 wanted=['config.json','preprocessor_config.json','generation_config.json','chat_template.jinja','tokenizer_config.json','README.md','LICENSE']
 for f in wanted:
  if f in names:tasks.append((f'hf/{n}/{f}',f'https://huggingface.co/{d["id"]}/resolve/{rev}/{f}'))
  else:m.setdefault('not_present_in_inventory',[]).append({'repository':d['id'],'revision':rev,'file':f})
rev=m['repositories'][0]['revision']
for n in ['requirements.txt','glmv_reward/README.md','glmv_reward/pyproject.toml','glmv_reward/src/glmv_reward/utils/text.py',
          'glmv_reward/src/glmv_reward/verifiers/ocr_verifier.py','glmv_reward/src/glmv_reward/configs/verifiers/ocr.py',
          'glmv_reward/tests/utils/test_boxed_content.py']:
 tasks.append((f'GLM-V/{n}',f'https://raw.githubusercontent.com/zai-org/GLM-V/{rev}/{n}'))
save();batch(tasks)
print(json.dumps({'sources':len(m['sources']),'models':[{'repository':r['repository'],'revision':r['revision']} for r in m['model_entrypoints']],
                  'absent':m.get('not_present_in_inventory',[]),'errors':[r for r in m['sources'] if 'error' in r]},ensure_ascii=False))
