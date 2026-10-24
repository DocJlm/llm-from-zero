from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(rows):
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
previous=read(R/'research/index-reuse-recovery-v1/preservation-check.json');groups=previous['old_cache'];count=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2552
verify(read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json'));locks={}
for batch in list(previous['eighteen_candidate_locks'])+['index-reuse-recovery-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json')
 for row in rows:
  p=R/row['path']
  if batch=='index-reuse-core-v1' and row['path'] in previous['core_lab_document_changes_with_before_sha']:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
  assert sha(p)==row['sha256'],row['path']
 locks[batch]=len(rows)
labcounts={**previous['lab_files'],'index-reuse-recovery-v1':119}
for batch,expected in labcounts.items():
 rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==expected;verify(rows)
prior=read(R/'research/hunyuan-hy3-formal-v1/final-source-lock.json');changed=[]
for row in prior:
 if sha(R/row['path'])!=row['sha256']:
  assert sha(D/'before'/row['path'])==row['sha256'],row['path'];changed.append(row['path'])
backlinks=read(D/'backlink-insertions.json')
for row in backlinks:
 data=(R/row['path']).read_bytes();addition=row['addition'].encode();assert data.count(addition)==1;assert hashlib.sha256(data.replace(addition,b'',1)).hexdigest()==row['old_sha256']
assets=read(D/'published-assets.json');verify(assets)
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==51
result={'passed':True,'old_cache_files':count,'old_cache':groups,'historical_mamba_sources':65,'nineteen_candidate_locks':locks,'lab_files':labcounts,'local_only_tensors_unchanged':len(tensors),'previous_formal_lock':len(prior),'previous_formal_unchanged':len(prior)-len(changed),'previous_formal_changed_with_before_snapshots':changed,'backlinks_old_bytes_recoverable':len(backlinks),'assets_locked':len(assets),'new_source_reading_credit':0}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','nineteen_candidate_locks','previous_formal_changed_with_before_snapshots']})
