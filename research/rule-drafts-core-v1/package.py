from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,tempfile,subprocess,sys,time,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts';PY=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
files=sorted(p for p in L.rglob('*') if p.is_file() and not any(x in p.relative_to(L).parts for x in ['model-v1','model-v2','model-v3','data-v1','data-check-v1','protocol-v1','runtime-source-v3.json']))
assert all(p.suffix in ['.py','.json','.jsonl','.md'] for p in files)
for p in files:
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
rows=[{'name':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files];archive=D/'lab148-rule-drafts-core-v4.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:
  info=zipfile.ZipInfo(p.relative_to(L).as_posix(),date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,p.read_bytes(),compresslevel=9)
put(D/'package-manifest-v4.json',{'kind':'core_only_not_complete_Lab148','current_data':'data-v2','current_model_check':'model-v4','current_targets_check':'targets-v3','members':rows,'member_count':len(rows),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'excluded_history':['model-v1','model-v2','model-v3','data-v1','data-check-v1','protocol-v1','runtime-source-v3.json'],'upstream_dependencies_or_weights_included':False})
root=Path(tempfile.mkdtemp(prefix='lab148-core-portable-')).resolve();assert R.resolve()!=root and R.resolve() not in root.parents
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  p=PurePosixPath(name);target=(root/Path(*p.parts)).resolve();assert not p.is_absolute() and '..' not in p.parts and root in target.parents
 z.extractall(root)
for row in rows:assert sha(root/row['name'])==row['sha256']
report={'passed':False,'root':str(root),'source_archive_sha256':sha(archive),'member_count':len(rows),'commands':[],'same_byte_files':[],'cleanup_performed':False,'scope':'Core only; full training/generation/recovery/scoring pending'}
def persist():(D/'portability-check-v4.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def run(label,args,stdlib=True,expected=0):
 command=[str(PY),*(['-S'] if stdlib else []),'-B','-X','utf8',*args];log=D/('portable-v4-'+label+'.log');start=time.perf_counter()
 with log.open('xb') as f:p=subprocess.run(command,cwd=root,stdout=f,stderr=subprocess.STDOUT)
 report['commands'].append({'label':label,'command':command,'cwd':str(root),'exit_code':p.returncode,'expected_exit_code':expected,'stdlib_site_disabled':stdlib,'elapsed_seconds':time.perf_counter()-start,'log':log.relative_to(R).as_posix()});persist();assert p.returncode==expected,(label,p.returncode);return log
run('data-build',['build-data.py','--out','portable-data']);run('data-check',['check-data.py','--data','portable-data','--out','portable-data-check']);run('protocol',['check-protocol.py','--data','portable-data','--out','portable-protocol']);run('model',['check-model.py','--data','portable-data','--out','portable-model'],stdlib=False);run('targets',['check-targets.py','--out','portable-targets'],stdlib=False);run('estimates',['estimate.py','--out','portable-estimates'])
comparisons=[('data-check-v2/results.json','portable-data-check/results.json'),('protocol-v2/results.json','portable-protocol/results.json'),('model-v4/results.json','portable-model/results.json'),('targets-v3/results.json','portable-targets/results.json'),('estimates-v3/estimates.json','portable-estimates/estimates.json')]+[('data-v2/'+p.name,'portable-data/'+p.name) for p in sorted((L/'data-v2').iterdir())]
for original,new in comparisons:
 assert (L/original).read_bytes()==(root/new).read_bytes(),(original,new);report['same_byte_files'].append({'original':original,'portable':new,'sha256':sha(root/new)})
before={p.name:sha(p) for p in (root/'portable-data').iterdir()};log=run('overwrite-refusal',['build-data.py','--out','portable-data'],expected=1);assert 'Output exists' in log.read_text(encoding='utf8') and before=={p.name:sha(p) for p in (root/'portable-data').iterdir()};report['overwrite_refusal_preserved_bytes']=True
report['neural_counts']={name:read(root/('portable-'+name)/'results.json') for name in ['model','targets']};report['passed']=True;persist();print({'passed':True,'members':len(rows),'zip_bytes':archive.stat().st_size,'outside_commands':len(report['commands']),'same_byte_files':len(report['same_byte_files']),'root':str(root),'complete_lab':False})
