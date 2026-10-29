from pathlib import Path
import datetime,hashlib,json,subprocess,time
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/163-operation-order';S=R/'.references/operation-order-cpu-v1';PY=R/'.venv-resolution/Scripts/python.exe'
def rec(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def run(label,args):
    command=[str(PY),'-B','-X','utf8',*args];t=time.perf_counter();at=datetime.datetime.now(datetime.timezone.utc).isoformat()
    p=subprocess.run(command,cwd=R,capture_output=True);elapsed=time.perf_counter()-t
    out=D/(label+'.stdout.log');err=D/(label+'.stderr.log');out.write_bytes(p.stdout);err.write_bytes(p.stderr)
    save(D/(label+'.status.json'),dict(command=command,started_at=at,elapsed_seconds=elapsed,exit_code=p.returncode,stdout=rec(out),stderr=rec(err)))
    print(json.dumps(dict(label=label,exit_code=p.returncode,elapsed_seconds=elapsed)),flush=True)
    if p.returncode:raise SystemExit(p.returncode)

old=json.loads((D/'lab-lock.json').read_bytes())['files']
for row in old:
    rel=Path(row['path']).relative_to('labs/163-operation-order');b=(S/'prior-split-draft'/rel).read_bytes()
    assert hashlib.sha256(b).hexdigest()==row['sha256']
save(D/'split-refinement.json',dict(reason='Group all targets of one start/add/subtract configuration to prevent cross-split exposure to the same base problem.',
    earlier_23_files_preserved=True,earlier_package='package-v1/operation-order-v1.zip',earlier_package_superseded=True,
    preliminary_discovery_tool_chunk='97b9b0',total_configurations=1568,eligible_configurations=866,reachable_worlds=5917,
    final_configuration_split=[192,32,32],selected_targets_per_configuration=4,
    tradeoff='At least four reachable targets is a selection restriction; documented, not a claim about all tasks.'))
run('tests-v3',['labs/163-operation-order/test_contracts.py'])
run('grouped-draft-v2',['labs/163-operation-order/run.py','--output','.references/operation-order-cpu-v1/grouped-draft-v2'])
run('verify-grouped-draft-v2',['labs/163-operation-order/verify_saved.py','.references/operation-order-cpu-v1/grouped-draft-v2','--allow-unsealed'])
manifest=json.loads((S/'grouped-draft-v2/file-manifest.json').read_bytes());anchor={k:manifest[k] for k in ['version','files','sources']}
(L/'expected.json').write_bytes((json.dumps(anchor,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode())
run('grouped-final-v2',['labs/163-operation-order/run.py','--output','.references/operation-order-cpu-v1/grouped-final-v2'])
run('verify-grouped-final-v2',['labs/163-operation-order/verify_saved.py','.references/operation-order-cpu-v1/grouped-final-v2'])
final=S/'grouped-final-v2';reference=L/'reference-run'
assert reference.resolve().is_relative_to(L.resolve()) and {p.name for p in reference.iterdir()}=={p.name for p in final.iterdir()}
for p in final.iterdir():
    target=reference/p.name;assert target.resolve().is_relative_to(reference.resolve());target.write_bytes(p.read_bytes())
for p in final.iterdir():assert p.read_bytes()==(reference/p.name).read_bytes()
save(D/'reference-identity-v2.json',dict(anchor=dict(path='labs/163-operation-order/expected.json',**rec(L/'expected.json')),
    source_files=14,stable_data_files=7,configuration_split=[192,32,32],lab_reference_equals_verified_grouped_final=True,
    reference_files=[dict(path=p.relative_to(R).as_posix(),**rec(p)) for p in sorted(reference.iterdir())],full_training=False))

code=(D/'package-and-qa.py').read_text('utf8')
replacements={
 "    command=[str(PY)":"    label=label.replace('-v1','-v2')\n    command=[str(PY)",
 "out=D/'package-v1'":"out=D/'package-v2'", "qa=S/'package-qa'":"qa=S/'package-qa-v2'",
 "negative=S/'negative-controls'":"negative=S/'negative-controls-v2'",'isolated_tests=9':'isolated_tests=10',
 "save(D/'package-check.json'":"save(D/'package-check-v2.json'", "save(D/'lab-lock.json'":"save(D/'lab-lock-v2.json'"}
for old,new in replacements.items():
    assert code.count(old)==1,old;code=code.replace(old,new)
with (D/'package-and-qa-v2.py').open('x',encoding='utf8',newline='\n') as f:f.write(code)
