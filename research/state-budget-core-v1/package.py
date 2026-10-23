from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,tempfile,subprocess,sys,time,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';PY=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
files=sorted(p for p in L.rglob('*') if p.is_file());assert all(p.suffix in ['.py','.json','.jsonl','.md','.txt'] for p in files)
for p in files:
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
rows=[{'name':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files];archive=D/'lab147-state-budget-core-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:z.write(p,p.relative_to(L).as_posix())
put(D/'package-manifest-v2.json',{'kind':'core_only_not_complete_lab147','current_data':'data-v2','members':rows,'member_count':len(rows),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'upstream_dependencies_weights_included':False})
root=Path(tempfile.mkdtemp(prefix='lab147-core-portable-')).resolve();assert R.resolve() not in root.parents and root!=R.resolve()
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  p=PurePosixPath(name);target=(root/Path(*p.parts)).resolve();assert not p.is_absolute() and '..' not in p.parts and root in target.parents
 z.extractall(root)
for row in rows:assert sha(root/row['name'])==row['sha256']
report={'passed':False,'root':str(root),'scope':'core-only package; training/generation/recovery not yet implemented','source_archive_sha256':sha(archive),'member_count':len(rows),'commands':[],'same_byte_files':[],'cleanup_performed':False}
def persist():(D/'portability-check-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def run(label,args,stdlib=True,expected=0):
 command=[str(PY),*(['-S'] if stdlib else []),'-B','-X','utf8',*args];log=D/('portable-v2-'+label+'.log');start=time.perf_counter()
 with log.open('xb') as f:p=subprocess.run(command,cwd=root,stdout=f,stderr=subprocess.STDOUT)
 report['commands'].append({'label':label,'command':command,'cwd':str(root),'exit_code':p.returncode,'expected_exit_code':expected,'stdlib_site_disabled':stdlib,'elapsed_seconds':time.perf_counter()-start,'log':log.relative_to(R).as_posix()});persist();assert p.returncode==expected,(label,p.returncode);return log
run('data-build',['build-data.py','--out','portable-data'])
run('data-check',['check-data.py','--data','portable-data','--out','portable-data-check'])
run('protocol',['check-protocol.py','--out','portable-protocol'])
# Neither state/reference numerical implementation nor their checks changed.
# Reuse their already successful outside-worktree execution with byte evidence.
old={x['name']:x for x in read(D/'package-manifest.json')['members']};reused=['state_core.py','state_block.py','reference.py','check-state.py','check-reference.py']
for name in reused:assert sha(L/name)==old[name]['sha256']
assert read(D/'portability-check.json')['passed'];report['unchanged_reference_state_source_hashes_reused']={name:old[name]['sha256'] for name in reused};report['reference_state_execution_evidence']='portability-check.json';persist()
run('model',['check-model.py','--data','portable-data','--out','portable-model'],stdlib=False)
comparisons=[('data-check-v3/results.json','portable-data-check/results.json'),('protocol-check-v2/results.json','portable-protocol/results.json'),('model-check-v2/results.json','portable-model/results.json')]+[('data-v2/'+p.name,'portable-data/'+p.name) for p in sorted((L/'data-v2').iterdir())]
for original,new in comparisons:assert (L/original).read_bytes()==(root/new).read_bytes(),(original,new);report['same_byte_files'].append({'original':original,'portable':new,'sha256':sha(root/new)})
before={p.name:sha(p) for p in (root/'portable-data').iterdir()};log=run('overwrite-refusal',['build-data.py','--out','portable-data'],expected=1);assert 'Output exists' in log.read_text(encoding='utf8') and before=={p.name:sha(p) for p in (root/'portable-data').iterdir()};report['overwrite_refusal_preserved_bytes']=True
report['neural_counts']={name:read(root/('portable-'+name)/'results.json') for name in ['model']};report['passed']=True;persist();print({'passed':True,'members':len(rows),'zip_bytes':archive.stat().st_size,'outside_commands':len(report['commands']),'same_byte_files':len(report['same_byte_files']),'root':str(root),'complete_lab':False})
