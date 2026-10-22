from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests'
before={p.relative_to(L).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in L.rglob('*') if p.is_file()}
cases=[('existing-arithmetic','run.py',['--out',str(L/'arithmetic-v1')],False),('existing-data','build-data.py',['--out',str(L/'data-v1')],False),('existing-data-check','check-data.py',['--data',str(L/'data-v1'),'--out',str(L/'data-check-v1')],False),('existing-budget','resource-budget.py',['--out',str(L/'design-budget-v1')],False),('existing-model','check-model.py',['--data',str(L/'data-v1'),'--out',str(L/'model-check-v3')],False)]
rows=[]
with tempfile.TemporaryDirectory(prefix='lab138-cli-') as tmp:
 target=Path(tmp)
 for script in ['run.py','check-data.py','check-model.py']:
  args=['--out',str(target/script)]
  if script!='run.py':args=['--data',str(L/'data-v1'),*args]
  cases.append(('optimized-'+script,script,args,True))
 for name,script,args,optimized in cases:
  argv=[sys.executable,'-B','-X','utf8',*(['-O'] if optimized else []),str(L/script),*args]
  p=subprocess.run(argv,cwd=target,capture_output=True)
  assert p.returncode!=0
  rows.append({'case':name,'exit_code':p.returncode,'output':(p.stdout+p.stderr).decode('utf8',errors='replace')})
 assert list(target.iterdir())==[]
after={p.relative_to(L).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in L.rglob('*') if p.is_file()};assert before==after
(D/'cli-check.json').write_text(json.dumps({'passed':True,'cases':rows,'source_output_bytes_unchanged':True,'temporary_path_removed':not target.exists(),'model_forwards':0},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'rejections':len(rows),'files_unchanged':len(before)}))
