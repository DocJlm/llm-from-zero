"""Fetch only the fixed companion files needed for adopted claims."""
from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];C=R/'.references/glm130b-primary-v1';P=R/'research/manifests/glm130b-primary-v1.json'
m=json.loads(P.read_text(encoding='utf-8'));revision=m['revision']
paths=['MODEL_LICENSE','LICENSE','configs/model_glm_130b.sh','configs/model_glm_130b_int4.sh','docs/quantization.md','docs/low-resource-inference.md','docs/inference-with-fastertransformer.md','logs/README.md','logs/main-log.md','logs/main-log-en.md','initialize.py','quantization/__init__.py','quantization/functional.py','quantization/layers.py']
def fetch(name):
 p=C/'repo'/name;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);url=f'https://raw.githubusercontent.com/zai-org/GLM-130B/{revision}/{name}'
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading'}),timeout=45) as r:b=r.read();status=r.status;final=r.url
  p.write_bytes(b);return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'reading_state':'acquired_not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading_state':'unavailable_not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for record in pool.map(fetch,paths):m['sources'].append(record);P.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'requested':len(paths),'errors':[x for x in m['sources'] if 'error' in x]},ensure_ascii=False))
