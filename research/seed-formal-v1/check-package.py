from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/157-warehouse-route';A=R/'docs/public/labs/157-warehouse-route'
sys.path.insert(0,str(L))
from route_io import write_json,read_jsonl
from independent_score import score
temp=Path(tempfile.mkdtemp(prefix='seed-formal-source-v1-'));unpacked=temp/'source';unpacked.mkdir()
with zipfile.ZipFile(A/'warehouse-source-v1.zip') as z:
    assert all(not n.startswith('/') and '..' not in Path(n).parts for n in z.namelist());z.extractall(unpacked)
manifest=json.loads((unpacked/'SOURCE-MANIFEST.json').read_text(encoding='utf8'))
for f in manifest['files']:assert hashlib.sha256((unpacked/f['path']).read_bytes()).hexdigest()==f['sha256']
outside=unpacked/'labs/157-warehouse-route';env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'
commands=[['test_routes.py'],['run_plan.py','--verify','plans/full-cpu-v1.json'],
 ['route_cli.py','data','--seed','17','--out','data-rebuilt'],
 ['route_cli.py','baseline','--inputs','data-v1/diagnostic/test/inputs.jsonl','--out','baseline-new'],
 ['score_cli.py','--inputs','data-v1/diagnostic/test/inputs.jsonl','--responses','baseline-new/planner-responses.jsonl','--out','score-new.json']]
results=[]
for i,args in enumerate(commands):
    command=[sys.executable,'-B','-E','-s',*args];process=subprocess.run(command,cwd=outside,env=env,capture_output=True)
    (D/f'outside-{i:02d}.log').write_bytes(process.stdout+process.stderr);assert process.returncode==0,(i,process.stderr.decode('utf8','replace'))
    results.append({'command':args,'exit_code':0})
original=L/'data-v1';files=[p.relative_to(original) for p in original.rglob('*') if p.is_file()]
for rel in files:assert (original/rel).read_bytes()==(outside/'data-rebuilt'/rel).read_bytes()
tasks=read_jsonl(L/'data-v1/diagnostic/test/inputs.jsonl');responses=read_jsonl(outside/'baseline-new/planner-responses.jsonl')
assert json.loads((outside/'score-new.json').read_text(encoding='utf8'))==score(tasks,responses)
assert score(tasks,responses)['successes']==8
reused={}
for name in ['warehouse-score-v1.zip','warehouse-neural-v1.zip','warehouse-prefix-queue-v1.zip']:
    original=L/'packages'/name;copied=A/name;assert original.read_bytes()==copied.read_bytes()
    with zipfile.ZipFile(copied) as z:
        bad=z.testzip();assert bad is None;reused[name]={'members':len(z.namelist()),'sha256':hashlib.sha256(copied.read_bytes()).hexdigest()}
result={'external_root':str(temp),'source_files_verified':len(manifest['files']),'source_members':len(manifest['files'])+1,
    'data_regenerated_equal_files':len(files),'commands':results,'analytical_planner_score':[8,8],
    'original_specialized_packages':reused,'new_model_forward_calls':0,'new_backward_calls':0,'new_optimizer_updates':0}
write_json(D/'package-check.json',result);print({k:v for k,v in result.items() if k not in ('commands','original_specialized_packages')})
