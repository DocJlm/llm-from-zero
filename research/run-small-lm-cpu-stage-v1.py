from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=LAB/'results/cpu-stage-v1'
OUT.mkdir(parents=True,exist_ok=False)
PY=ROOT/'.venv-dense/Scripts/python.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
sources=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
         for p in sorted(LAB.rglob('*')) if p.is_file() and 'results' not in p.parts and '__pycache__' not in p.parts]
write('before-execution-sources.json',sources)
commands=[]
def execute(name,args,cwd=ROOT):
    started=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as out,(OUT/(name+'.stderr')).open('xb') as err:
        result=subprocess.run([str(PY),'-X','utf8',*map(str,args)],cwd=cwd,stdout=out,stderr=err)
    entry={'name':name,'argv':[str(PY),'-X','utf8',*map(str,args)],'cwd':str(cwd),'exit_code':result.returncode,'process_seconds':time.perf_counter()-started}
    commands.append(entry)
    with (OUT/'commands.json').open('w',encoding='utf-8') as f:json.dump(commands,f,indent=2);f.write('\n')
    print(json.dumps(entry),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
execute('preflight',['-m','unittest','test_training_v1.py'],LAB)
PREP=LAB/'results/data-stage-v2/prepared'
DIGEST=sha((PREP/'manifest.json').read_bytes())
common=[LAB/'train_v1.py','--prepared',PREP,'--expected-manifest-sha256',DIGEST]
execute('continuous',common+['--output',OUT/'continuous'])
execute('prefix',common+['--output',OUT/'prefix','--stop-after','5'])
prefix=json.loads((OUT/'prefix/checkpoint-000005.json').read_bytes())
execute('resumed',common+['--output',OUT/'resumed','--resume',OUT/'prefix/checkpoint-000005.pt','--resume-sha256',prefix['sha256']])
execute('dedup',common+['--output',OUT/'dedup','--condition','dedup'])
execute('audit',[LAB/'audit_cpu_v1.py','--prepared',PREP,'--expected-manifest-sha256',DIGEST,
                 '--continuous',OUT/'continuous','--prefix',OUT/'prefix','--resumed',OUT/'resumed','--dedup',OUT/'dedup','--output',OUT/'audit'],OUT)
assert all(sha((ROOT/x['path']).read_bytes())==x['sha256'] for x in sources)
audit=json.loads((OUT/'audit/audit.json').read_bytes())
assert audit['passed']
write('report.json',{'passed':True,'commands':commands,'sources_unchanged':True,'preflight_tests':5,
                     'scope':'CPU engineering on author fixture, not public-data deduplication research',
                     'new_updates_executed':36,'GPU_used':False,'scientific_study_pending':True,
                     'energy_and_currency_cost':None})
print(json.dumps({'passed':True,'new_updates':36,'scope':'CPU engineering'}),flush=True)
