from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def verify(rows,changes=None):
    for r in rows:
        p=R/r['path']
        if changes and r['path'] in changes:p=R/changes[r['path']]['before_path']
        assert sha(p)==r['sha256'],r['path']
old=read(R/'research/preserve-edits-core-v1/preservation-check.json');cache=[];count=0
for group in old['old_cache']:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows);cache.append(group)
assert count==2920
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
old_changes=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'];locks={}
for batch in old['twenty_six_candidate_locks']:
    name='final-draft-source-lock-v2.json' if batch in ['hunyuan-image-primary-v1','hunyuan-image-code-v1'] else 'final-draft-source-lock.json';rows=read(R/'research'/batch/name)
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in old_changes:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
changes={}
for name in ['README.md','training-design.md','SOURCES.md']:
    rel='labs/151-preserve-edits/'+name;p=D/'before'/rel;changes[rel]={'before_path':p.relative_to(R).as_posix(),'before_sha256':sha(p),'after_sha256':sha(R/rel)}
rows=read(R/'research/preserve-edits-core-v1/final-draft-source-lock.json');verify(rows,changes);locks['preserve-edits-core-v1']=len(rows)
labs={}
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');verify(rows);assert len(rows)==n;labs[batch]=n
rows=read(R/'research/preserve-edits-core-v1/lab-file-index.json');verify(rows,changes);assert len(rows)==4637;labs['preserve-edits-core-v1']=len(rows)
formal={}
for batch in ['hunyuan-hy4-formal-v1','hunyuan-ocr-formal-v1']:
    for r in read(R/'research'/batch/'final-source-lock.json'):formal[r['path']]=r
verify(list(formal.values()));assert len(formal)==240
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1','faithful-cells-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==78
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json',':(exclude)labs/151-preserve-edits/**'],cwd=R)
ignore=(D/'before/.gitignore').read_bytes();assert (R/'.gitignore').read_bytes()==ignore+b'labs/151-preserve-edits/**/*.pt*\n'
out={'passed':True,'old_cache_files':count,'old_cache':cache,'historical_mamba_sources':len(hist),'twenty_seven_candidate_locks':locks,'lab_files':labs,'core_lab_document_changes_with_before_sha':changes,'current_formal_unique_files':240,'local_only_old_tensors_unchanged':78,'formal_content':337,'navigation':7,'old_docs_other_labs_tests_dependencies_unchanged':True,'gitignore_change':'Only exact Lab151 pt pattern appended.'}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in out.items() if k not in ['old_cache','twenty_seven_candidate_locks','core_lab_document_changes_with_before_sha']})
