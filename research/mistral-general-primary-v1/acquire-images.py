from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urljoin
import datetime,hashlib,json,requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
out=S/'blog-images';out.mkdir()
selection={'large2402':range(4),'large2407':range(1,11),'small3':range(2,9),'small31':[2],
 'medium3':range(2,5),'medium35':range(2,7),'small4':[2,3],'large4':range(1,31)}
jobs={};mappings=[]
for name,indices in selection.items():
 source=json.loads((S/(name+'-links.json')).read_bytes())
 for i in indices:
  im=source['images'][i];chosen=im['src']
  if im.get('srcset'):
   candidates=[p.strip().split() for p in im['srcset'].split(',')]
   chosen=max(candidates,key=lambda p:int(p[-1][:-1]))[0]
  url=urljoin(source['url'],chosen)
  if url not in jobs:jobs[url]={'page':name,'image_index':i,'path':(out/f'{name}-{i:02d}.webp').relative_to(R).as_posix(),'url':url,'alt':im.get('alt')}
  mappings.append({'page':name,'image_index':i,'path':jobs[url]['path'],'same_url_alias':(name,i)!=(jobs[url]['page'],jobs[url]['image_index'])})
def fetch(job):
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 response=s.get(job['url'],timeout=55);response.raise_for_status();b=response.content
 assert response.headers.get('Content-Type','').startswith('image/')
 with (R/job['path']).open('xb') as f:f.write(b)
 return dict(job,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),view_credit_from_download=0)
rows=[];errors=[]
with ThreadPoolExecutor(max_workers=4) as pool:
 pending={pool.submit(fetch,j):j for j in jobs.values()}
 for future in as_completed(pending):
  try:
   row=future.result();rows.append(row)
   with (D/'images-acquired.jsonl').open('a',encoding='utf8',newline='\n') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
  except Exception as e:errors.append({'job':pending[future],'error':repr(e)})
obj={'placements':mappings,'unique_images':len(rows),'aliases':sum(x['same_url_alias'] for x in mappings),'errors':errors,'view_credit':0}
with (D/'image-mapping.json').open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in obj.items() if k!='placements'}))
if errors:raise SystemExit(1)
