from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;A=R/'docs/public/labs/155-doorway-world'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));base='http://127.0.0.1:4215/llm-from-zero'
spec=json.loads((D/'assets.json').read_text('utf8'))
def verify(row):
    url=base+'/labs/155-doorway-world/'+row['path']
    with opener.open(url,timeout=30) as r:raw=r.read();status=r.status;mime=r.headers.get_content_type()
    assert status==200 and len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],row['path']
    if row['path'].endswith('.png'):assert mime=='image/png'
    return {'path':row['path'],'bytes':len(raw),'sha256':row['sha256'],'HTTP':status,'content_type':mime}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(verify,spec['assets']))
with opener.open(base+'/labs/155-doorway-world/SHA256SUMS.txt') as r:raw=r.read()
assert raw==(A/'SHA256SUMS.txt').read_bytes()
pages=[]
for slug in ['models/hunyuan-world','papers/hunyuan-world1','papers/worldmirror','papers/worldplay','papers/hunyuan-world2','labs/doorway-world']:
    with opener.open(base+'/zh-cn/'+slug,timeout=30) as r:raw=r.read();assert r.status==200
    text=raw.decode('utf8');assert 'katex-error' not in text and '<h1' in text and '世界' in text
    pages.append({'path':slug,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'HTTP':200})
result={'passed':True,'locked_assets_checked':len(rows),'SHA256SUMS_checked':True,'formal_pages':pages,'rows':rows}
(D/'served-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'assets':len(rows),'pages':len(pages),'checksum_file':True}))
