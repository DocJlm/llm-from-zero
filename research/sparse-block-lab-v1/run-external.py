from pathlib import Path
import hashlib,json,subprocess,sys,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks'
root=R/'.references/lab140-external-run-v2/中文 空格';assert not root.exists();root.mkdir(parents=True)
archive=D/'lab140-sparse-blocks-v2.zip'
with zipfile.ZipFile(archive) as z:
    for n in z.namelist():
        p=(root/n).resolve();assert p.is_relative_to(root.resolve()) and '\\' not in n and not n.startswith('/')
    z.extractall(root)
cwd=root/'140-sparse-blocks';manifest=json.loads((cwd/'MANIFEST.json').read_bytes())
for row in manifest['files']:assert hashlib.sha256((cwd/row['path']).read_bytes()).hexdigest()==row['sha256']
commands=[('data',['build-data.py','--output','rerun-data']),('data-check',['check-data.py','--data','rerun-data','--output','rerun-data-check']),
 ('reference',['run-reference.py','--output','rerun-reference']),('control',['run-retrieval.py','--data','rerun-data','--output','rerun-controls']),
 ('budget',['resource-budget.py','--output','rerun-budget']),('model',['check-model.py','--data','rerun-data','--output','rerun-model'])]
results=[]
for name,args in commands:
    started=time.perf_counter();p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=cwd,capture_output=True)
    (D/(f'external-{name}.stdout')).write_bytes(p.stdout);(D/(f'external-{name}.stderr')).write_bytes(p.stderr)
    row={'name':name,'argv':[sys.executable,'-B','-X','utf8',*args],'cwd':str(cwd),'exit_code':p.returncode,'seconds':time.perf_counter()-started};results.append(row)
    (D/'external-commands.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'command':name,'exit_code':p.returncode}),flush=True)
    if p.returncode:raise SystemExit(p.returncode)
checks=[]
mapping={'data-v1':'rerun-data','data-check-v2':'rerun-data-check','reference-v2':'rerun-reference','control-v1':'rerun-controls','budget-v1':'rerun-budget','model-check-v3':'rerun-model'}
for src,dst in mapping.items():
    for p in sorted((L/src).rglob('*')):
        if not p.is_file():continue
        q=cwd/dst/p.relative_to(L/src);same=p.read_bytes()==q.read_bytes()
        checks.append({'reference':p.relative_to(R).as_posix(),'rerun':q.relative_to(R).as_posix(),'equal_bytes':same,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()})
        assert same,p.name
# Meaningful CLI rejection: no overwrite and no output on invalid input.
before={p.relative_to(cwd/'rerun-reference').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (cwd/'rerun-reference').rglob('*') if p.is_file()}
p=subprocess.run([sys.executable,'-B','run-reference.py','--output','rerun-reference'],cwd=cwd,capture_output=True)
assert p.returncode!=0
after={p.relative_to(cwd/'rerun-reference').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (cwd/'rerun-reference').rglob('*') if p.is_file()};assert before==after
(D/'external-overwrite-rejection.stderr').write_bytes(p.stderr)
result={'passed':True,'package_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'external_cwd':str(cwd),'commands':results,'all_reference_outputs_equal_bytes':True,'compared_files':checks,'overwrite_rejected_unchanged':True,'new_model_counts':json.loads((cwd/'rerun-model/results.json').read_bytes())['actual_counts'],'cleanup':'retained temporarily until verification recorded'}
(D/'external-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'commands':6,'matching_files':len(checks)}))
