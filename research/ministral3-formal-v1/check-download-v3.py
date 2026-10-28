from pathlib import Path
import hashlib,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
source=R/'research/shop-count-cpu-v1/package-v1/shop-count-v1.zip'
paths=[source,R/'docs/public/labs/shop-count/shop-count-v1.zip',R/'docs/.vitepress/dist/labs/shop-count/shop-count-v1.zip',
 R/'output/playwright/ministral3-formal-v1/final-v3/downloaded-shop-count-v3.zip']
url='http://127.0.0.1:4232/llm-from-zero/labs/shop-count/shop-count-v1.zip'
request=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with request.open(url,timeout=30) as response:
 assert response.status==200;data=response.read();headers=dict(response.headers)
p=D/'http-downloaded-shop-count-v3.zip'
with p.open('xb') as f:f.write(data)
paths.append(p);rows=[]
for p in paths:
 b=p.read_bytes();sha=hashlib.sha256(b).hexdigest();assert len(b)==597664 and sha=='a522f09d94d45a477a24978428c234666ce45b5a4d8df53dccf1177410c533d6'
 with zipfile.ZipFile(p) as z:
  assert len(z.namelist())==23 and z.testzip() is None
  meta=json.loads(z.read('package-manifest.json'))
  for name,identity in meta['files'].items():
   value=z.read(name);assert len(value)==identity['bytes'] and hashlib.sha256(value).hexdigest()==identity['sha256']
 rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':sha,'members':23})
result={'passed':True,'HTTP_url':url,'HTTP_status':200,'copies':rows,'real_browser_download_present':True,'all_members_verified':True,
 'isolated_rerun_credit':'Reused unchanged Lab161 package acceptance; no extra training claim.'}
with (D/'download-check-v3.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'copies':len(rows),'members':23,'bytes':597664}))
