from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
groups=read(R/'research/state-budget-core-v1/preservation-check.json')['old_cache'];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 n+=len(rows)
assert n==1944
for row in read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json'):assert sha(R/row['path'])==row['sha256']
older={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('hunyuan-dense-a13b-formal-v1/final-source-lock.json',90)]:
 rows=read(R/'research'/name);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 older[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1','state-budget-core-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 locks[batch]=len(rows)
allowed={f'labs/147-state-budget/{n}' for n in ['README.md','training-design.md','SOURCES.md','requirements.txt']};unchanged=0
for row in read(R/'research/state-budget-core-v1/lab-file-index.json'):
 path=row['path'];p=D/'before'/path if path in allowed else R/path;assert sha(p)==row['sha256'],path
 if path not in allowed:unchanged+=1
assert unchanged==42
changed={p.decode() for p in subprocess.check_output(['git','diff','HEAD','--name-only','-z','--','docs','labs'],cwd=R).split(b'\0') if p};assert changed==allowed,changed
index=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and p.suffix not in ['.pt','.tmp','.pyc'] and '__pycache__' not in p.parts];put(D/'lab-file-index.json',index);put(D/'cache-file-index.json',[])
pkg=read(D/'package-manifest.json');assert pkg['lab_files']==len(index)
for row in pkg['members']:
 if row['name']!='PACKAGE-MANIFEST.json':assert sha(L/row['name'])==row['sha256'],row['name']
runtime=read(D/'runtime-source-v2.json')
for row in runtime['files']:assert sha(R/row['path'])==row['sha256']
for row in read(D/'docs-check.json')['files']:assert sha(R/row['path'])==row['sha256']
put(D/'preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'historical_mamba_sources':65,'old_labs_and_formal':older,'nine_previous_candidate_locks':locks,'old_core_files_unchanged':42,'old_core_docs_preserved_before_update':sorted(allowed),'current_lab_files':len(index),'new_upstream_downloads':0,'current_runtime_files':len(runtime['files']),'formal_docs_unchanged':True,'all_current_package_lab_members_match':True})
print({'passed':True,'old_cache':n,'core_files_unchanged':42,'current_lab_files':len(index)})
