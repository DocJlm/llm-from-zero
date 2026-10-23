from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-integration-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(rows):
 for row in rows:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
def put(n,v):
 with (D/n).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
groups=read(R/'research/hunyuan-hy3-code-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-hy3-code-v1','files':51}];total=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);total+=len(rows)
assert total==2248
historical=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(historical)
counts={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('state-budget-recovery-v1/lab-file-index.json',105),('hunyuan-turbos-formal-v1/final-source-lock.json',136)]:
 rows=read(R/'research'/name);assert len(rows)==count;verify(rows);counts[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1','state-budget-core-v1','state-budget-recovery-v1','hunyuan-hy3-primary-v1','hunyuan-hy3-code-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');verify(rows);locks[batch]=len(rows)
tensors=read(R/'research/state-budget-recovery-v1/local-tensor-index.json')['files'];verify(tensors)
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
index=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert not any(x['path'].endswith(('.safetensors','.pt','.bin','.pyc')) for x in index)
put('cache-file-index.json',index)
put('preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':total,'historical_mamba_sources':len(historical),'old_labs_and_latest_formal':counts,'twelve_previous_candidate_locks':locks,'local_tensor_files_unchanged':len(tensors),'new_cache_files':len(index),'new_cache_contains_only_acquired_source_files_and_tree':True,'no_docs_or_labs_modified':True,'new_upstream_weights_dependencies_GPU':0})
print({'passed':True,'old_cache':total,'new_cache':len(index),'historical':len(historical),'old_formal':136,'local_tensors':len(tensors)})
