from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,tempfile,subprocess,sys,time,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/146-mode-boundaries';PY=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
historical_dirs={'data-v1','data-check-v1','model-check-v1','scoring-check-v1','train-full-v1','train-paused-v1','train-resumed-v1','generate-full-v1','generate-paused-v1','generate-resumed-v1','score-v1','recovery-check-v1'}
files=sorted(p for p in L.rglob('*') if p.is_file() and p.relative_to(L).parts[0] not in historical_dirs and p.suffix not in ['.pt','.tmp','.pyc'] and '__pycache__' not in p.parts)
for p in files:
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
rows=[{'name':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files];archive=D/'lab146-mode-boundaries-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p,row in zip(files,rows):
  info=zipfile.ZipInfo(row['name'],date_time=(2026,10,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None and z.namelist()==[r['name'] for r in rows]
put(D/'package-manifest-v2.json',{'archive':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':rows,'excluded':['tensor checkpoint .pt files','Python bytecode','temporary files','superseded v1 data and data-dependent run directories'],'historical_directories_excluded':sorted(historical_dirs),'scope':'Original source,rule data,actual frozen outputs,checks and complete design; no upstream code/weights/environment'})
root=Path(tempfile.mkdtemp(prefix='lab146-portable-v2-')).resolve();assert R.resolve() not in root.parents and root!=R.resolve()
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  path=PurePosixPath(name);target=(root/Path(*path.parts)).resolve();assert not path.is_absolute() and '..' not in path.parts and root in target.parents
 z.extractall(root)
for row in rows:assert sha(root/row['name'])==row['sha256']
report={'passed':False,'root':str(root),'source_archive_sha256':sha(archive),'member_count':len(rows),'commands':[],'same_byte_files':[],'cleanup_performed':False}
def persist():(D/'portability-check-v2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def run(label,args,stdlib=True,expected=0):
 command=[str(PY),*(['-S'] if stdlib else []),'-B','-X','utf8',*args];log=D/('portable-v2-'+label+'.log');start=time.perf_counter()
 with log.open('xb') as f:p=subprocess.run(command,cwd=root,stdout=f,stderr=subprocess.STDOUT)
 report['commands'].append({'label':label,'command':command,'cwd':str(root),'exit_code':p.returncode,'expected_exit_code':expected,'stdlib_site_disabled':stdlib,'elapsed_seconds':time.perf_counter()-start,'log':log.relative_to(R).as_posix()});persist();assert p.returncode==expected,(label,p.returncode);return log
run('data-check',['check-data.py','--data','data-v2','--out','portable-data-check'])
run('protocol',['check-protocol.py','--out','portable-protocol-check'])
run('reference',['check-reference.py','--out','portable-reference-check'])
run('scoring',['check-scoring.py','--data','data-v2','--out','portable-scoring-check'])
run('frozen-score',['evaluate.py','--data','data-v2','--samples','generate-full-v2/samples.json','--out','portable-score'])
run('estimate',['estimate.py','--out','portable-estimate'])
run('data-build',['build-data.py','--out','portable-data'])
comparisons=[('data-check-v2/results.json','portable-data-check/results.json'),('protocol-check-v1/results.json','portable-protocol-check/results.json'),('reference-check-v1/results.json','portable-reference-check/results.json'),('scoring-check-v2/results.json','portable-scoring-check/results.json'),('score-v2/results.json','portable-score/results.json'),('estimate-v1/estimates.json','portable-estimate/estimates.json')]+[('data-v2/'+p.name,'portable-data/'+p.name) for p in sorted((L/'data-v2').iterdir())]
for original,new in comparisons:assert (L/original).read_bytes()==(root/new).read_bytes();report['same_byte_files'].append({'original':original,'portable':new,'sha256':sha(root/new)})
before={p.name:sha(p) for p in (root/'portable-data').iterdir()};log=run('overwrite-refusal',['build-data.py','--out','portable-data'],expected=1);assert 'Output exists' in log.read_text(encoding='utf8') and before=={p.name:sha(p) for p in (root/'portable-data').iterdir()};report['overwrite_refusal_preserved_bytes']=True;persist()
run('train',['train.py','--data','data-v2','--out','portable-train','--updates','6','--batch','12','--validate-every','3','--validation-limit','12','--stop-after','2'],stdlib=False)
run('generate',['generate.py','--data','data-v2','--checkpoint','portable-train/checkpoint.pt','--out','portable-generated','--limit','1','--max-new','4','--prefill','fast-empty'],stdlib=False)
run('neural-score',['evaluate.py','--data','data-v2','--samples','portable-generated/samples.json','--out','portable-neural-score'])
# Payload identity, not Torch container byte identity, is the cross-directory contract.
sys.path.insert(0,str(L));import checkpoint
original=checkpoint.load(L/'train-paused-v2/checkpoint.pt','training146-v1');portable=checkpoint.load(root/'portable-train/checkpoint.pt','training146-v1');assert original['payload_sha256']==portable['payload_sha256'];assert (L/'train-paused-v2/metrics.jsonl').read_bytes()==(root/'portable-train/metrics.jsonl').read_bytes();report['same_byte_files'].append({'original':'train-paused-v2/metrics.jsonl','portable':'portable-train/metrics.jsonl','sha256':sha(root/'portable-train/metrics.jsonl')});report['training_payload_exact']=True;report['training_payload_sha256']=portable['payload_sha256']
report['actual_neural_runs']={'training':read(root/'portable-train/summary.json'),'generation':read(root/'portable-generated/summary.json'),'evaluation':read(root/'portable-neural-score/results.json')};report['passed']=True;persist();print({'passed':True,'package_members':len(rows),'zip_bytes':archive.stat().st_size,'outside_commands':len(report['commands']),'same_byte_files':len(report['same_byte_files']),'training_payload_exact':True,'root':str(root)})
