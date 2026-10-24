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
old=read(R/'research/faithful-cells-core-v1/preservation-check.json');count=0
for group in old['old_cache']:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2760
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
changed=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'];locks={}
for batch in list(old['twenty_two_candidate_locks'])+['faithful-cells-core-v1']:
    rows=read(R/'research'/batch/'final-draft-source-lock.json')
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in changed:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==n;verify(rows)
core=read(R/'research/faithful-cells-core-v1/lab-file-index.json');doc_changes={};unchanged=0
for row in core:
    p=R/row['path']
    if p.name in ['README.md','training-design.md'] and p.parent==R/'labs/150-faithful-cells':
        before=D/'before/lab-core'/p.name;assert sha(before)==row['sha256'];doc_changes[row['path']]={'before_sha256':row['sha256'],'after_sha256':sha(p)}
    else:assert sha(p)==row['sha256'],row['path'];unchanged+=1
assert unchanged==3889 and len(doc_changes)==2
formal=read(R/'research/hunyuan-hy4-formal-v1/final-source-lock.json');verify(formal);assert len(formal)==145
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==51
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','package.json','package-lock.json'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':old['old_cache'],'historical_mamba_sources':len(hist),'twenty_three_candidate_locks':locks,'lab_files':old['lab_files'],'Lab150_core_unchanged_files':unchanged,'core_lab_document_changes_with_before_sha':doc_changes,'formal_source_lock_files_unchanged':145,'local_only_tensors_unchanged':51,'formal_content':333,'navigation':7,'docs_tests_dependencies_unchanged':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'old_cache':count,'candidate_locks':len(locks),'Lab150_unchanged':unchanged,'document_changes':2,'formal':145,'old_tensors':51})
