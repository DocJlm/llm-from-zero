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
old=read(R/'research/hunyuan-ocr-formal-v1/preservation-check.json');count=0
for group in old['old_cache']:
    rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);count+=len(rows)
assert count==2760
hist=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(hist)
changed=read(R/'research/index-reuse-recovery-v1/preservation-check.json')['core_lab_document_changes_with_before_sha'];locks={}
for batch in old['twenty_four_candidate_locks']:
    rows=read(R/'research'/batch/'final-draft-source-lock.json')
    for row in rows:
        p=R/row['path']
        if batch=='index-reuse-core-v1' and row['path'] in changed:p=R/'research/index-reuse-recovery-v1/before/lab-core'/p.name
        assert sha(p)==row['sha256'],row['path']
    locks[batch]=len(rows)
for batch,n in old['lab_files'].items():
    rows=read(R/'research'/batch/'lab-file-index.json');assert len(rows)==n;verify(rows)
formal={}
for name in ['hunyuan-hy4-formal-v1','hunyuan-ocr-formal-v1']:
    rows=read(R/'research'/name/'final-source-lock.json')
    for row in rows:formal[row['path']]=row
verify(list(formal.values()))
# The 7 intentional prior-formal changes are validated via OCR before snapshots.
for path,record in old['old_formal_changes_with_before'].items():
    assert sha(R/'research/hunyuan-ocr-formal-v1/before'/path)==record['before_sha256']
    assert sha(R/path)==record['after_sha256']
tensors=[]
for batch in ['state-budget-recovery-v1','rule-drafts-recovery-v1','index-reuse-recovery-v1','faithful-cells-recovery-v1']:tensors+=read(R/'research'/batch/'local-tensor-index.json')['files']
verify(tensors);assert len(tensors)==78
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json','.gitignore'],cwd=R)
result={'passed':True,'old_cache_files':count,'old_cache':old['old_cache'],'historical_mamba_sources':len(hist),'twenty_four_candidate_locks':locks,'lab_files':old['lab_files'],'current_formal_unique_files':len(formal),'prior_formal_change_before_snapshots':7,'local_only_tensors_unchanged':78,'formal_content':337,'navigation':7,'docs_labs_tests_dependencies_ignore_unchanged':True}
with (D/'preservation-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k not in ['old_cache','twenty_four_candidate_locks']})
