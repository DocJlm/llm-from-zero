from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(rows):
 for row in rows:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
def put(n,v):
 with (D/n).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
previous=R/'research/rule-drafts-core-v1';groups=read(previous/'preservation-check.json')['old_cache'];total=0
for group in groups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json');verify(rows);total+=len(rows)
assert total==2272
historical=read(R/'research/hunyuan-turbos-code-v1/historical-source-lock.json');verify(historical);counts={}
for name,count in [('expert-cache-lab-v1/lab-file-index.json',72),('mode-boundaries-lab-v1/lab-file-index.json',99),('state-budget-recovery-v1/lab-file-index.json',105),('hunyuan-turbos-formal-v1/final-source-lock.json',136)]:
 rows=read(R/'research'/name);assert len(rows)==count;verify(rows);counts[name]=count
locks={}
for batch in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1','hunyuan-dense-a13b-intake-v1','hunyuan-dense-a13b-code-v1','mode-boundaries-lab-v1','hunyuan-turbos-primary-v1','hunyuan-turbos-code-v1','state-budget-core-v1','state-budget-recovery-v1','hunyuan-hy3-primary-v1','hunyuan-hy3-code-v1','hunyuan-hy3-integration-v1','rule-drafts-core-v1']:
 rows=read(R/'research'/batch/'final-draft-source-lock.json');verify(rows);locks[batch]=len(rows)
old_tensors=read(R/'research/state-budget-recovery-v1/local-tensor-index.json')['files'];verify(old_tensors)
old_lab=read(previous/'lab-file-index.json');changed={'README.md','SOURCES.md','training-design.md','source-contracts.json'};same=[];edited=[]
for row in old_lab:
 if Path(row['path']).name in changed:
  preserved=D/'before/lab-core'/Path(row['path']).name;assert rec(preserved)['sha256']==row['sha256'];edited.append({'before':rec(preserved),'after':rec(R/row['path'])})
 else:verify([row]);same.append(row)
assert len(same)==39 and len(edited)==4
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs/145-expert-cache','labs/146-mode-boundaries','labs/147-state-budget'],cwd=R).strip()
lab=[rec(p) for p in sorted(L.rglob('*')) if p.is_file() and p.suffix not in ['.pt','.tmp','.pyc'] and '__pycache__' not in p.parts];assert all(not x['path'].endswith(('.bin','.safetensors')) for x in lab)
tensors=[rec(p) for p in sorted(L.rglob('*.pt'))]
for row in tensors:assert subprocess.run(['git','check-ignore','--quiet',row['path']],cwd=R).returncode==0
portable=read(D/'portability-check.json');assert portable['passed']
for row in portable['local_tensors']:assert hashlib.sha256(Path(row['absolute_path']).read_bytes()).hexdigest()==row['sha256']
put('lab-file-index.json',lab);put('cache-file-index.json',[]);put('local-tensor-index.json',{'files':tensors,'outside_workspace':portable['local_tensors'],'old_tensor_count_preserved':len(old_tensors),'all_new_workspace_pt_ignored':True})
put('preservation-check.json',{'passed':True,'old_cache':groups,'old_cache_files':total,'historical_mamba_sources':len(historical),'old_labs_and_latest_formal':counts,'fourteen_previous_candidate_locks':locks,'old_local_tensors_unchanged':len(old_tensors),'new_cache_files':0,'old_lab_core_files_unchanged':len(same),'old_lab_documents_updated_with_originals_preserved':edited,'new_lab_files':len(lab),'new_local_tensors':len(tensors),'portable_local_tensors':len(portable['local_tensors']),'new_upstream_weights_dependencies_GPU':0})
print({'passed':True,'old_cache':total,'lab_files':len(lab),'old_core_unchanged':len(same),'old_docs_updated':len(edited),'new_local_tensors':len(tensors),'portable_local_tensors':len(portable['local_tensors'])})
