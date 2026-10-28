from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
selection=json.loads((D/'code-selection.json').read_bytes());base=S/'transformers';base.mkdir()
def fetch(item):
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 url='https://raw.githubusercontent.com/'+selection['repository']+'/'+selection['revision']+'/'+item['path']
 resp=s.get(url,timeout=60);resp.raise_for_status();b=resp.content
 assert len(b)==item['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==item['blob_sha']
 p=base/item['path'];p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 return {'repository':selection['repository'],'revision':selection['revision'],'tag':selection['tag'],'repository_path':item['path'],
  'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'blob_sha':item['blob_sha'],
  'lines':len(b.decode('utf8').splitlines()),'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state_at_acquisition':'unread'}
with ThreadPoolExecutor(max_workers=4) as pool:items=list(pool.map(fetch,selection['files']))
with (D/'code-acquired.json').open('x',encoding='utf8',newline='\n') as f:json.dump(items,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps([{'path':x['repository_path'],'lines':x['lines']} for x in items]))
