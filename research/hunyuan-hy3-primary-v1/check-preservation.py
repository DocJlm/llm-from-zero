from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(name,v):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
groups=read(R/'research/hunyuan-turbos-formal-v1/preservation-check.json')['old_cache'];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 n+=len(rows)
assert n==1944
historical=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json')
for row in historical:assert sha(R/row['path'])==row['sha256']
counts={}
for name,expected in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('state-budget-recovery-v1/lab-file-index.json',105),('hunyuan-turbos-formal-v1/final-source-lock.json',136)]:
 rows=read(R/'research'/name);assert len(rows)==expected
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 counts[name]=len(rows)
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1','state-budget-core-v1','state-budget-recovery-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');locks[batch]=len(rows)
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
tensors=read(R/'research/state-budget-recovery-v1/local-tensor-index.json')['files']
for row in tensors:assert sha(R/row['path'])==row['sha256'],row['path']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
index=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];assert not any(p['path'].endswith(('.safetensors','.pt','.bin','.pyc')) for p in index)
put('cache-file-index.json',index)
put('preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'historical_mamba_sources':len(historical),'old_labs_and_latest_formal':counts,'ten_previous_candidate_locks':locks,'local_tensor_files_unchanged':len(tensors),'new_cache_files':len(index),'new_cache_includes_derived_text_diff_and_template_outputs':True,'no_docs_or_labs_modified':True,'new_weights_dependencies_models_GPU':0})
print({'passed':True,'old_cache':n,'new_cache':len(index),'old_formal':136,'labs':276,'local_tensors':len(tensors)})
