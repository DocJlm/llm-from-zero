from pathlib import Path
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json
import requests
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name;out=S/'blog-images';out.mkdir()
jobs=[]
for name,count in [('mixtral22-blog',4),('nemo-blog',4),('ministral2410-blog',5),('mistral3-blog',4)]:
 source=json.loads((S/(name+'-links.json')).read_bytes())
 images=[x for x in source['images'] if x.get('alt') and x.get('srcset') and x['alt'] not in ['More to come']]
 assert len(images)==count
 for i,x in enumerate(images,1):
  candidates=[part.strip().split() for part in x['srcset'].split(',')]
  chosen=max(candidates,key=lambda p:int(p[-1][:-1]))[0]
  jobs.append((name,i,x['alt'],urljoin(source['url'],chosen)))
def fetch(job):
 name,i,alt,url=job;s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 response=s.get(url,timeout=60);response.raise_for_status();b=response.content;assert response.headers.get('Content-Type','').startswith('image/')
 p=out/f'{name}-{i:02d}.webp'
 with p.open('xb') as f:f.write(b)
 return {'page':name,'image_number':i,'alt':alt,'url':url,'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
  'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'viewed_by_downloading':False}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,jobs))
with (D/'images-acquired.json').open('x',encoding='utf8') as f:json.dump(rows,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'images':len(rows),'view_credit':0}))
