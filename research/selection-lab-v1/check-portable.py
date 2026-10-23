from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/139-workflow-selection'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf8').splitlines()]
archive=D/'lab139-workflow-selection-v1.zip';assert sha(archive)==read(D/'package.json')['sha256']
tmpbase=Path(tempfile.gettempdir()).resolve();out=Path(tempfile.mkdtemp(prefix='Lab139 中文 空格 ',dir=tmpbase)).resolve();assert out.parent==tmpbase and not out.is_relative_to(R)
run_dir=out/'读者 实验';run_dir.mkdir();commands=[]
(D/'portable-start.json').write_text(json.dumps({'directory':str(out),'outside_repository':True,'known_created_directory':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
with zipfile.ZipFile(archive) as z:
    for name in z.namelist():
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        target=(run_dir/name).resolve();assert target.is_relative_to(run_dir)
    z.extractall(run_dir)
for entry in read(run_dir/'MANIFEST.json')['files']:assert sha(run_dir/entry['path'])==entry['sha256']
specs=[('data',['build-data.py','--output','my-data']),('data-check',['check-data.py','--data','my-data','--output','my-data-check']),('probability',['probability.py','--output','my-probability']),('control',['run.py','--data','my-data','--output','my-control','--include-invalid-test-selection']),('requests',['export-requests.py','--data','my-data','--output','my-requests']),('budget',['resource-budget.py','--output','my-budget']),('model',['check-model.py','--requests','my-requests/requests.jsonl','--output','my-model-check'])]
for label,args in specs:
    cmd=[sys.executable,'-B','-X','utf8',*args];start=time.time()
    with (D/('portable-'+label+'.log')).open('xb') as log:proc=subprocess.run(cmd,cwd=run_dir,stdout=log,stderr=subprocess.STDOUT)
    row={'label':label,'command':cmd,'exit_code':proc.returncode,'seconds':time.time()-start};commands.append(row)
    (D/'portable-progress.json').write_text(json.dumps({'directory':str(out),'commands':commands},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if proc.returncode:raise RuntimeError(row)
for old,new in [('data-v1','my-data'),('requests-train-v1','my-requests'),('data-check-v1','my-data-check'),('probability-v1','my-probability'),('budget-v1','my-budget')]:
    for p in (L/old).rglob('*'):
        if p.is_file():assert p.read_bytes()==(run_dir/new/p.relative_to(L/old)).read_bytes(),str(p)
controls=0
for original in (L/'control-v1').glob('*.jsonl'):
    a=rows(original);b=rows(run_dir/'my-control'/original.name);assert len(a)==len(b)
    for x,y in zip(a,b):
        x.pop('scripted_total_seconds');y.pop('scripted_total_seconds');assert x==y
        controls+=1
assert read(run_dir/'my-control/results.json')['selected']==read(L/'control-v1/results.json')['selected']=='full-1'
a=read(L/'model-check-v2/results.json');b=read(run_dir/'my-model-check/results.json')
for k in ['passed','parameters','seed','loss','loss_FP32_absolute_error','gradient_FP32_max_absolute_error','gradient_accumulation_max_absolute_error','two_update_micro_losses','actual_counts','corruption_rejections','request_source_sha256','script_sha256','model_source_sha256']:assert a[k]==b[k],k
assert [x['final_parameter_sha256'] for x in a['replays']]==[x['final_parameter_sha256'] for x in b['replays']]
model_dest=D/'portable-model-results.json';model_dest.write_bytes((run_dir/'my-model-check/results.json').read_bytes())
# Reject existing output and invalid split without changing any files.
before={p.relative_to(run_dir).as_posix():sha(p) for p in run_dir.rglob('*') if p.is_file()};negative=[]
for args in [['build-data.py','--output','my-data'],['export-requests.py','--data','my-data','--split','test','--output','should-not-exist']]:
    proc=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=run_dir,capture_output=True);assert proc.returncode!=0
    negative.append({'args':args,'exit_code':proc.returncode,'diagnostic':(proc.stdout+proc.stderr).decode('utf8')[-1200:]})
after={p.relative_to(run_dir).as_posix():sha(p) for p in run_dir.rglob('*') if p.is_file()};assert before==after and not (run_dir/'should-not-exist').exists()
# Every path is resolved and constrained to the specifically created temp root.
all_paths=list(out.rglob('*'));assert all(p.resolve().is_relative_to(out) for p in all_paths) and out.parent==tmpbase and out.name.startswith('Lab139 中文 空格 ')
for p in all_paths:
    if p.is_file():p.unlink()
for p in sorted((p for p in all_paths if p.is_dir()),key=lambda p:len(p.parts),reverse=True):p.rmdir()
out.rmdir();assert not out.exists()
result={'passed':True,'archive_sha256':sha(archive),'commands':commands,'external_path':str(out),'outside_temp_removed':True,'exact_data_requests_probability_budget_and_data_check':True,'control_rows_equal_excluding_walltime':controls,'model_numeric_and_restore_equal':True,'model_actual_counts':b['actual_counts'],'negative_CLI_no_write':negative,'scope':'Seven readercommands,includingCPUdiagnostic;notfulltraining or realmodelgeneration'}
(D/'portable-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'commands':len(commands),'control_rows':controls,'model_counts':b['actual_counts'],'outside_temp_removed':True}))
