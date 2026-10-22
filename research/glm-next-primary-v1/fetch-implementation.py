"""Fetch explicitly scoped public primary sources, never execute upstream code."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];C=R/'.references/glm-next-primary-v1';M=R/'research/manifests/glm-next-primary-v1.json'
tasks=[('sglang/pr-26312.json','https://api.github.com/repos/sgl-project/sglang/pulls/26312'),('sglang/pr-26312-files.json','https://api.github.com/repos/sgl-project/sglang/pulls/26312/files?per_page=100'),('transformers/tag-v5.12.0.json','https://api.github.com/repos/huggingface/transformers/git/ref/tags/v5.12.0'),('indexshare/abstract.html','https://arxiv.org/abs/2603.12201')]
def fetch(pair):
 name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=45) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'url':url,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,tasks))
m=json.loads(M.read_bytes());m['sources']+=rows;M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(rows,ensure_ascii=False))
