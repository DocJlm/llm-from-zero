from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-intake-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'})
 try:
  with urllib.request.urlopen(req,timeout=45) as r:b=r.read();status=r.status;final=r.url;mime=r.headers.get('Content-Type')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
def main():
 targets=[('organization.json','https://api.github.com/orgs/Tencent-Hunyuan/repos?per_page=100&type=public&sort=full_name'),('large/abstract-v3.html','https://arxiv.org/abs/2411.02265v3'),('large/paper-v3.pdf','https://arxiv.org/pdf/2411.02265v3'),('large/paper-v3.html','https://arxiv.org/html/2411.02265v3'),('large/github-head.json','https://api.github.com/repos/Tencent-Hunyuan/Tencent-Hunyuan-Large/commits/main'),('large/hf-base-meta.json','https://huggingface.co/api/models/tencent/Hunyuan-A52B-Pretrain'),('large/hf-instruct-meta.json','https://huggingface.co/api/models/tencent/Hunyuan-A52B-Instruct')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 manifest={'date':'2026-10-23','parent_commit':json.loads((D/'start.json').read_bytes())['parent_commit'],'paper_version':'2411.02265v3','sources':rows,'upstream_execution':False,'read_status':'acquired_not_read'}
 (R/'research/manifests/hunyuan-intake-v1.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False),flush=True)
 if (C/'organization.json').exists():
  data=json.loads((C/'organization.json').read_bytes());assert len(data)<100,'Pagination required';print('REPOSITORIES',len(data))
  for r in data:print(r['full_name'],r.get('description'))
if __name__=='__main__':main()
