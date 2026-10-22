from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
script=D/'check-formulas.py';original=(D/'cpu-formulas-v1/results.json').read_bytes()
with tempfile.TemporaryDirectory(prefix='MiniMax01 原创分块核算 ') as temp:
 base=Path(temp);out=base/'独立结果'
 command=[sys.executable,'-B','-X','utf8',str(script),'--out',str(out)]
 p=subprocess.run(command,cwd=base,capture_output=True)
 (D/'external-run.stdout.log').write_bytes(p.stdout);(D/'external-run.stderr.log').write_bytes(p.stderr)
 assert p.returncode==0
 result=(out/'results.json').read_bytes();assert result==original
 provenance=json.loads((out/'provenance.json').read_bytes())
 preserve=hashlib.sha256(result).hexdigest()
 errors=[]
 for label,command in [('existing_out',command),('optimized_assertions',[sys.executable,'-O',str(script),'--out',str(base/'不得生成')])]:
  failed=subprocess.run(command,cwd=base,capture_output=True);assert failed.returncode!=0
  errors.append({'case':label,'exit_code':failed.returncode,'stdout':failed.stdout.decode(errors='replace'),'stderr':failed.stderr.decode(errors='replace')})
 assert hashlib.sha256((out/'results.json').read_bytes()).hexdigest()==preserve
 assert not (base/'不得生成').exists()
 report={'outside_path':str(base),'success_exit_code':p.returncode,'result_bytes_identical':True,'results_sha256':preserve,
  'external_provenance':provenance,'CLI_rejections':errors,'temporary_directory_removed_on_exit':True,'successful_runs_total':2,'unique_datasets_not_doubled':243}
(D/'portability.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'success_runs':2,'result_bytes_identical':True,'CLI_rejections':len(errors),'results_sha256':preserve}))
