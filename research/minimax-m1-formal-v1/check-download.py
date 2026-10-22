from pathlib import Path
import hashlib,json,shlex,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
target=R/'output/playwright/minimax-m1-formal/v1/download-cispo-weights-v2.zip'
assert sha(target)=='2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7'
manifest=json.loads((L/'MANIFEST.json').read_bytes());names=[x['path'] for x in manifest['files']]+['MANIFEST.json'];assert len(names)==25
commands=[shlex.split(line) for line in (L/'README.md').read_text(encoding='utf8').splitlines() if line.startswith('python -B -X utf8 ')];assert len(commands)==5
runs=[]
with tempfile.TemporaryDirectory(prefix='零基础 M1 正式下载 ') as tmp:
 t=Path(tmp).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve() and not t.is_relative_to(R)
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and set(z.namelist())=={'lab137/'+n for n in names}
  for n in z.namelist():assert '..' not in Path(n).parts
  z.extractall(t)
 lab=t/'lab137'
 for name in names:assert sha(lab/name)==sha(L/name)
 for tokens in commands:
  label=Path(tokens[4]).stem;p=subprocess.run([sys.executable,*tokens[1:]],cwd=lab,capture_output=True)
  (D/('download-'+label+'.stdout')).write_bytes(p.stdout);(D/('download-'+label+'.stderr')).write_bytes(p.stderr);assert p.returncode==0,(label,p.stderr.decode(errors='replace'))
  runs.append({'reader_command':tokens,'actual_executable':sys.executable,'cwd':str(lab),'exit_code':p.returncode})
 for output,reference in [('my-math/results.json','cpu-reference-v1/results.json'),('my-budget/resource-estimates.json','design-budget-v1/resource-estimates.json'),('my-data-check/results.json','data-check-v2/results.json'),('my-model-check/results.json','model-check-v2/results.json')]:assert (lab/output).read_bytes()==(L/reference).read_bytes()
 for n in ['worlds.jsonl','sft-examples.jsonl','vocabulary.json','MANIFEST.json']:assert (lab/'my-data'/n).read_bytes()==(L/'data-v1'/n).read_bytes()
 for src,dst in [('my-math','download-math'),('my-data','download-data'),('my-data-check','download-data-check'),('my-budget','download-budget'),('my-model-check','download-model')]:
  dest=D/dst;dest.mkdir()
  for n in ['results.json','provenance.json','resource-estimates.json','MANIFEST.json']:
   if (lab/src/n).exists():(dest/n).write_bytes((lab/src/n).read_bytes())
 checkpoint_sha=sha(lab/'my-model-check/checkpoint-smoke.pt');outside=str(t)
assert not Path(outside).exists()
report={'passed':True,'download_path':target.relative_to(R).as_posix(),'bytes':target.stat().st_size,'sha256':sha(target),'members':25,'all_member_SHA_match_original_lab':True,'five_reader_commands':runs,'install_command_executed':False,'existing_PyTorch_reused':True,'math_budget_data_model_results_exact_bytes_equal':True,'outside_path':outside,'outside_temp_removed':True,'new_math_runs':1,'new_budget_runs':1,'new_data_exports':1,'new_data_checks':1,'new_model_counts':json.loads((D/'download-model/results.json').read_bytes())['counts'],'checkpoint_sha256':checkpoint_sha,'full_SFT_RL_runs':0,'GPU_calls':0}
(D/'download-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='five_reader_commands'},ensure_ascii=False))
