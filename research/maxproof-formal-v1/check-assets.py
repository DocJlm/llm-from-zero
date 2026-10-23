from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/144-proof-population'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=json.loads((D/'published-assets.json').read_text(encoding='utf8'));mapping=json.loads((D/'asset-mapping.json').read_text(encoding='utf8'))
for row in assets:assert sha(R/row['path'])==row['sha256'] and (R/row['path']).stat().st_size==row['bytes']
checksums=[]
for line in (A/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
 value,name=line.split('  ',1);assert sha(A/name)==value;checksums.append(name)
assert len(checksums)==len(assets)-1==127
original=R/'research/proof-population-online-v1/lab144-online-v1.zip';assert (A/'proof-population-v1.zip').read_bytes()==original.read_bytes()
with zipfile.ZipFile(original) as z:
 assert len(z.namelist())==121
 for name,target in mapping.items():assert z.read(name)==(A/target).read_bytes()
lab_rows=json.loads((R/'research/proof-population-online-v1/lab-file-index.json').read_text(encoding='utf8'))
for row in lab_rows:assert sha(R/row['path'])==row['sha256']
assert len(lab_rows)==136
cache=json.loads((R/'research/proof-population-core-v1/preservation-check.json').read_text(encoding='utf8'))['old_cache']
for group in cache:
 for row in json.loads((R/'research'/group['batch']/'cache-file-index.json').read_text(encoding='utf8')):assert sha(R/row['path'])==row['sha256']
assert sum(g['files_unchanged'] for g in cache)==1300
for source in ['research/maxproof-primary-v1/final-draft-source-lock.json','research/maxproof-outputs-v1/final-source-lock.json']:
 for row in json.loads((R/source).read_text(encoding='utf8')):assert sha(R/row['path'])==row['sha256']
result={'passed':True,'assets':len(assets),'checksums':len(checksums),'package_members':121,'package_bytes':original.stat().st_size,'package_sha256':sha(original),'Lab144_files_unchanged':136,'prior_cache_files_unchanged':1300,'new_upstream_downloads':0,'new_neural_training_runs':0}
with (D/'asset-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
print(result)
