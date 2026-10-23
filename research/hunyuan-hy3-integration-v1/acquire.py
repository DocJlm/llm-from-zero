from pathlib import Path
import urllib.request,hashlib,json,concurrent.futures
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-integration-v1'
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists(),p
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-reading/1.0','Accept-Encoding':'identity'}),timeout=60) as res:data=res.read(32*1024*1024+1);status=res.status;mime=res.headers.get('Content-Type')
  assert len(data)<=32*1024*1024;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'reading':'fetch_failed'}
def batch(targets):
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 for x in rows:print(json.dumps({k:x[k] for k in ['path','status','bytes','error'] if k in x},ensure_ascii=False),flush=True)
 return rows
