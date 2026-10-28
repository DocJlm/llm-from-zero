from pathlib import Path,PurePosixPath
import ast,datetime,hashlib,json,os,subprocess,sys,time,zipfile
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/162-revision-ledger';P=D/'package-v1';P.mkdir(exist_ok=False)
def rec(p,name=None):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return {'path':name or p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest()}
files=sorted(p for p in L.rglob('*') if p.is_file());assert len(files)==20
allowed={'argparse','ast','collections','copy','hashlib','json','pathlib','random','sys','tempfile','unittest','common','corpus','rules','oracle','metrics','run','verify_saved'}
for p in L.glob('*.py'):
 tree=ast.parse(p.read_text('utf8'))
 for n in ast.walk(tree):
  if isinstance(n,ast.Import):assert all(x.name.split('.')[0] in allowed for x in n.names)
  elif isinstance(n,ast.ImportFrom):assert (n.module or '').split('.')[0] in allowed
members=[rec(p,p.relative_to(L).as_posix()) for p in files]
package_manifest=json.dumps({'version':'revision-ledger-v1','files':members,'scope':'Original standard-library A package; B/C/D training is design only'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
archive=P/'revision-ledger-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:
  info=zipfile.ZipInfo('revision-ledger-v1/'+p.relative_to(L).as_posix(),date_time=(2026,10,29,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
  with z.open(info,'w') as out,p.open('rb') as src:
   for b in iter(lambda:src.read(1024*1024),b''):out.write(b)
 info=zipfile.ZipInfo('revision-ledger-v1/package-manifest.json',date_time=(2026,10,29,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,package_manifest)
isolation=(R/'.references/revision-ledger-cpu-v1/package-isolation-v1').resolve()
assert isolation.is_relative_to((R/'.references/revision-ledger-cpu-v1').resolve());isolation.mkdir(parents=True,exist_ok=False)
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==21 and len(set(z.namelist()))==21
 expected={'revision-ledger-v1/'+x['path'] for x in members}|{'revision-ledger-v1/package-manifest.json'};assert set(z.namelist())==expected
 for name in z.namelist():assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts
 for row in members:
  h=hashlib.sha256();size=0
  with z.open('revision-ledger-v1/'+row['path']) as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b);size+=len(b)
  assert size==row['bytes'] and h.hexdigest()==row['sha256']
 assert z.read('revision-ledger-v1/package-manifest.json')==package_manifest
 z.extractall(isolation)
dest=isolation/'revision-ledger-v1';env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1'
commands=[['test_contracts.py'],['run.py','--output','isolated-run'],['verify_saved.py','isolated-run']];runs=[]
for i,args in enumerate(commands,1):
 start=time.monotonic();cmd=[sys.executable,'-B','-X','utf8',*args]
 with (D/f'package-command-{i}.stdout.txt').open('xb') as out,(D/f'package-command-{i}.stderr.txt').open('xb') as err:
  result=subprocess.run(cmd,cwd=dest,env=env,stdout=out,stderr=err)
 runs.append({'command':cmd,'cwd':str(dest),'exit_code':result.returncode,'wall_seconds':time.monotonic()-start})
 print(json.dumps(runs[-1]),flush=True)
 if result.returncode:raise RuntimeError(f'Isolated command {i} failed')
compared=[]
for original in sorted((L/'reference-run').iterdir()):
 candidate=dest/'isolated-run'/original.name;assert rec(original,'x')==rec(candidate,'x');compared.append(original.name)
isolated_result=json.loads((D/'package-command-3.stdout.txt').read_text('utf8'));assert isolated_result['passed'] and isolated_result['frozen_identity_checked']
out={'passed':True,'zip':rec(archive),'zip_members':21,'lab_files':20,'archive_contents_byte_verified':True,'isolated_directory':str(dest),'isolated_commands':runs,'all_six_artifacts_byte_equal':compared,'independent_verification':isolated_result,'ordinary_stdlib_and_local_imports_only':True,'training_steps':0,'model_forwards':0,'ignored_isolation_copy_retained':True}
with (D/'package-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False))
