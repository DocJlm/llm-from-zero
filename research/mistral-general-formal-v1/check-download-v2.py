from pathlib import Path,PurePosixPath
import hashlib,json,urllib.request,zipfile,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
label=sys.argv[1];assert label in ['v1-corrected','v2']
production='production-v1' if label=='v1-corrected' else 'production-v2'
source=R/'research/revision-ledger-cpu-v1/package-v1/revision-ledger-v1.zip'
paths=[source,R/'docs/public/labs/revision-ledger/revision-ledger-v1.zip',R/'docs/.vitepress/dist/labs/revision-ledger/revision-ledger-v1.zip',R/f'output/playwright/mistral-general-formal-v1/{production}/downloaded-revision-ledger-v1.zip']
url='http://127.0.0.1:4234/llm-from-zero/labs/revision-ledger/revision-ledger-v1.zip'
request=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with request.open(url,timeout=30) as response:
 assert response.status==200;data=response.read()
p=D/f'http-downloaded-revision-ledger-{label}.zip'
with p.open('xb') as f:f.write(data)
paths.append(p);rows=[];prefix='revision-ledger-v1/'
for p in paths:
 b=p.read_bytes();sha=hashlib.sha256(b).hexdigest();assert len(b)==2991762 and sha=='d4cf2e4c8230cc9e3700a8f151becbe96e63ea8daf31ab13592e2ebf2864ff93'
 with zipfile.ZipFile(p) as z:
  assert len(z.namelist())==21 and len(set(z.namelist()))==21 and z.testzip() is None
  meta=json.loads(z.read(prefix+'package-manifest.json'));assert meta['version']=='revision-ledger-v1' and len(meta['files'])==20
  assert set(z.namelist())=={prefix+x['path'] for x in meta['files']}|{prefix+'package-manifest.json'}
  for identity in meta['files']:
   name=identity['path'];assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
   value=z.read(prefix+name);assert len(value)==identity['bytes'] and hashlib.sha256(value).hexdigest()==identity['sha256']
   assert value==(R/'labs/162-revision-ledger'/name).read_bytes()
 rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':sha,'members':21})
result={'passed':True,'HTTP_url':url,'HTTP_status':200,'copies':rows,'real_browser_download_present':True,'all_members_verified_against_manifest_and_lab':True,'isolated_rerun_credit':'Reused unchanged Lab162 package acceptance; no extra training claim.'}
with (D/f'download-check-{label}.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'copies':len(rows),'members':21,'bytes':2991762}))
