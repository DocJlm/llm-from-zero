from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import datetime,hashlib,json,requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
selection=json.loads((D/'code-selection.json').read_bytes())
def session():
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'};return s
def fetch(job):
 namespace,meta,item=job;url='https://raw.githubusercontent.com/'+meta['repository']+'/'+meta['revision']+'/'+item['path']
 resp=session().get(url,timeout=55);resp.raise_for_status();b=resp.content
 assert len(b)==item['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==item['blob_sha']
 p=S/namespace/item['path'];p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 return {'repository':meta['repository'],'revision':meta['revision'],'tag':meta['tag'],'repository_path':item['path'],
  'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'blob_sha':item['blob_sha'],
  'lines':len(b.decode('utf8').splitlines()),'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':'unread'}
jobs=[(namespace,meta,item) for namespace,meta in selection.items() for item in meta['files']]
rows=[];errors=[]
with ThreadPoolExecutor(max_workers=4) as pool:
 pending={pool.submit(fetch,j):j for j in jobs}
 for future in as_completed(pending):
  try:rows.append(future.result())
  except Exception as e:errors.append({'job':pending[future],'error':repr(e)})
with (D/'code-acquired.json').open('x',encoding='utf8',newline='\n') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'code-acquisition-status.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'errors':errors,'files':len(rows),'reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps([{'path':x['repository_path'],'lines':x['lines']} for x in rows]));print(json.dumps({'errors':errors}))
if errors:raise SystemExit(1)
