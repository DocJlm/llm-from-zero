from pathlib import Path,PurePosixPath
import datetime,hashlib,json,shutil,subprocess,time,zipfile

D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/163-operation-order';S=R/'.references/operation-order-cpu-v1';PY=R/'.venv-resolution/Scripts/python.exe'
def dump(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def rec(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def run(label,cwd,args,expected=0,optimize=False):
    label=label.replace('-v1','-v2')
    command=[str(PY),'-B','-X','utf8']+(['-O'] if optimize else [])+args
    started=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.perf_counter()
    p=subprocess.run(command,cwd=cwd,capture_output=True);elapsed=time.perf_counter()-t
    out=D/(label+'.stdout.log');err=D/(label+'.stderr.log');out.write_bytes(p.stdout);err.write_bytes(p.stderr)
    save(D/(label+'.status.json'),dict(command=command,cwd=str(cwd),started_at=started,elapsed_seconds=elapsed,exit_code=p.returncode,
        expected_exit=expected,stdout=rec(out),stderr=rec(err)))
    assert p.returncode==expected,(label,p.returncode,p.stderr.decode('utf8',errors='replace'))
    print(json.dumps(dict(label=label,exit_code=p.returncode,elapsed_seconds=elapsed)),flush=True)
    return p

files=sorted(p for p in L.rglob('*') if p.is_file());assert len(files)==23
manifest=dict(version='operation-order-v1',scope='Original CPU A package; B/C/D are complete designs, no neural training run.',
    files={p.relative_to(L).as_posix():rec(p) for p in files})
out=D/'package-v2';out.mkdir();archive=out/'operation-order-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,b in [(p.relative_to(L).as_posix(),p.read_bytes()) for p in files]+[('PACKAGE-MANIFEST.json',dump(manifest))]:
        info=zipfile.ZipInfo('operation-order-v1/'+name,date_time=(2026,10,29,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
qa=S/'package-qa-v2';qa.mkdir()
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.infolist())==24
    for name in z.namelist():
        path=PurePosixPath(name);assert not path.is_absolute() and '..' not in path.parts and path.parts[0]=='operation-order-v1'
        assert (qa/Path(*path.parts)).resolve().is_relative_to(qa.resolve())
    z.extractall(qa)
root=qa/'operation-order-v1'
for name,identity in manifest['files'].items():assert rec(root/name)==identity
run('isolated-tests-v1',root,['test_contracts.py'])
run('isolated-reference-verify-v1',root,['verify_saved.py','reference-run'])
run('isolated-rerun-v1',root,['run.py','--output','fresh-run'])
run('isolated-rerun-verify-v1',root,['verify_saved.py','fresh-run'])
for p in (L/'reference-run').iterdir():assert p.read_bytes()==(root/'fresh-run'/p.name).read_bytes()

negative=S/'negative-controls-v2';shutil.copytree(L,negative)
before={p.relative_to(negative).as_posix():rec(p) for p in negative.rglob('*') if p.is_file()};assert len(before)==23
p=run('reject-optimized-run-v1',negative,['run.py','--output','must-not-exist'],expected=1,optimize=True)
assert b'optimized_python_not_supported' in p.stderr and not (negative/'must-not-exist').exists()
p=run('reject-optimized-verifier-v1',negative,['verify_saved.py','reference-run'],expected=1,optimize=True)
assert b'optimized_python_not_supported' in p.stderr
p=run('reject-existing-output-v1',negative,['run.py','--output','reference-run'],expected=1)
assert b'FileExistsError' in p.stderr

targets=[negative/'reference-run/metrics.json',negative/'expected.json',negative/'reference-run/file-manifest.json']
original={p:p.read_bytes() for p in targets}
metrics=json.loads(targets[0].read_bytes());metrics['candidate_rows'][0]['certificate_correct']-=1
metrics['candidate_rows'][0]['correct_over_all']['numerator']-=1;targets[0].write_bytes(dump(metrics))
anchor=json.loads(targets[1].read_bytes());anchor['files']['metrics.json']=rec(targets[0]);targets[1].write_bytes(dump(anchor))
filemanifest=json.loads(targets[2].read_bytes());filemanifest['files']['metrics.json']=rec(targets[0]);filemanifest['identity_anchor']=rec(targets[1]);targets[2].write_bytes(dump(filemanifest))
p=run('reject-forged-metrics-anchor-v1',negative,['verify_saved.py','reference-run'],expected=1)
assert b'oracle.expected_metrics' in p.stderr and b'semantic_mismatch' in p.stderr
for path,b in original.items():path.write_bytes(b)
after={p.relative_to(negative).as_posix():rec(p) for p in negative.rglob('*') if p.is_file()};assert after==before
run('restored-negative-copy-verify-v1',negative,['verify_saved.py','reference-run'])

metrics=json.loads((L/'reference-run/metrics.json').read_bytes())
mech=json.loads((L/'reference-run/mechanisms.json').read_bytes())
result=dict(passed=True,archive=dict(path=archive.relative_to(R).as_posix(),**rec(archive)),package_members=24,lab_files=23,
    isolated_tests=10,independent_reference_and_rerun_verified=True,all_eight_reference_artifacts_byte_equal=True,
    negative_controls=4,forged_identity_reached_semantic_metric_reconstruction=True,negative_copy_restored_exactly=True,
    candidate_overall=[x for x in metrics['candidate_rows'] if x['split']=='all'],
    group_overall=[x for x in metrics['group_rows'] if x['split']=='all'],solution_count_histogram=metrics['solution_count_histogram'],
    loss_objective=mech['normalization']['objective'],wrong_microbatch_estimate=mech['normalization']['wrong_equal_microbatch_scaled_estimate'],
    stale_cache_outputs=[mech['stale_cache']['stale_output'],mech['stale_cache']['recomputed_output']],
    python=subprocess.check_output([str(PY),'--version']).decode().strip(),full_neural_training=False,GPU_calls=0)
save(D/'package-check-v2.json',result)
save(D/'lab-lock-v2.json',dict(files=[dict(path=p.relative_to(R).as_posix(),**rec(p)) for p in files]))
print(json.dumps({k:v for k,v in result.items() if k not in ['candidate_overall','group_overall','solution_count_histogram']}))
