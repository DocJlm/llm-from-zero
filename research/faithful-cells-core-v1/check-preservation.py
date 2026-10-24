from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def verify(rows):
    for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
old=read(R/'research/hunyuan-ocr-integration-v1/preservation-check.json');groups=old['old_cache']+[{'batch':'hunyuan-ocr-integration-v1','files':7}];count=0
for group in groups:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2760
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
changed=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'];locks={}
for batch in list(old['twenty_one_candidate_locks'])+['hunyuan-ocr-integration-v1']:
    rows=read(R/'research'/batch/'final-draft-source-lock.json')
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in changed:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==n;verify(rows)
formal=read(R/'research/hunyuan-hy4-formal-v1/final-source-lock.json');verify(formal);assert len(formal)==145
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==51
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','package.json','package-lock.json'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':groups,'historical_mamba_sources':len(hist),'twenty_two_candidate_locks':locks,'lab_files':old['lab_files'],'formal_source_lock_files_unchanged':145,'local_only_tensors_unchanged':51,'formal_content':333,'navigation':7,'docs_tests_dependencies_unchanged':True,'new_Lab150_files_recorded_separately':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'old_cache':count,'historical':len(hist),'candidate_locks':len(locks),'formal':145,'local_tensors':51})
