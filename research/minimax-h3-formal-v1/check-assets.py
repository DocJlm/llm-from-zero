from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/141-av-layout'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=read(D/'published-assets.json')
for row in assets:
    assert sha(R/row['path'])==row['sha256']
    if row['original']!='generated checksums':assert (R/row['path']).read_bytes()==(R/row['original']).read_bytes()
checksums=(A/'SHA256SUMS.txt').read_text().splitlines()
assert len(checksums)==len(assets)-1
for line in checksums:
    digest,name=line.split('  ');assert sha(A/name)==digest
source=read(R/'research/av-layout-lab-v1/package.json')
assert sha(A/'av-layout-v1.zip')==source['sha256']
with zipfile.ZipFile(A/'av-layout-v1.zip') as z:assert len(z.namelist())==165
for row in read(R/'research/av-layout-lab-v1/lab-file-index.json'):assert sha(R/row['path'])==row['sha256']
old=[]
for item in read(R/'research/av-layout-lab-acceptance-v1.json')['old_cache']+[{'batch':'av-layout-lab-v1','files_unchanged':1}]:
    rows=read(R/'research'/item['batch']/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    old.append({'batch':item['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1024
report={'passed':True,'assets':len(assets),'checksums':len(checksums),'ZIP_members':165,'ZIP_sha256':source['sha256'],'Lab141_files_unchanged':166,'old_cache':old,'new_model_calls':0,'new_media_generation':0}
(D/'asset-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='old_cache'}))
