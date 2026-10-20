from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/121-small-lm-project'
OUT=ROOT/'research/small-lm-project-public-intake-v1'
PY=ROOT/'.venv-dense/Scripts/python.exe'
names=['train_distributed_v1.py','distributed-contract-v1.json','test_distributed_contract_v1.py','model_v1.py','train_v1.py','prepare_v1.py','profiles-v1.json']
inputs=[{'path':(LAB/n).relative_to(ROOT).as_posix(),'sha256':hashlib.sha256((LAB/n).read_bytes()).hexdigest()} for n in names]
with (OUT/'distributed-contract-v2-inputs.json').open('x',encoding='utf-8') as f:json.dump(inputs,f,indent=2);f.write('\n')
args=[str(PY),'-X','utf8','-m','unittest','test_distributed_contract_v1.py'];started=time.perf_counter()
with (OUT/'distributed-contract-v2.stdout').open('xb') as out,(OUT/'distributed-contract-v2.stderr').open('xb') as err:
    r=subprocess.run(args,cwd=LAB,stdout=out,stderr=err)
report={'argv':args,'cwd':str(LAB),'exit_code':r.returncode,'process_seconds':time.perf_counter()-started,
        'scope':'six single-process CPU arithmetic, scorer, digest and gate methods including actual equal-stream refusal; not a DDP pass'}
with (OUT/'distributed-contract-v2.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps(report))
raise SystemExit(r.returncode)
