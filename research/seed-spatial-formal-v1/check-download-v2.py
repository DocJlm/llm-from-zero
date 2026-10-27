from pathlib import Path,PurePosixPath
import hashlib,json,io,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
expected=json.loads((D/'package-check-v4.json').read_bytes());sha=expected['sha256']
paths=[expected['path'],'docs/public/labs/seed-spatial/seed-spatial-v1.zip','docs/.vitepress/dist/labs/seed-spatial/seed-spatial-v1.zip','output/playwright/seed-spatial-formal-v1/downloaded-seed-spatial-v3.zip']
rows=[]
for rel in paths:
    b=(R/rel).read_bytes();h=hashlib.sha256(b).hexdigest();assert h==sha and len(b)==expected['bytes'];rows.append({'path':rel,'bytes':len(b),'sha256':h})
url='http://127.0.0.1:4230/llm-from-zero/labs/seed-spatial/seed-spatial-v1.zip'
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=30) as response:
    b=response.read();http={'url':url,'status':response.status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert http['status']==200 and http['sha256']==sha
with (D/'http-downloaded-seed-spatial-v3.zip').open('xb') as f:f.write(b)
with zipfile.ZipFile(io.BytesIO(b)) as z:
    names=z.namelist();assert len(names)==len(set(names))==17
    assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and '\\' not in n for n in names)
    m=json.loads(z.read('package-manifest.json'));assert set(m['files'])==set(names)-{'package-manifest.json'}
    for n,row in m['files'].items():
        raw=z.read(n);assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
out={'passed':True,'files':rows,'http':http,'zip_members':17,'manifest_members_checked':16,'isolated_restore_previously_verified':True}
with (D/'download-check-v2.json').open('x',encoding='utf8') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps({'passed':True,'identical_files':4,'http_status':200,'sha256':sha}))
