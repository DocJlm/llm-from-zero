from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4194304),b''):h.update(b)
    return h.hexdigest()
def verify(rows,redirect=None):
    for row in rows:
        path=(redirect or {}).get(row['path'],row['path'])
        assert sha(R/path)==row['sha256'],row['path']
old=read(R/'research/hunyuan-image-formal-v1/preservation-final.json')
cache=0
old_cache=old['old_cache']+[{'batch':'hunyuan-video-primary-v1'},{'batch':'hunyuan-video-code-v1'}]
for g in old_cache:
    rows=read(R/'research'/g['batch']/'cache-file-index.json');verify(rows);cache+=len(rows)
assert cache==3124
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
core_changes={k:v['before_path'] for k,v in read(R/'research/preserve-edits-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'].items()}
index_changes=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha']
current_readme=old['current_Lab151_only_README_changed'];locks={}
expected_locks=dict(old['twenty_eight_candidate_locks']);expected_locks['hunyuan-video-primary-v1']=29;expected_locks['hunyuan-video-code-v1']=23
for batch,n in expected_locks.items():
    name='final-draft-source-lock-v2.json' if batch in ['hunyuan-image-primary-v1','hunyuan-image-code-v1','preserve-edits-recovery-v1','hunyuan-video-primary-v1'] else 'final-draft-source-lock.json'
    rows=read(R/'research'/batch/name);redirect={}
    if batch=='index-reuse-core-v1':redirect={k:'research/index-reuse-recovery-v1/before/lab-core/'+Path(k).name for k in index_changes}
    if batch=='preserve-edits-core-v1':redirect=core_changes
    if batch=='preserve-edits-recovery-v1':redirect=current_readme
    verify(rows,redirect);assert len(rows)==n;locks[batch]=n
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');verify(rows,core_changes if batch=='preserve-edits-core-v1' else None);assert len(rows)==n
lab151=read(R/'research/preserve-edits-recovery-v1/lab-file-index.json');verify(lab151,current_readme);assert len(lab151)==5223
formal={}
for batch in ['hunyuan-hy4-formal-v1','hunyuan-ocr-formal-v1','hunyuan-image-formal-v1']:
    for row in read(R/'research'/batch/'final-source-lock.json'):formal[row['path']]=row
verify(list(formal.values()));assert len(formal)==324
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1','faithful-cells-recovery-v1','preserve-edits-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==303
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','package.json','package-lock.json','.gitignore'],cwd=R)
result={'passed':True,'old_cache_files':cache,'old_cache':old_cache,'historical_sources':len(hist),'thirty_candidate_locks':locks,'lab_files':old['lab_files'],'Lab151_files':5223,'historical_Lab151_readme_redirect':current_readme,'current_formal_unique_files':len(formal),'formal_union_newer_rows_override_older':True,'local_tensors_unchanged':len(tensors),'formal_content':341,'navigation':7,'tracked_docs_old_labs_dependencies_ignore_unchanged':True,'new_Lab152_excluded_from_old_baseline':True}
with (D/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','thirty_candidate_locks','lab_files']})
