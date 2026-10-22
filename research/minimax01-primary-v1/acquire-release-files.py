from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
manifest=R/'research/manifests/minimax01-primary-v1.json';meta=json.loads(manifest.read_bytes())
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status;final=r.url
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
g=json.loads((C/'github-head.json').read_bytes());targets=[('github-tree.json',g['commit']['tree']['url']+'?recursive=1')]
revisions={'github':g['sha']}
for kind,repo in [('text','MiniMaxAI/MiniMax-Text-01'),('vl','MiniMaxAI/MiniMax-VL-01')]:
 data=json.loads((C/f'hf-{kind}-meta.json').read_bytes());rev=data['sha'];revisions[kind]=rev
 allowed={'README.md','LICENSE-CODE','LICENSE-MODEL','config.json','tokenizer_config.json','chat_template.json','preprocessor_config.json'}
 files=[x['rfilename'] for x in data['siblings'] if x['rfilename'] in allowed or x['rfilename'].endswith('.py')]
 for name in files:targets.append((f'hf-{kind}/{name}',f'https://huggingface.co/{repo}/resolve/{rev}/{name}'))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
meta['sources']+=rows;meta['fixed_revisions']=revisions
manifest.write_bytes((json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'fixed_revisions':revisions,'files':len(rows),'errors':[x for x in rows if 'error' in x]},ensure_ascii=False))
