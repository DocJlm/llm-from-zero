from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';A=R/'docs/public/labs/158-two-counter'
temp=Path(tempfile.mkdtemp(prefix='seed-oss-formal-v1-'));unpacked=temp/'source';unpacked.mkdir()
with zipfile.ZipFile(A/'two-counter-source-v1.zip') as z:
 assert all(not n.startswith('/') and '..' not in Path(n).parts for n in z.namelist());assert z.testzip() is None;z.extractall(unpacked)
manifest=json.loads((unpacked/'SHA256SUMS.json').read_bytes())
for rel,h in manifest.items():assert hashlib.sha256((unpacked/rel).read_bytes()).hexdigest()==h
outside=unpacked/'labs/158-two-counter';env=dict(os.environ);env.pop('PYTHONPATH',None);env['PYTHONDONTWRITEBYTECODE']='1'
commands=[['test_counter.py'],['counter_cli.py','data','--seed','17','--out','data-rebuilt'],['counter_cli.py','reference','--inputs','data-v1/diagnostic/test/inputs.jsonl','--out','reference-new'],['score_cli.py','--inputs','data-v1/diagnostic/test/inputs.jsonl','--responses','reference-new/responses.jsonl','--out','score-new.json']]
for i,args in enumerate(commands):
 p=subprocess.run([sys.executable,'-B','-E','-s',*args],cwd=outside,env=env,capture_output=True);(D/f'outside-{i:02d}.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(i,p.stderr.decode('utf8','replace'))
files=[p.relative_to(L/'data-v1') for p in (L/'data-v1').rglob('*') if p.is_file()]
for rel in files:assert (L/'data-v1'/rel).read_bytes()==(outside/'data-rebuilt'/rel).read_bytes()
score=json.loads((outside/'score-new.json').read_bytes());assert score['successes']==8
plan=json.loads((outside/'full-plan-v1/plan.json').read_bytes());locks=plan['locks'];checked=0
for group,prefix in [('sources',''),('data_files',''),('configs','configs/')]:
 for rel,h in locks[group].items():assert hashlib.sha256((outside/(prefix+rel)).read_bytes()).hexdigest()==h;checked+=1
reused={}
for name in ['two-counter-score-v2.zip','two-counter-neural-v1.zip','two-counter-queue-v1.zip']:
 assert (A/name).read_bytes()==(L/'portable'/name).read_bytes()
 with zipfile.ZipFile(A/name) as z:assert z.testzip() is None;reused[name]=len(z.namelist())
out={'passed':True,'external_root':str(temp),'members':len(manifest)+1,'verified_member_hashes':len(manifest),'data_rebuilt_files':len(files),'full_plan_locks_verified':checked,'standard_library_commands':commands,'independent_score':[8,8],'specialized_packages_preserved':reused,'neural_calls':0,'backwards':0,'updates':0}
(D/'package-check.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(out))
