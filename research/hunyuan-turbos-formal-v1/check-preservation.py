from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
groups=read(R/'research/state-budget-recovery-v1/preservation-check.json')['old_cache'];count=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 count+=len(rows)
assert count==1944
for row in read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json'):assert sha(R/row['path'])==row['sha256'],row['path']
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1','state-budget-core-v1','state-budget-recovery-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');locks[batch]=len(rows)
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
labcounts={}
for batch,expected in [('expert-cache-lab-v1',72),('mode-boundaries-lab-v1',99),('state-budget-recovery-v1',105)]:
 rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==expected
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 labcounts[batch]=len(rows)
prior=read(R/'research/hunyuan-dense-a13b-formal-v1/final-source-lock.json');changed=[]
for row in prior:
 if sha(R/row['path'])!=row['sha256']:
  assert sha(D/'before'/row['path'])==row['sha256'],row['path'];changed.append(row['path'])
backlinks=read(D/'backlink-insertions.json')
for row in backlinks:
 data=(R/row['path']).read_bytes();addition=row['addition'].encode();assert data.count(addition)==1;assert hashlib.sha256(data.replace(addition,b'',1)).hexdigest()==row['old_sha256']
assets=read(D/'published-assets.json')
for row in assets:assert sha(R/row['path'])==row['sha256'],row['path']
tensors=read(R/'research/state-budget-recovery-v1/local-tensor-index.json')['files']
for row in tensors:assert sha(R/row['path'])==row['sha256'],row['path']
result={'passed':True,'old_cache_files':count,'old_cache':groups,'historical_mamba_sources':65,'ten_candidate_locks':locks,'lab_files':labcounts,'local_only_tensors_unchanged':len(tensors),'previous_formal_lock':len(prior),'previous_formal_unchanged':len(prior)-len(changed),'previous_formal_changed_with_before_snapshots':changed,'backlinks_old_bytes_recoverable':len(backlinks),'assets_locked':len(assets),'new_source_reading_credit':0}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','ten_candidate_locks','previous_formal_changed_with_before_snapshots']})
