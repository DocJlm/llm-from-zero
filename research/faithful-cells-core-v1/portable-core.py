"""Freeze a core archive, unpack outside repo, and run its actual CLI commands."""
from pathlib import Path
import zipfile,hashlib,json,subprocess,tempfile,time,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells';python=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
members=[p for p in sorted(L.rglob('*')) if p.is_file() and '__pycache__' not in p.parts]
archive=D/'faithful-cells-core-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in members:
        rel=p.relative_to(L).as_posix();info=zipfile.ZipInfo(rel,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes(),compresslevel=9)
dest=Path(tempfile.mkdtemp(prefix='llm150-core-')).resolve();assert not dest.is_relative_to(R)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())=={p.relative_to(L).as_posix() for p in members}
    for name in z.namelist():assert (dest/name).resolve().is_relative_to(dest)
    z.extractall(dest)
for p in members:assert sha(p)==sha(dest/p.relative_to(L))
put(D/'package-core-v1.json',{'archive':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':len(members),'unpacked_outside_repo':str(dest),'all_unpacked_files_identical':True,'member_records':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in members]})
commands=[('data',['build-data.py','--out','data-new'],0),('data-check',['check-data.py','--data','data-new','--out','data-check-new'],0),('protocol',['check-protocol.py','--data','data-new','--out','protocol-new'],0),('model',['check-model.py','--out','model-new'],0),('targets',['check-targets.py','--data','data-new','--out','targets-new'],0),('estimates',['estimate.py','--out','estimates-new'],0),('overwrite-refusal',['build-data.py','--out','data-new'],1)]
results=[]
for label,args,code in commands:
    cmd=[str(python),'-B','-X','utf8',*args];started=time.time()
    with (D/('portable-'+label+'.log')).open('xb') as log:r=subprocess.run(cmd,cwd=dest,stdout=log,stderr=subprocess.STDOUT)
    state={'command':cmd,'cwd':str(dest),'exit_code':r.returncode,'expected_exit':code,'seconds':time.time()-started};put(D/('portable-'+label+'.status.json'),state);results.append(state)
    assert r.returncode==code,label
    print(label,code,flush=True)
same=[]
for p in sorted((L/'data-v1').rglob('*')):
    if p.is_file():
        q=dest/'data-new'/p.relative_to(L/'data-v1');assert sha(p)==sha(q),str(p);same.append(p.relative_to(L).as_posix())
for old,new in [('data-check-v2','data-check-new'),('protocol-v1','protocol-new'),('model-v1','model-new'),('targets-v1','targets-new'),('estimates-v1','estimates-new')]:
    assert sha(L/old/'result.json')==sha(dest/new/'result.json'),old;same.append(old+'/result.json')
put(D/'portable-verification-v1.json',{'passed':True,'archive_sha256':sha(archive),'members':len(members),'commands':results,'byte_identical_files':len(same),'identical_groups':['entire generated data incl PNG/manifest/visuals','data-check','protocol','model','targets','estimates'],'output_refusal_observed':True,'extra_model_accounting':json.loads((dest/'model-new/result.json').read_bytes())['accounting'],'extra_targets_accounting':json.loads((dest/'targets-new/result.json').read_bytes())['accounting'],'directory':str(dest),'no_import_from_original_repo':True,'scope':'Core portability only; not full training/generation/quality workflow'})
print({'passed':True,'members':len(members),'byte_identical_files':len(same),'commands':len(commands)},flush=True)
