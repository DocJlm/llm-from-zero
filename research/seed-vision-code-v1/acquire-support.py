from pathlib import Path
from urllib.request import build_opener,ProxyHandler,Request
import hashlib,json,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
REV='a2fa77dd8caeefc41e6607ae0ec17408d3f4ee9f'
tree=json.loads((R/'.references/seed-vision-primary-v1/code/bagel/tree.json').read_bytes())
by_path={x['path']:x for x in tree['tree']};rows=[]
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
for rel in ['data/interleave_datasets/interleave_t2i_dataset.py','train/fsdp_utils.py']:
    e=by_path[rel];url=f'https://raw.githubusercontent.com/ByteDance-Seed/Bagel/{REV}/{rel}'
    with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:raw=response.read()
    blob=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest();assert blob==e['sha'] and len(raw)==e['size']
    p=C/'code'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    rows.append({'path':p.relative_to(R).as_posix(),'upstream_path':rel,'url':url,'git_commit':REV,
                 'git_blob_sha1':blob,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                 'lines':len(raw.decode('utf-8').splitlines()),'reading_at_acquisition':'unread'})
with (D/'acquisition-support.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,'new_reading_credit':0},f,indent=2);f.write('\n')
print(json.dumps({'acquired':[(x['upstream_path'],x['lines']) for x in rows],'new_reading_credit':0}))
