from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import concurrent.futures,json,hashlib,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
items=[]
for slug in ['liveinterpret-blog','seed-audio-blog','seeduplex-blog']:
    rows=json.loads((C/'pages'/(slug+'-media.json')).read_bytes())
    images=[r for r in rows if r['tag']=='img' and '/user-upload/' in r.get('src','')]
    for i,r in enumerate(images,1):items.append((slug,i,r['src']))
assert len(items)==8
def fetch(item):
    slug,i,url=item
    with build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'})).open(Request(url,headers={'User-Agent':'llm-from-zero-primary-audit'}),timeout=55) as response:raw=response.read()
    path=C/'charts'/f'{slug}-{i}{Path(url).suffix}';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    return {'path':path.relative_to(R).as_posix(),'url':url,'kind':'original_static_chart','source':slug,'figure':i,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_state_at_acquisition':'unviewed'}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,items))
with (D/'chart-acquisition.json').open('x',encoding='utf8') as f:json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,'dynamic_media_downloaded':False},f,indent=2);f.write('\n')
print(json.dumps({'charts_cached':len(rows),'viewing_credit':0}))
