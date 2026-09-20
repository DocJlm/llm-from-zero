import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
manifest=ROOT/'research/manifests/merging-primary-task-arithmetic-v3.json'
data=json.loads(manifest.read_text(encoding='utf-8'))
rows=list(data['sources'].values())+[item[k] for item in data['pages'] for k in ('text','image')]
for row in rows:
    path=ROOT/row['path']; assert path.stat().st_size==row['bytes'] and hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
assert data['version']=='2212.04089v3' and len(data['pages'])==31
record={'status':'all64_acquired_source_files_verified_not_yet_read','manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'pdf_sha256':data['sources']['pdf']['sha256'],'version':data['version'],'version_date':data['version_date'],'pages':31,'verified_files':len(rows)}
out=ROOT/'research/manifests/task-arithmetic-primary-snapshot-verification.json'
with out.open('x',encoding='utf-8') as stream:json.dump(record,stream,ensure_ascii=False,indent=2)
print(json.dumps(record))
