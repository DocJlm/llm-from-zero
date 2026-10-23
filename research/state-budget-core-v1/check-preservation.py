from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
groups=read(R/'research/hunyuan-turbos-code-v1/preservation-check.json')['old_cache']+[{'batch':'hunyuan-turbos-code-v1'}];n=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 n+=len(rows)
assert n==1944
for row in read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json'):assert sha(R/row['path'])==row['sha256']
oldchecks={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('hunyuan-dense-a13b-formal-v1/final-source-lock.json',90)]:
 rows=read(R/'research'/name);assert len(rows)==count
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 oldchecks[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json')
 for row in rows:assert sha(R/row['path'])==row['sha256'],row['path']
 locks[batch]=len(rows)
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs'],cwd=R).strip()
rows=[rec(p) for p in sorted(L.rglob('*')) if p.is_file()];assert len(rows)==46;put(D/'lab-file-index.json',rows);put(D/'cache-file-index.json',[])
pkg=read(D/'package-manifest-v2.json');assert len(pkg['members'])==len(rows)
for x in pkg['members']:assert sha(L/x['name'])==x['sha256'],x['name']
for name in ['docs-check-v2','candidate-check']:
 report=read(D/(name+'.json'));assert report['passed']
 for row in report['files']:assert sha(R/row['path'])==row['sha256']
put(D/'preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':n,'historical_mamba_files_preserved':65,'new_cache_files':0,'old_labs_and_formal':oldchecks,'eight_previous_candidate_locks':locks,'new_lab_files':len(rows),'old_tracked_docs_labs_unchanged':True,'final_core_package_matches_all_lab_files':True})
print({'passed':True,'old_cache':n,'new_lab_files':len(rows),'new_upstream_downloads':0})
