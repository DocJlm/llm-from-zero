from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request,urllib.error
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-speech-primary-v1'
def fetch(pair):
 name,url=pair;p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as r:
   data=r.read(16*1024*1024+1);status=r.status;final=r.url.split('?')[0];mime=r.headers.get('Content-Type')
  assert len(data)<=16*1024*1024
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
  return {'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'mime':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'state_when_acquired':'not_read'}
 except urllib.error.HTTPError as e:return {'path':p.relative_to(R).as_posix(),'url':url,'status':e.code,'error':str(e),'state_when_acquired':'failed'}
 except Exception as e:return {'path':p.relative_to(R).as_posix(),'url':url,'error':str(e),'state_when_acquired':'failed'}
def batch(targets,label):
 assert not (D/(label+'.json')).exists()
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
 (D/(label+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps([{k:v for k,v in x.items() if k in ['path','status','bytes','error']} for x in rows],ensure_ascii=False));return rows
