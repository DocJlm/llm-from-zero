from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/117-replication-target'
OUT=LAB/'results/reference-v1'
OUT.mkdir(parents=True,exist_ok=False)
python=ROOT/'.venv-dense/Scripts/python.exe'
upstream=ROOT/'.references/adaptation-primary/microsoft/LoRA/loralib/layers.py'
sources=[]
for path in [LAB/name for name in ['fixture-v1.json','protocol-v1.json','oracle_v1.py','replicate_v1.py','test_contract_v1.py']]:
    raw=path.read_bytes();(OUT/path.name).write_bytes(raw)
    sources.append({'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
(OUT/'before-execution-sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
commands=[
    ('contract-checks',[str(python),'-X','utf8','-m','unittest','discover','-s',str(LAB),'-p','test_contract_v1.py','-v']),
    ('upstream-linear',[str(python),'-X','utf8',str(LAB/'replicate_v1.py'),'--layers',str(upstream),'--output',str(OUT/'execution')])
]
records=[]
for name,argv in commands:
    start=time.perf_counter();result=subprocess.run(argv,cwd=ROOT,capture_output=True)
    (OUT/(name+'.stdout')).write_bytes(result.stdout);(OUT/(name+'.stderr')).write_bytes(result.stderr)
    records.append({'name':name,'argv':argv,'exit_code':result.returncode,'seconds':time.perf_counter()-start})
    (OUT/'command-status.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(records[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
report=json.loads((OUT/'execution/report.json').read_text(encoding='utf-8'))
assert report['passed'] and len(report['cases'])==9 and report['paper_training_reproduced'] is False
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'execution').iterdir()}
refused=subprocess.run(commands[1][1],cwd=ROOT,capture_output=True)
(OUT/'existing-output.stdout').write_bytes(refused.stdout);(OUT/'existing-output.stderr').write_bytes(refused.stderr)
assert refused.returncode!=0
assert before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'execution').iterdir()}
records.append({'name':'existing_output_refused','argv':commands[1][1],'exit_code':refused.returncode,'expected_failure':True,'original_bytes_unchanged':True})
validation={'passed':True,'scope':'six contract checks, one finite upstream Linear execution with nine cases/45 states, existing-output refusal; no old Lab53 rerun or model training',
            'sources':sources,'commands':records,'upstream_linear_executed':True,'paper_training_reproduced':False,'gpu_used':False}
(OUT/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'contract_checks':6,'cases':9,'states':45,'commands':len(records),'upstream_linear_executed':True,'paper_training_reproduced':False}))
