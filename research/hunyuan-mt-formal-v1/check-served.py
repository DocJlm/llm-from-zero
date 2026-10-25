from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
manifest=json.loads((D/'assets.json').read_text('utf8'));checked=[]
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for row in manifest['assets']:
 url='http://127.0.0.1:4216/llm-from-zero/'+row['path'].removeprefix('docs/public/')
 with opener.open(url,timeout=45) as r:
  raw=r.read();assert r.status==200
 assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],url
 checked.append({'url':url,'bytes':len(raw),'sha256':row['sha256']})
result={'passed':True,'assets_checked':len(checked),'checks':checked}
(D/'served-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'assets':len(checked)}))
