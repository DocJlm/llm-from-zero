from pathlib import Path
import hashlib,io,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
expected=json.loads((D/'package-check-v2.json').read_bytes());sha=expected['sha256']
paths=[expected['path'],'docs/public/labs/seed-vision/seed-vision-v1.zip','docs/.vitepress/dist/labs/seed-vision/seed-vision-v1.zip',
       'output/playwright/seed-vision-formal-v1/downloaded-seed-vision-v2.zip']
rows=[]
for rel in paths:
    b=(R/rel).read_bytes();h=hashlib.sha256(b).hexdigest();assert h==sha
    rows.append({'path':rel,'bytes':len(b),'sha256':h})
url='http://127.0.0.1:4225/llm-from-zero/labs/seed-vision/seed-vision-v1.zip'
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=30) as response:
    raw=response.read();http={'url':url,'status':response.status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
assert http['status']==200 and http['sha256']==sha
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert len(z.namelist())==12
    m=json.loads(z.read('package-manifest.json'))
    for name,row in m['files'].items():
        b=z.read(name);assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
out={'passed':True,'files':rows,'http':http,'zip_members':12,'manifest_members_checked':11,'isolated_restore_previously_verified':True}
with (D/'download-check-v2.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps({'passed':True,'identical_files':4,'http_status':200,'members':12,'sha256':sha}))
