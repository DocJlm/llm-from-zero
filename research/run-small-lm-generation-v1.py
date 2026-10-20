from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/121-small-lm-project'
OUT=LAB/'results/generation-v1';OUT.mkdir(parents=True,exist_ok=False)
PY=ROOT/'.venv-dense/Scripts/python.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(name,value):
    with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
names=['generate_v1.py','generation-plan-v1.json','test_generate_v1.py','audit_generation_v1.py','model_v1.py','train_v1.py','prepare_v1.py','profiles-v1.json']
inputs=[{'path':(LAB/n).relative_to(ROOT).as_posix(),'bytes':(LAB/n).stat().st_size,'sha256':sha((LAB/n).read_bytes())} for n in names]
write('before-execution-inputs.json',inputs)
checkpoints={'retain':LAB/'results/cpu-stage-v1/continuous/checkpoint-000012.pt',
             'dedup':LAB/'results/cpu-stage-v1/dedup/checkpoint-000012.pt'}
expected={'retain':'1fedfb9a0b2e81d8d361932f814acdf53a5a5b8516b58cb159bd85c5e3f0ab26',
          'dedup':'ab88165d29e3b3a1dcbf842171f66ab3c1084ed0bfbcaca649570ae569da5920'}
assert all(sha(p.read_bytes())==expected[k] for k,p in checkpoints.items())
write('checkpoint-inputs.json',[{'condition':k,'path':p.relative_to(ROOT).as_posix(),'sha256':expected[k]} for k,p in checkpoints.items()])
commands=[]
def execute(name,args,cwd=ROOT,expected_code=0):
    argv=[str(PY),'-X','utf8',*map(str,args)];started=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as out,(OUT/(name+'.stderr')).open('xb') as err:
        r=subprocess.run(argv,cwd=cwd,stdout=out,stderr=err)
    row={'name':name,'argv':argv,'cwd':str(cwd),'exit_code':r.returncode,'expected_exit_code':expected_code,'process_seconds':time.perf_counter()-started}
    commands.append(row)
    with (OUT/'commands.json').open('w',encoding='utf-8') as f:json.dump(commands,f,indent=2);f.write('\n')
    print(json.dumps(row),flush=True)
    if r.returncode!=expected_code:raise SystemExit(r.returncode or 1)
execute('preflight',['-m','unittest','test_generate_v1.py'],LAB)
for condition,path in checkpoints.items():
    execute(condition,[LAB/'generate_v1.py','--checkpoint',path,'--expected-sha256',expected[condition],
                       '--plan',LAB/'generation-plan-v1.json','--output',OUT/condition])
execute('audit',[LAB/'audit_generation_v1.py','--results',OUT,'--retain-checkpoint',checkpoints['retain'],
                 '--dedup-checkpoint',checkpoints['dedup'],'--output',OUT/'audit.json'],OUT)
before={p.relative_to(OUT/'retain').as_posix():sha(p.read_bytes()) for p in (OUT/'retain').rglob('*') if p.is_file()}
execute('existing-refusal',[LAB/'generate_v1.py','--checkpoint',checkpoints['retain'],'--expected-sha256',expected['retain'],
                            '--plan',LAB/'generation-plan-v1.json','--output',OUT/'retain'],expected_code=1)
assert before=={p.relative_to(OUT/'retain').as_posix():sha(p.read_bytes()) for p in (OUT/'retain').rglob('*') if p.is_file()}
assert all(sha((ROOT/x['path']).read_bytes())==x['sha256'] for x in inputs)
assert all(sha(p.read_bytes())==expected[k] for k,p in checkpoints.items())
audit=json.loads((OUT/'audit.json').read_bytes());assert audit['passed']
write('report.json',{'passed':True,'commands':commands,'preflight_methods':7,'samples':audit['samples'],
                     'sources_and_checkpoint_bytes_unchanged':True,'existing_output_unchanged':True,
                     'model_optimized':False,'GPU_used':False,'scientific_effect_claim':False})
print(json.dumps({'passed':True,'samples':len(audit['samples']),'all_saved_and_replayed':True}),flush=True)
