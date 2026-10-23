from pathlib import Path
import hashlib,json,subprocess,sys,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/142-music-hierarchy';root=R/'.references/lab142-external-run/中文 空格';package=D/'lab142-music-hierarchy-v1.zip'
assert not root.exists();root.mkdir(parents=True)
with zipfile.ZipFile(package) as z:
    for name in z.namelist():
        target=(root/name).resolve();assert target.is_relative_to(root.resolve()) and name.startswith('142-music-hierarchy/') and '\\' not in name
    z.extractall(root)
cwd=root/'142-music-hierarchy';python=R/'.venv-resolution/Scripts/python.exe';jobs=[
 ('data',['build-data.py','--output','rerun-data']),
 ('data-check',['check-data.py','--data','rerun-data','--output','rerun-data-check']),
 ('fit',['fit-codebooks.py','--data','rerun-data','--output','rerun-codebooks']),
 ('codebook-check',['check-codebooks.py','--data','rerun-data','--codebooks','rerun-codebooks','--output','rerun-codebook-check']),
 ('reference',['run-reference.py','--output','rerun-reference']),
 ('budget',['resource-budget.py','--output','rerun-budget']),
 ('model',['check-model.py','--data','rerun-data','--codebooks','rerun-codebooks','--output','rerun-model']),
 ('material',['render-material.py','--data','rerun-data','--output','rerun-material']),
 ('material-check',['check-material.py','--material','rerun-material','--output','rerun-material-check'])]
commands=[]
for name,args in jobs:
    argv=[str(python),'-B','-X','utf8',*args];started=time.time();p=subprocess.run(argv,cwd=cwd,capture_output=True);(D/('external-'+name+'.stdout')).write_bytes(p.stdout);(D/('external-'+name+'.stderr')).write_bytes(p.stderr)
    commands.append({'name':name,'argv':argv,'cwd':str(cwd),'exit_code':p.returncode,'seconds':time.time()-started});(D/'external-commands.json').write_text(json.dumps(commands,ensure_ascii=False,indent=2)+'\n',encoding='utf8');assert p.returncode==0,name
pairs=[('rerun-data','data-v1'),('rerun-data-check','data-check-v1'),('rerun-codebooks','codebooks-v1'),('rerun-codebook-check','codebook-check-v1'),('rerun-reference','reference-v1'),('rerun-budget','budget-v1'),('rerun-model','model-check-v2'),('rerun-material','material-v1'),('rerun-material-check','material-check-v1')];checks=[]
for output,reference in pairs:
    a=cwd/output;b=L/reference;actual=sorted(p.relative_to(a).as_posix() for p in a.rglob('*') if p.is_file());expected=sorted(p.relative_to(b).as_posix() for p in b.rglob('*') if p.is_file());assert actual==expected
    for name in actual:
        data=(a/name).read_bytes();assert data==(b/name).read_bytes(),(output,name);checks.append({'output':output+'/'+name,'reference':reference+'/'+name,'sha256':hashlib.sha256(data).hexdigest()})
before={p.relative_to(cwd/'rerun-data').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (cwd/'rerun-data').rglob('*') if p.is_file()}
p=subprocess.run([str(python),'-B','-X','utf8','build-data.py','--output','rerun-data'],cwd=cwd,capture_output=True);(D/'external-overwrite-rejection.stderr').write_bytes(p.stderr);assert p.returncode!=0 and b'Output already exists' in p.stderr
after={p.relative_to(cwd/'rerun-data').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (cwd/'rerun-data').rglob('*') if p.is_file()};assert before==after
result={'passed':True,'package_sha256':hashlib.sha256(package.read_bytes()).hexdigest(),'external_cwd':str(cwd),'commands':commands,'identical_output_files':len(checks),'files':checks,'overwrite_rejected_exit_code':p.returncode,'existing_output_unchanged':True,'new_model_calls':json.loads((cwd/'rerun-model/results.json').read_bytes())['calls'],'temporary_directory_retained':True,'cleanup_attempted':False}
(D/'external-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ['passed','identical_output_files','overwrite_rejected_exit_code','new_model_calls']}))
