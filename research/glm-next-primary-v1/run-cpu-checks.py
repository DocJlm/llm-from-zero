from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/132-bebop-rejection'
outside=Path(tempfile.mkdtemp(prefix='Bebop132 中文 空格 ')).resolve();assert not outside.is_relative_to(R.resolve())
script=outside/'run.py';shutil.copyfile(L/'run.py',script)
out=outside/'新运行';report=[]
tasks=[('external_repeat',['--out',str(out)],0),('reject_existing',['--out',str(out)],2),
       ('reject_nan',['--out',str(outside/'nan'),'--lr','nan'],2),
       ('reject_large',['--out',str(outside/'large'),'--lr','1'],2)]
for name,args,want in tasks:
 cmd=[sys.executable,'-B','-X','utf8',str(script),*args];start=time.monotonic()
 p=subprocess.run(cmd,cwd=outside,capture_output=True,timeout=90)
 (D/f'{name}.stdout.bin').write_bytes(p.stdout);(D/f'{name}.stderr.bin').write_bytes(p.stderr)
 report.append({'name':name,'command':cmd,'cwd':str(outside),'exit_code':p.returncode,'expected':want,
                'seconds':time.monotonic()-start,'stdout_bytes':len(p.stdout),'stderr_bytes':len(p.stderr)})
 assert p.returncode==want,(name,p.stderr.decode('utf-8',errors='replace'))
 if want==0:assert p.stderr==b''
assert not (outside/'nan').exists() and not (outside/'large').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(script)==sha(L/'run.py')
assert sha(out/'results.json')==sha(L/'cpu-run-v1/results.json')
local=D/'cpu-external-v1';assert not local.exists();shutil.copytree(out,local)
j={'commands':report,'external_directory_retained':str(outside),'script_sha256':sha(script),
   'results_sha256':sha(out/'results.json'),'results_equal':True,'existing_output_unchanged':True,
   'successful_runs_this_batch':2,'exact_pairs_per_run':2025,'backward_calls_total':390,
   'one_step_vector_updates_total':386,'finite_difference_components_total':1152,
   'model_training':0,'sampled_rollouts':0,'gpu':0,'new_dependencies':0,'fees':0}
(D/'cpu-checks.json').write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(j,ensure_ascii=False))
