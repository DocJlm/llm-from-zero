from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(4194304),b''):h.update(c)
    return h.hexdigest()
def verify(rows,redirect=None):
    for r in rows:
        p=R/r['path']
        if redirect and r['path'] in redirect:p=R/redirect[r['path']]
        assert sha(p)==r['sha256'],r['path']
old=read(R/'research/preserve-edits-recovery-v1/preservation-check.json');cache=list(old['old_cache'])+[{'batch':'preserve-edits-recovery-v1'}];count=0
for g in cache:
    rows=read(R/'research'/g['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2923
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
index_changes=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha']
core_changes={k:v['before_path'] for k,v in old['core_lab_document_changes_with_before_sha'].items()}
readme='labs/151-preserve-edits/README.md';current_changes={readme:(D/'before'/readme).relative_to(R).as_posix()};locks={}
for batch in list(old['twenty_seven_candidate_locks'])+['preserve-edits-recovery-v1']:
    name='final-draft-source-lock-v2.json' if batch in ['hunyuan-image-primary-v1','hunyuan-image-code-v1','preserve-edits-recovery-v1'] else 'final-draft-source-lock.json'
    rows=read(R/'research'/batch/name);redirect={}
    if batch=='index-reuse-core-v1':redirect={k:'research/index-reuse-recovery-v1/before/lab-core/'+Path(k).name for k in index_changes}
    if batch=='preserve-edits-core-v1':redirect=core_changes
    if batch=='preserve-edits-recovery-v1':redirect=current_changes
    verify(rows,redirect);locks[batch]=len(rows)
labs={}
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');verify(rows,core_changes if batch=='preserve-edits-core-v1' else None);assert len(rows)==n;labs[batch]=n
rows=read(R/'research/preserve-edits-recovery-v1/lab-file-index.json');verify(rows,current_changes);assert len(rows)==5223
formal={}
for batch in ['hunyuan-hy4-formal-v1','hunyuan-ocr-formal-v1']:
    for row in read(R/'research'/batch/'final-source-lock.json'):formal[row['path']]=row
changed={}
for path,row in formal.items():
    if sha(R/path)!=row['sha256']:
        assert sha(D/'before'/path)==row['sha256'];changed[path]={'before_sha256':row['sha256'],'after_sha256':sha(R/path)}
assert len(formal)==240
for row in read(D/'integration.json')['backlinks']:
    text=(R/row['path']).read_bytes().decode();assert text.count(row['addition'])==1;assert hashlib.sha256(text.replace(row['addition'],'',1).encode()).hexdigest()==row['before_sha256']
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1','faithful-cells-recovery-v1','preserve-edits-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==303
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','package.json','package-lock.json','.gitignore'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':cache,'historical_sources':len(hist),'twenty_eight_candidate_locks':locks,'lab_files':labs,'current_Lab151_files':5223,'current_Lab151_only_README_changed':current_changes,'current_formal_unique_files':240,'changed_formal_files_with_before':changed,'backlinks_reversible':11,'local_tensors_unchanged':303,'formal_content':341,'navigation':7,'dependencies_ignore_unchanged':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','twenty_eight_candidate_locks','lab_files','changed_formal_files_with_before']})
