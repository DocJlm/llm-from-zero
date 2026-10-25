from pathlib import Path
import hashlib,json,sys,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;sys.path.insert(0,str(R/'labs/157-warehouse-route'))
from route_io import write_json
origin='http://127.0.0.1:4217/llm-from-zero';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));rows=[]
for slug in ['models/seed-thinking','papers/seed-thinking','labs/warehouse-route']:
    with opener.open(origin+'/zh-cn/'+slug,timeout=30) as response:raw=response.read();status=response.status
    text=raw.decode('utf8');assert status==200 and 'Seed' in text and '<h1' in text and 'data-seed-' in text
    rows.append({'path':slug,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
assets=json.loads((D/'assets.json').read_text(encoding='utf8'))['assets']
for item in assets:
    with opener.open(origin+item['url'],timeout=30) as response:raw=response.read();status=response.status
    assert status==200 and hashlib.sha256(raw).hexdigest()==item['sha256'],item['url']
write_json(D/'served-check.json',{'pages':rows,'assets_verified':len(assets),'unexpected_statuses':0});print({'pages':len(rows),'assets':len(assets)})
