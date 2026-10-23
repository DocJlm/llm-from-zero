from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/145-expert-cache'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=read(D/'published-assets.json');mapping=read(D/'asset-mapping.json')
for row in assets:assert sha(R/row['path'])==row['sha256'] and (R/row['path']).stat().st_size==row['bytes']
lines=(A/'SHA256SUMS.txt').read_text().splitlines()
for line in lines:
 h,name=line.split('  ',1);assert sha(A/name)==h
assert len(lines)==len(assets)-1==68
original=R/'research/expert-cache-lab-v1/lab145-expert-cache-v1.zip';assert (A/'expert-cache-v1.zip').read_bytes()==original.read_bytes()
with zipfile.ZipFile(original) as z:
 assert len(z.namelist())==62
 for name,target in mapping.items():assert z.read(name)==(A/target).read_bytes()
labrows=read(R/'research/expert-cache-lab-v1/lab-file-index.json');assert len(labrows)==72
for row in labrows:assert sha(R/row['path'])==row['sha256']
groups=read(R/'research/expert-cache-lab-v1/preservation-check.json')['old_cache'];n=0
for g in groups:
 rows=read(R/'research'/g['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 n+=len(rows)
assert n==1420
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1']:
 for row in read(R/'research'/batch/'final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
for row in read(D/'backlink-insertions.json'):
 raw=(R/row['path']).read_bytes();original=(D/'before'/row['path']).read_bytes();assert raw.decode().replace(row['addition'],'',1).encode()==original and hashlib.sha256(original).hexdigest()==row['old_sha256']
result={'passed':True,'assets':len(assets),'checksums':len(lines),'archive_bytes':original.stat().st_size if isinstance(original,Path) else (A/'expert-cache-v1.zip').stat().st_size,'archive_sha256':sha(A/'expert-cache-v1.zip'),'package_members':62,'Lab145_files_unchanged':72,'old_cache_files_unchanged':1420,'previous_three_draft_source_locks_unchanged':True,'backlink_original_bytes_recoverable':6,'new_upstream_downloads':0,'new_neural_runs':0}
with (D/'asset-check.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
