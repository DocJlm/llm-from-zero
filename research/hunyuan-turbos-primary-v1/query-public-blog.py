from pathlib import Path
import urllib.request,json,gzip,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
url='https://api.hunyuan.tencent.com/api/blog/publicList';payload={'pageNum':1,'pageSize':50,'renderType':0}
request=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Language':'zh','X-Source':'web'},method='POST')
with urllib.request.urlopen(request,timeout=30) as res:data=res.read(5*1024*1024);encoding=res.headers.get('Content-Encoding');status=res.status
if data.startswith(b'\x1f\x8b'):data=gzip.decompress(data)
obj=json.loads(data);p=C/'discovery/public-list-1.json';assert not p.exists();p.write_bytes(data)
(D/'public-list-query.json').write_text(json.dumps({'url':url,'method':'POST','purpose':'Public reader list, read-only endpoint identified in official UI bundle','request':payload,'status':status,'content_encoding':encoding,'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'reading':'metadata_only'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(obj,ensure_ascii=False)[:15000])
