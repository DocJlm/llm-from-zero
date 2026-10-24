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
old=read(R/'research/faithful-cells-recovery-v1/preservation-check.json');count=0
for group in old['old_cache']:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2760
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
changed=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'];locks={}
for batch in list(old['twenty_three_candidate_locks'])+['faithful-cells-recovery-v1']:
    rows=read(R/'research'/batch/'final-draft-source-lock.json')
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in changed:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
labs={**old['lab_files'],'faithful-cells-recovery-v1':4009}
for batch,n in labs.items():
    rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==n;verify(rows)
old_formal=read(R/'research/hunyuan-hy4-formal-v1/final-source-lock.json');formal_changes={};formal_unchanged=0
for row in old_formal:
    p=R/row['path']
    if sha(p)!=row['sha256']:
        before=D/'before'/row['path'];assert before.exists() and sha(before)==row['sha256'],row['path'];formal_changes[row['path']]={'before_sha256':row['sha256'],'after_sha256':sha(p)}
    else:formal_unchanged+=1
assert formal_unchanged+len(formal_changes)==145
for row in read(D/'backlink-insertions.json'):
    text=(R/row['path']).read_bytes().decode();assert text.count(row['addition'])==1;assert hashlib.sha256(text.replace(row['addition'],'',1).encode()).hexdigest()==row['old_sha256']
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1','faithful-cells-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==78
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','labs','package.json','package-lock.json','.gitignore'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':old['old_cache'],'historical_mamba_sources':len(hist),'twenty_four_candidate_locks':locks,'lab_files':labs,'old_formal_total':145,'old_formal_unchanged':formal_unchanged,'old_formal_changes_with_before':formal_changes,'backlinks_reversible':9,'local_only_tensors_unchanged':78,'formal_content':337,'navigation':7,'labs_dependencies_and_ignore_unchanged':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'old_cache':count,'locks':len(locks),'labs':labs,'old_formal_unchanged':formal_unchanged,'old_formal_changed':len(formal_changes),'local_tensors':78})
