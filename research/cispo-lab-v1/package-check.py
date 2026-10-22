from pathlib import Path
import hashlib,json,re,shlex,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=['README.md','SOURCES.md','LICENSE.md','run.py','resource-budget.py','task_data.py','build-data.py','check-data.py','toy_model.py','check-model.py','requirements-cpu.txt','training-design.json','training-design.md']
names=base+['cpu-reference-v1/results.json','cpu-reference-v1/provenance.json','design-budget-v1/resource-estimates.json','data-check-v2/results.json','model-check-v2/results.json','model-check-v2/provenance.json']+[p.relative_to(L).as_posix() for p in sorted((L/'data-v1').iterdir())]
assert len(names)==len(set(names)) and all((L/n).is_file() for n in names)
manifest={'root':'lab137','files':[{'path':n,'bytes':(L/n).stat().st_size,'sha256':sha(L/n)} for n in names],'manifest_excludes_itself':True,'excluded':['model-check-v1 history','data-check-v1 history','generated checkpoint-smoke.pt files','all upstream snapshots, dependencies and pretrained weights'],'runtime':'Python3.10+ standard library; optional model diagnostics use separately installed PyTorch2.9.1 CPU','scope':'Teaching data and bounded diagnostics; no completed full SFT/RL training'}
mf=L/'MANIFEST.json';assert not mf.exists();mf.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');names.append('MANIFEST.json')
target=D/'lab137-cispo-weights.zip';assert not target.exists()
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name in names:z.write(L/name,'lab137/'+name)
readme=(L/'README.md').read_text(encoding='utf8');commands=[shlex.split(line) for line in readme.splitlines() if line.startswith('python -B -X utf8 ')]
assert len(commands)==5 and {x[4] for x in commands}=={'run.py','build-data.py','check-data.py','resource-budget.py','check-model.py'}
runs=[]
with tempfile.TemporaryDirectory(prefix='零基础 Lab137 便携验收 ') as tmp:
 t=Path(tmp).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve() and not t.is_relative_to(R)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for n in z.namelist():assert n.startswith('lab137/') and '..' not in Path(n).parts
  z.extractall(t)
 lab=t/'lab137'
 for name in names:assert sha(lab/name)==sha(L/name)
 for tokens in commands:
  label=Path(tokens[4]).stem;p=subprocess.run([sys.executable,*tokens[1:]],cwd=lab,capture_output=True)
  (D/('package-'+label+'.stdout')).write_bytes(p.stdout);(D/('package-'+label+'.stderr')).write_bytes(p.stderr);assert p.returncode==0,(label,p.stderr.decode(errors='replace'))
  runs.append({'reader_command':tokens,'actual_executable':sys.executable,'cwd':str(lab),'exit_code':p.returncode})
 assert (lab/'my-math/results.json').read_bytes()==(L/'cpu-reference-v1/results.json').read_bytes()
 assert (lab/'my-budget/resource-estimates.json').read_bytes()==(L/'design-budget-v1/resource-estimates.json').read_bytes()
 for n in ['worlds.jsonl','sft-examples.jsonl','vocabulary.json','MANIFEST.json']:assert (lab/'my-data'/n).read_bytes()==(L/'data-v1'/n).read_bytes()
 assert (lab/'my-data-check/results.json').read_bytes()==(L/'data-check-v2/results.json').read_bytes()
 assert (lab/'my-model-check/results.json').read_bytes()==(L/'model-check-v2/results.json').read_bytes()
 for src,dst in [('my-math','external-math'),('my-data','external-data'),('my-data-check','external-data-check'),('my-budget','external-budget'),('my-model-check','external-model')]:
  dest=D/dst;dest.mkdir()
  for n in ['results.json','provenance.json','resource-estimates.json','MANIFEST.json']:
   if (lab/src/n).exists():(dest/n).write_bytes((lab/src/n).read_bytes())
 rejects=[];protected=t/'existing-output';protected.mkdir();sentinel=protected/'keep.txt';sentinel.write_text('unchanged',encoding='utf8')
 for script,extra in [('run.py',[]),('build-data.py',[]),('check-data.py',['--data','data-v1']),('resource-budget.py',[]),('check-model.py',[])]:
  p=subprocess.run([sys.executable,'-B','-X','utf8',script,*extra,'--out',str(protected)],cwd=lab,capture_output=True);assert p.returncode!=0 and sentinel.read_text()=='unchanged' and len(list(protected.iterdir()))==1
  rejects.append({'script':script,'case':'existing_output','exit_code':p.returncode,'error':p.stderr.decode(errors='replace').strip(),'no_write':True})
  if script=='build-data.py':continue
  unused=t/('optimized-'+Path(script).stem);p=subprocess.run([sys.executable,'-O','-B','-X','utf8',script,*extra,'--out',str(unused)],cwd=lab,capture_output=True);assert p.returncode!=0 and not unused.exists()
  rejects.append({'script':script,'case':'optimized_assertions_disabled','exit_code':p.returncode,'error':p.stderr.decode(errors='replace').strip(),'no_write':True})
 outside=str(t)
assert not Path(outside).exists()
report={'passed':True,'zip_path':target.relative_to(R).as_posix(),'zip_bytes':target.stat().st_size,'zip_sha256':sha(target),'members':len(names),'member_SHA_verified':True,'reader_commands_executed':runs,'install_command_executed':False,'existing_PyTorch_reused':True,'external_math_budget_data_model_reference_bytes_equal':True,'outside_path':outside,'outside_temp_removed':True,'CLI_rejections':rejects,'new_external_model_counts':json.loads((D/'external-model/results.json').read_bytes())['counts'],'upstream_payloads_or_dependencies_inside_zip':False,'new_pretrained_weights':0,'full_SFT_RL_training_runs':0,'GPU_calls':0}
(D/'package-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['reader_commands_executed','CLI_rejections']},ensure_ascii=False))
