from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time

D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/163-operation-order';S=R/'.references/operation-order-cpu-v1'
PY=R/'.venv-resolution/Scripts/python.exe'
def rec(p):
    b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def run(label,args):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.perf_counter()
    result=subprocess.run([str(PY),'-B','-X','utf8',*args],cwd=R,capture_output=True)
    elapsed=time.perf_counter()-t
    out=D/(label+'.stdout.log');err=D/(label+'.stderr.log');out.write_bytes(result.stdout);err.write_bytes(result.stderr)
    status=dict(command=[str(PY),'-B','-X','utf8',*args],started_at=started,elapsed_seconds=elapsed,exit_code=result.returncode,stdout=rec(out),stderr=rec(err))
    save(D/(label+'.status.json'),status);print(json.dumps(dict(label=label,exit_code=result.returncode,elapsed_seconds=elapsed)),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
    return result.stdout

save(D/'initial-observations.json',dict(initial_unit_tests=dict(tool_chunk='089b06',exit_code=0,tests=9,permutation_cases=37632,invalid_output_subcases=18),
    first_unsealed_run=dict(tool_chunk='577ba2',exit_code=0,universe_worlds=5917),
    first_semantic_verification=dict(tool_chunk='a2f206',exit_code=0,identity_verified=False),
    refinement='Changed wrong microbatch illustration to 15 times mean of micro means, isolating unequal micro sizes instead of also dropping a global factor; added strict manifest key/version checks.',
    previous_raw_run_preserved=True,new_reading_credit=0))
run('tests-v2',['labs/163-operation-order/test_contracts.py'])
run('unsealed-v2',['labs/163-operation-order/run.py','--output','.references/operation-order-cpu-v1/unsealed-v2'])
run('verify-unsealed-v2',['labs/163-operation-order/verify_saved.py','.references/operation-order-cpu-v1/unsealed-v2','--allow-unsealed'])
manifest=json.loads((S/'unsealed-v2/file-manifest.json').read_bytes())
anchor={k:manifest[k] for k in ['version','files','sources']}
with (L/'expected.json').open('xb') as f:f.write((json.dumps(anchor,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode())
run('reference-v1',['labs/163-operation-order/run.py','--output','labs/163-operation-order/reference-run'])
run('verify-reference-v1',['labs/163-operation-order/verify_saved.py','labs/163-operation-order/reference-run'])
save(D/'reference-identity.json',dict(anchor=rec(L/'expected.json'),source_files=len(anchor['sources']),stable_data_files=len(anchor['files']),
    reference_files=[rec(p) for p in sorted((L/'reference-run').iterdir())],full_training=False))
