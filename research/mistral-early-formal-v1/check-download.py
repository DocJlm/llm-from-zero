from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
paths=['research/label-window-cpu-v1/package-v1/label-window-v1.zip','docs/public/labs/label-window/label-window-v1.zip',
 'docs/.vitepress/dist/labs/label-window/label-window-v1.zip','output/playwright/mistral-early-formal-v1/downloaded-label-window-v1.zip']
expected='646fa822b817542a14266069b3506786fcd9ec727421751556fdb0a45057d9df';records=[]
for rel in paths:
 b=(R/rel).read_bytes();h=hashlib.sha256(b).hexdigest();assert h==expected and len(b)==523217
 records.append({'path':rel,'bytes':len(b),'sha256':h})
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open('http://127.0.0.1:4231/llm-from-zero/labs/label-window/label-window-v1.zip',timeout=20) as response:
 b=response.read();assert response.status==200;content_type=response.headers.get('Content-Type')
assert len(b)==523217 and hashlib.sha256(b).hexdigest()==expected
with (D/'http-downloaded-label-window.zip').open('xb') as f:f.write(b)
result={'passed':True,'files':records,'HTTP_status':200,'HTTP_content_type':content_type,'HTTP_sha256':expected,
 'all_five_copies_equal':True,'isolated_package_prior_evidence':'research/label-window-cpu-v1/package-check.json'}
with (D/'download-check.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(json.dumps(result))
