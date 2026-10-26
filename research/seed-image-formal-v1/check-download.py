from pathlib import Path, PurePosixPath
import hashlib,io,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
expected=json.loads((D/'package-check.json').read_bytes());sha=expected['sha256']
paths=[expected['path'],'docs/public/labs/seed-image/seed-image-v1.zip','docs/.vitepress/dist/labs/seed-image/seed-image-v1.zip',
       'output/playwright/seed-image-formal-v1/downloaded-seed-image.zip',
       'output/playwright/seed-image-formal-v1/downloaded-seed-image-v2.zip']
rows=[]
for rel in paths:
    raw=(R/rel).read_bytes();h=hashlib.sha256(raw).hexdigest();assert h==sha and len(raw)==35516
    rows.append({'path':rel,'bytes':len(raw),'sha256':h})
url='http://127.0.0.1:4226/llm-from-zero/labs/seed-image/seed-image-v1.zip'
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=30) as response:
    raw=response.read();http={'url':url,'status':response.status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
assert http['status']==200 and http['sha256']==sha
with (D/'http-downloaded-seed-image-v1.zip').open('xb') as f:f.write(raw)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    names=z.namelist();assert len(names)==len(set(names))==20
    assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and '\\' not in n for n in names)
    m=json.loads(z.read('package-manifest.json'));assert len(m['files'])==19
    assert set(m['files'])==set(names)-{'package-manifest.json'}
    for name,row in m['files'].items():
        b=z.read(name);assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
out={'passed':True,'files':rows,'http':http,'zip_members':20,'manifest_members_checked':19,'isolated_restore_previously_verified':True}
with (D/'download-check.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps({'passed':True,'identical_files':5,'http_status':200,'members':20,'sha256':sha}))
