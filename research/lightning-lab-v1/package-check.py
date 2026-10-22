from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/136-lightning-state';C=R/'.references/lightning-lab-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(name,args,cwd):
 p=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=cwd,capture_output=True)
 (D/(name+'.stdout')).write_bytes(p.stdout);(D/(name+'.stderr')).write_bytes(p.stderr)
 assert p.returncode==0,(name,p.stderr.decode(errors='replace'));return p
target=D/'lab136-lightning-state.zip';assert not target.exists()
files=sorted(p for p in L.rglob('*') if p.is_file());assert not any('__pycache__' in p.parts for p in files)
manifest={'root':'lab136','files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files],'manifest_excludes_itself':True,'upstream_payloads_included':False,'runtime':'Python3.10+ standard library; optional scorer source and data obtained separately'}
mf=L/'MANIFEST.json';assert not mf.exists();mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');files.append(mf)
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:z.write(p,'lab136/'+p.relative_to(L).as_posix())
with tempfile.TemporaryDirectory(prefix='零基础 Lab136 ') as tmp:
 t=Path(tmp);assert t.resolve().parent==Path(tempfile.gettempdir()).resolve() and not t.resolve().is_relative_to(R)
 # External-CWD execution of the original script, then real extraction of the package.
 run('outside-math',[L/'run.py','--out',t/'outside'],t)
 assert (t/'outside/results.json').read_bytes()==(L/'cpu-run-v1/results.json').read_bytes()
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for name in z.namelist():assert name.startswith('lab136/') and '..' not in Path(name).parts
  z.extractall(t/'unpacked')
 extracted=t/'unpacked/lab136'
 for row in manifest['files']:assert sha(extracted/row['path'])==row['sha256']
 assert sha(extracted/'MANIFEST.json')==sha(mf)
 run('package-math',['run.py','--out','my-run'],extracted)
 assert (extracted/'my-run/results.json').read_bytes()==(L/'cpu-run-v1/results.json').read_bytes()
 run('package-budget',['resource-budget.py','--out','my-budget'],extracted)
 assert (extracted/'my-budget/resource-estimates.json').read_bytes()==(L/'design-budget-v1/resource-estimates.json').read_bytes()
 upstream=R/'.references/minimax01-primary-v1/github/evaluation/MR-NIAH/score.py'
 run('package-scorer',['score-responses.py','--dataset',C/'english-2048.jsonl','--responses',C/'english-synthetic-responses.jsonl','--upstream-score',upstream,'--language','english','--response-kind','synthetic_control','--out','my-scores'],extracted)
 assert (extracted/'my-scores/scores.json').read_bytes()==(D/'english-adapter-cli/scores.json').read_bytes()
 run('package-requests',['make-requests.py','--dataset',C/'english-2048.jsonl','--out','my-requests'],extracted)
 assert (extracted/'my-requests/requests.jsonl').read_bytes()==(C/'english-requests/requests.jsonl').read_bytes()
 rejections=[]
 for script,flags,dest in [('run.py',[],extracted/'my-run'),('run.py',['-O'],t/'no-optimized-math'),('resource-budget.py',[],extracted/'my-budget'),('resource-budget.py',['-O'],t/'no-optimized-budget')]:
  before={p.relative_to(dest).as_posix():sha(p) for p in dest.rglob('*') if p.is_file()} if dest.exists() else None
  p=subprocess.run([sys.executable,*flags,'-B','-X','utf8',script,'--out',str(dest)],cwd=extracted,capture_output=True)
  assert p.returncode!=0
  after={p.relative_to(dest).as_posix():sha(p) for p in dest.rglob('*') if p.is_file()} if dest.exists() else None
  assert before==after;rejections.append({'script':script,'flags':flags,'exit_code':p.returncode,'error':p.stderr.decode(errors='replace').strip(),'no_write':True})
 outside=str(t)
assert not Path(outside).exists()
report={'zip_path':target.relative_to(R).as_posix(),'zip_sha256':sha(target),'zip_bytes':target.stat().st_size,'members':len(files),'all_member_SHA_verified':True,
 'new_successful_arithmetic_runs':3,'new_successful_budget_runs':2,'new_successful_adapter_CLI_runs':3,'new_successful_request_export_runs':3,
 'external_math_results_equal':True,'extracted_math_results_equal':True,'extracted_budget_results_equal':True,'extracted_adapter_results_equal':True,'extracted_requests_equal':True,
 'outside_path':outside,'outside_temp_removed':True,'CLI_contract_rejections':rejections,'results_sha256':sha(L/'cpu-run-v1/results.json'),'upstream_payloads_inside_zip':False,'training_updates':0,'GPU_calls':0}
(D/'package-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:report[k] for k in ['zip_bytes','zip_sha256','members','new_successful_arithmetic_runs','results_sha256']}))
