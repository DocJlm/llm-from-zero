from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reference_url_evidence import url_fields
import urllib.request,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as response:data=response.read(20*1024*1024+1);status=response.status;final=response.url;mime=response.headers.get('Content-Type')
  assert len(data)<=20*1024*1024,'Reference exceeded20MiB';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),**url_fields(url=url, final_url=final),'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),**url_fields(url=url),'error':type(e).__name__,'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
def save(name,x):
 with (D/name).open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
if __name__=='__main__':
 repos={'TurboS':'Tencent-Hunyuan/Hunyuan-TurboS','TurboS3':'Tencent-Hunyuan/Hunyuan-TurboS3','T1':'Tencent/llm.hunyuan.T1'}
 rows=batch([(name+'/head.json','https://api.github.com/repos/'+repo+'/commits/main') for name,repo in repos.items()]);save('acquisition-heads.json',rows)
 revisions={name:json.loads((C/name/'head.json').read_bytes())['sha'] for name in repos if (C/name/'head.json').exists()};targets=[]
 for name,h in revisions.items():
  targets.extend([(name+'/tree.json','https://api.github.com/repos/'+repos[name]+'/git/trees/'+h+'?recursive=1'),(name+'/README.md','https://raw.githubusercontent.com/'+repos[name]+'/'+h+'/README.md')])
  if name in ['TurboS','TurboS3']:targets.append((name+'/report-github.pdf','https://raw.githubusercontent.com/'+repos[name]+'/'+h+'/Hunyuan-Turbos_Report.pdf'))
 targets.extend([('TurboS/arxiv-v3.html','https://arxiv.org/abs/2505.15431v3'),('TurboS/report-arxiv-v3.pdf','https://arxiv.org/pdf/2505.15431v3'),('TurboS/report-arxiv-v1.pdf','https://arxiv.org/pdf/2505.15431v1'),('official/release-history.html','https://cloud.tencent.com/document/product/1729/97765'),('official/retirement.html','https://cloud.tencent.com/document/product/1729/131925')])
 rows+=batch(targets);save('acquisition-primary.json',{'repositories':{name:{'repo':repos[name],'revision':h} for name,h in revisions.items()},'sources':rows,'weights_downloaded':False,'code_executed':False})
 inventory={name:json.loads((C/name/'tree.json').read_bytes()) for name in revisions if (C/name/'tree.json').exists()};save('repository-inventory.json',inventory);print(json.dumps({'repositories':revisions,'files':len(rows),'failures':sum('error' in x for x in rows)},ensure_ascii=False))
