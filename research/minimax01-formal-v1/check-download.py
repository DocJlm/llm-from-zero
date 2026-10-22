from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/136-lightning-state'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
target=R/'output/playwright/minimax01-formal/v1/download-lightning-state-v2.zip'
assert sha(target)=='426ba5de5839152ea20387c5b31a883dd4a140fa960a2c3af2248df06983abb1'
manifest=json.loads((L/'MANIFEST.json').read_bytes());runs=[]
with tempfile.TemporaryDirectory(prefix='零基础 MiniMax 正式下载 ') as tmp:
 t=Path(tmp).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve() and not t.is_relative_to(R)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and len(z.namelist())==12
  for name in z.namelist():assert name.startswith('lab136/') and '..' not in Path(name).parts
  z.extractall(t)
 lab=t/'lab136'
 for row in manifest['files']:assert sha(lab/row['path'])==row['sha256']==sha(L/row['path'])
 assert sha(lab/'MANIFEST.json')==sha(L/'MANIFEST.json')
 for name,script,dest,output,reference in [('math','run.py','my-run','results.json','cpu-run-v1/results.json'),('budget','resource-budget.py','my-budget','resource-estimates.json','design-budget-v1/resource-estimates.json')]:
  args=[sys.executable,'-B','-X','utf8',script,'--out',dest]
  p=subprocess.run(args,cwd=lab,capture_output=True)
  (D/('download-'+name+'.stdout')).write_bytes(p.stdout);(D/('download-'+name+'.stderr')).write_bytes(p.stderr)
  assert p.returncode==0,p.stderr.decode(errors='replace')
  assert (lab/dest/output).read_bytes()==(L/reference).read_bytes()
  saved=D/('download-'+name);saved.mkdir()
  for source in (lab/dest).iterdir():
   assert source.is_file();(saved/source.name).write_bytes(source.read_bytes())
  runs.append({'command':args,'cwd':str(lab),'exit_code':p.returncode,'result_sha256':sha(lab/dest/output),'reference':str(L/reference),'exact_bytes_equal':True})
 outside=str(t)
assert not Path(outside).exists()
report={'passed':True,'download_path':target.relative_to(R).as_posix(),'sha256':sha(target),'bytes':target.stat().st_size,'members':12,'all_members_match_original_lab':True,'outside_path':outside,'outside_temp_removed':True,'new_math_runs':1,'new_budget_runs':1,'runs':runs,'training_updates':0,'GPU_calls':0,'new_model_responses':0,'new_MR_NIAH_adapter_runs':0}
(D/'download-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
