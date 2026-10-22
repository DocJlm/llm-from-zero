from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,time,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'})
 try:
  with urllib.request.urlopen(req,timeout=60) as r:b=r.read();status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
targets=[
 ('abstract.html','https://arxiv.org/abs/2501.08313v1'),
 ('paper.pdf','https://arxiv.org/pdf/2501.08313v1'),
 ('paper.html','https://arxiv.org/html/2501.08313v1'),
 ('github-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-01/commits/main'),
 ('hf-text-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-Text-01'),
 ('hf-vl-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-VL-01')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
meta={'date':'2026-10-23','paper_version':'2501.08313v1','parent_commit':json.loads((D/'start.json').read_bytes())['parent_commit'],'sources':rows,'read_status':'not_read','upstream_execution':False}
p=R/'research/manifests/minimax01-primary-v1.json';assert not p.exists();p.write_bytes((json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(rows,ensure_ascii=False))
