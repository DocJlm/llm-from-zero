from pathlib import Path
import hashlib,io,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
expected='0d6642338a6c253463b7aaebd3832108253826cecb6bd04e539b6aab19e0a642'
paths=['research/seed-prover-companion-v1/package-v2/proof-search-v1.zip',
 'docs/public/labs/proof-search/proof-search-v1.zip',
 'docs/.vitepress/dist/labs/proof-search/proof-search-v1.zip',
 'output/playwright/seed-prover-formal-v1/downloaded-proof-search-final.zip']
rows=[]
for path in paths:
    raw=(R/path).read_bytes();h=hashlib.sha256(raw).hexdigest();assert h==expected
    rows.append({'path':path,'bytes':len(raw),'sha256':h})
url='http://127.0.0.1:4224/llm-from-zero/labs/proof-search/proof-search-v1.zip'
with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=30) as response:
    raw=response.read();http={'url':url,'status':response.status,'content_type':response.headers.get('Content-Type'),
                            'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
assert http['status']==200 and http['sha256']==expected
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert len(z.namelist())==37 and 'LICENSE.md' in z.namelist()
    manifest=json.loads(z.read('package-manifest.json'))
    for name,row in manifest['files'].items():
        content=z.read(name);assert len(content)==row['bytes'] and hashlib.sha256(content).hexdigest()==row['sha256']
out={'passed':True,'files':rows,'http':http,'zip_members':37,'manifest_members_checked':36,'canonical_package_v2':True}
with (D/'download-check-v2.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'identical_files':4,'http_status':200,'zip_members':37,'sha256':expected}))
