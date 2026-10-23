from pathlib import Path
import hashlib,json,shlex,shutil,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
target=R/'output/playwright/minimax-m2-formal/v1/download-prefix-requests-v1.zip'
assert sha(target)=='323af1633394f328fdda93a98c219affe89683e7cc54cc50ff653e9bd5d1e6ec'
manifest=json.loads((L/'MANIFEST.json').read_bytes());names=[x['path'] for x in manifest['files']]+['MANIFEST.json'];assert len(names)==27
commands=[shlex.split(line) for line in (L/'README.md').read_text(encoding='utf8').splitlines() if line.startswith('python -B -X utf8 ')];assert len(commands)==5
runs=[];t=Path(tempfile.mkdtemp(prefix='零基础 M2 正式下载 ')).resolve();assert t.parent==Path(tempfile.gettempdir()).resolve() and not t.is_relative_to(R)
try:
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and set(z.namelist())==set(names)
  for n in z.namelist():assert not Path(n).is_absolute() and '..' not in Path(n).parts
  z.extractall(t)
 for n in names:assert sha(t/n)==sha(L/n)
 for tokens in commands:
  label=Path(tokens[4]).stem;p=subprocess.run([sys.executable,*tokens[1:]],cwd=t,capture_output=True)
  (D/('download-'+label+'.stdout')).write_bytes(p.stdout);(D/('download-'+label+'.stderr')).write_bytes(p.stderr)
  runs.append({'reader_command':tokens,'actual_executable':sys.executable,'cwd':str(t),'exit_code':p.returncode})
  (D/'download-progress.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'command':label,'exit_code':p.returncode}),flush=True);assert p.returncode==0,label
 comparisons=[]
 for output,reference in [('output-arithmetic/results.json','arithmetic-v1/results.json'),('output-budget/resource-estimates.json','design-budget-v1/resource-estimates.json'),('output-data-check/results.json','data-check-v1/results.json'),('output-model-check/results.json','model-check-v3/results.json')]:
  a=json.loads((t/output).read_bytes());b=json.loads((L/reference).read_bytes())
  for x in [a,b]:x.pop('orig_argv',None);x.pop('checkpoint_cleanup',None)
  assert a==b,(output,reference);comparisons.append({'output':output,'reference':reference,'all_numeric_counts_restore_SHA_equal':True})
 for n in ['worlds.jsonl','requests.jsonl','vocabulary.json','MANIFEST.json']:assert (t/'output-data'/n).read_bytes()==(L/'data-v1'/n).read_bytes()
 for src,dst in [('output-arithmetic','download-math'),('output-data','download-data'),('output-data-check','download-data-check'),('output-budget','download-budget'),('output-model-check','download-model')]:
  dest=D/dst;dest.mkdir()
  for n in ['results.json','provenance.json','resource-estimates.json','MANIFEST.json']:
   if (t/src/n).exists():(dest/n).write_bytes((t/src/n).read_bytes())
finally:
 assert t.parent==Path(tempfile.gettempdir()).resolve() and t.name.startswith('零基础 M2 正式下载 ')
 cleanup=[]
 for attempt in range(6):
  try:shutil.rmtree(t);break
  except PermissionError as e:
   cleanup.append(str(e))
   if attempt==5:raise
   time.sleep(.2*(attempt+1))
assert not t.exists()
report={'passed':True,'download_path':target.relative_to(R).as_posix(),'bytes':target.stat().st_size,'sha256':sha(target),'members':27,'all_member_SHA_match_original_lab':True,'five_reader_commands':runs,'install_command_executed':False,'existing_PyTorch_reused':True,'comparisons':comparisons,'data_exact_bytes_equal':True,'outside_path':str(t),'outside_temp_removed':True,'cleanup_transient_errors':cleanup,'new_math_runs':1,'new_budget_runs':1,'new_data_exports':1,'new_data_checks':1,'new_model_counts':json.loads((D/'download-model/results.json').read_bytes())['counts'],'full_SFT_RL_runs':0,'GPU_calls':0}
(D/'download-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ['five_reader_commands','comparisons']},ensure_ascii=False))
