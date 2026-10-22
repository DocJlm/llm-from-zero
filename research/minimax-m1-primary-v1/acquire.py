from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
targets=[('abstract.html','https://arxiv.org/abs/2506.13585v1'),('paper.pdf','https://arxiv.org/pdf/2506.13585v1'),('paper.html','https://arxiv.org/html/2506.13585v1'),('github-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-M1/commits/main'),('hf-40k-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M1-40k'),('hf-80k-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-M1-80k')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
report={'date':'2026-10-23','paper_version':'2506.13585v1','parent_commit':json.loads((D/'start.json').read_bytes())['parent_commit'],'sources':rows,'read_status':'not_read','upstream_execution':False}
(R/'research/manifests/minimax-m1-primary-v1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(rows,ensure_ascii=False))
