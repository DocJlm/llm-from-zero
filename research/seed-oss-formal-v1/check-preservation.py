from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
labs={}
for stage in ['two-counter-run-v1','warehouse-route-queue-v1']:
 files=read(R/'research'/stage/'lab-source-lock.json')['files']
 for f in files:assert sha(R/f['path'])==f['sha256'],f['path']
 labs[stage]=len(files)
source_count=0
for rel,key in [('seed-intake-v1','source_locks'),('seed-rl-adoption-v1','sources_and_derived_files'),('warehouse-route-core-v1','sources'),('warehouse-route-queue-v1','sources'),('seed-formal-v1','new_partial_API_sources'),('seed-oss-primary-v1','sources'),('two-counter-core-v1','sources')]:
 for f in read(R/'research/manifests'/f'{rel}.json')[key]:assert sha(R/f['path'])==f['sha256'];source_count+=1
for rel in ['research/seed-oss-primary-v1/candidates/model-seed-oss.md','research/seed-oss-primary-v1/candidates/paper-seed-oss.md','research/seed-oss-primary-v1/experiment-design.md','package.json','package-lock.json']:
 assert (R/rel).read_bytes()==subprocess.check_output(['git','show','HEAD:'+rel],cwd=R),rel
for p in (D/'before').rglob('*'):
 if p.is_file():
  rel=p.relative_to(D/'before').as_posix();assert p.read_bytes()==subprocess.check_output(['git','show','HEAD:'+rel],cwd=R),rel
out={'passed':True,'preserved_lab_files':labs,'prior_source_records':source_count,'candidates_design_dependencies_unchanged':True,'before_snapshots_match_parent':True}
(D/'preservation-check.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(out))
