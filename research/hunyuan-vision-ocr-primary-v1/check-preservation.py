from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def verify(rows):
    for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
prior=read(R/'research/hunyuan-hy4-formal-v1/preservation-check.json')
count=0
for group in prior['old_cache']:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2552
history=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(history);assert len(history)==65
changed_core=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha']
locks={}
for batch,n in prior['nineteen_candidate_locks'].items():
    rows=read(R/'research'/batch/'final-draft-source-lock.json');assert len(rows)==n
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in changed_core:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
for batch,n in prior['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==n;verify(rows)
formal=read(R/'research/hunyuan-hy4-formal-v1/final-source-lock.json');verify(formal);assert len(formal)==145
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1']:
    tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==51
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':prior['old_cache'],'historical_mamba_sources':len(history),'nineteen_candidate_locks':locks,'lab_files':prior['lab_files'],'formal_source_lock_files_unchanged':len(formal),'local_only_tensors_unchanged':len(tensors),'docs_labs_tests_unchanged':True,'formal_content':333,'navigation':7}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','nineteen_candidate_locks','lab_files']})
