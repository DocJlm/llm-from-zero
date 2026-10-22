"""Acquire bounded primary inputs; none is marked read merely by acquisition."""
from pathlib import Path
import concurrent.futures,hashlib,json,subprocess,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm-next-primary-v1';D=R/'research/glm-next-primary-v1';M=R/'research/manifests/glm-next-primary-v1.json'
C.mkdir(exist_ok=False);D.mkdir(exist_ok=False)
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 p=D/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
sources=[('bebop-v1/abstract.html','https://arxiv.org/abs/2606.12370v1'),('bebop-v1/paper.pdf','https://arxiv.org/pdf/2606.12370v1')]
sources += [(f'blogs/{name}.html',f'https://z.ai/blog/{name}') for name in ['glm-5.1','glm-5.2','glm-5.3','glm-5.3-flash']]
sources += [(f'hf/{name}/metadata.json',f'https://huggingface.co/api/models/zai-org/{name}?blobs=true') for name in ['GLM-5.1','GLM-5.2']]
m={'date':'2026-10-22','parent_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip(),'sources':[],'weights_downloaded':0,'upstream_code_executed':False,'reading_status':'acquisition_only'}
def fetch(pair):
 name,url=pair;p=C/name;p.parent.mkdir(parents=True,exist_ok=True)
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-research'}),timeout=60) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'unavailable_not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,sources):m['sources'].append(row);M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(m['sources'],ensure_ascii=False))
