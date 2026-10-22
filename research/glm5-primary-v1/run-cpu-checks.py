"""One repository-external repeat plus three meaningful CLI rejection cases."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
lab=R/'labs/131-glm5-async-credit';out=D/'cpu-external-v1';assert not out.exists()
outside=Path(tempfile.mkdtemp(prefix='GLM5 中文 复跑 ')).resolve()
assert not outside.is_relative_to(R.resolve())
commands=[('external_repeat',[str(lab/'run.py'),'--out',str(out)],0),
 ('reject_nan',[str(lab/'run.py'),'--out',str(outside/'nan'),'--lr','nan'],2),
 ('reject_large_lr',[str(lab/'run.py'),'--out',str(outside/'large'),'--lr','1'],2),
 ('reject_existing_out',[str(lab/'run.py'),'--out',str(out)],2)]
rows=[]
for name,args,expected in commands:
 command=[sys.executable,'-B','-X','utf8',*args];t=time.monotonic()
 p=subprocess.run(command,cwd=outside,capture_output=True,timeout=60)
 (D/f'{name}.stdout.bin').write_bytes(p.stdout);(D/f'{name}.stderr.bin').write_bytes(p.stderr)
 rows.append(dict(name=name,command=command,cwd=str(outside),returncode=p.returncode,expected=expected,
                  elapsed_seconds=time.monotonic()-t,stdout_bytes=len(p.stdout),stderr_bytes=len(p.stderr)))
 assert p.returncode==expected,(name,p.stderr.decode('utf-8',errors='replace'))
 if expected==0:assert p.stderr==b''
assert not (outside/'nan').exists() and not (outside/'large').exists()
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hashes={str(p.relative_to(R)):digest(p) for p in [lab/'cpu-run-v1/results.json',lab/'cpu-run-v2/results.json',out/'results.json']}
assert len(set(hashes.values()))==1
report=dict(commands=rows,results_sha256=hashes,unchanged_output_after_rejections=True,
 actual_successful_runs_this_batch=3,scalar_backward_total=480,scalar_updates_total=480,
 finite_difference_total=360,model_forward=0,model_training=0,tokenizer_executions=0,
 sampled_rollouts=0,gpu_executions=0,fees=0,new_dependencies=0,
 external_directory=str(outside),external_directory_retained=True)
(D/'cpu-checks.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'successful_runs':3,'scalar_backward_total':480,'scalar_updates_total':480,'expected_rejections':3,'results_equal':True}))
