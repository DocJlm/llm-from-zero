from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,tempfile,subprocess,sys,time,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/147-state-budget';PY=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
files=sorted(p for p in L.rglob('*') if p.is_file() and p.suffix not in ['.pt','.tmp','.pyc'] and '__pycache__' not in p.parts)
for p in files:
 assert p.suffix in ['.py','.json','.jsonl','.md','.txt','.log'] or p.name=='.gitignore',p
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
rows=[{'name':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
embedded={'kind':'lab147-reproducible-CPU-experiment-v2','current_data':'data-v2','current_runtime_source':read(D/'runtime-source-v2.json')['source_sha256'],'runtime':read(D/'runtime-source-v2.json')['runtime'],'source_files':rows,'checkpoints':'Local .pt excluded; rebuild with exact saved plan. Tensor payload identity, not container SHA, is the comparison.','full_training_RL_GPU':'Complete extension designs; no claim these were executed.'}
raw=(json.dumps(embedded,ensure_ascii=False,indent=2)+'\n').encode();all_rows=rows+[{'name':'PACKAGE-MANIFEST.json','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}];archive=D/'lab147-state-budget-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:z.write(p,p.relative_to(L).as_posix())
 z.writestr('PACKAGE-MANIFEST.json',raw)
put(D/'package-manifest.json',{'members':all_rows,'lab_files':len(rows),'member_count':len(all_rows),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'upstream_dependencies_weights_included':False,'source_timing_files_retained':True})
root=Path(tempfile.mkdtemp(prefix='lab147-portable-')).resolve();assert R.resolve() not in root.parents and root!=R.resolve()
with zipfile.ZipFile(archive) as z:
 for name in z.namelist():
  p=PurePosixPath(name);target=(root/Path(*p.parts)).resolve();assert not p.is_absolute() and '..' not in p.parts and root in target.parents
 z.extractall(root)
for row in all_rows:assert sha(root/row['name'])==row['sha256']
report={'passed':False,'root':str(root),'source_archive_sha256':sha(archive),'member_count':len(all_rows),'commands':[],'same_byte_files':[],'cleanup_performed':False}
def persist():(D/'portability-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def run(label,args,stdlib=True,expected=0):
 command=[str(PY),*(['-S'] if stdlib else []),'-B','-X','utf8',*args];log=D/('portable-'+label+'.log');start=time.perf_counter()
 with log.open('xb') as f:p=subprocess.run(command,cwd=root,stdout=f,stderr=subprocess.STDOUT)
 report['commands'].append({'label':label,'command':command,'cwd':str(root),'exit_code':p.returncode,'expected_exit_code':expected,'stdlib_site_disabled':stdlib,'elapsed_seconds':time.perf_counter()-start,'log':log.relative_to(R).as_posix()});persist();assert p.returncode==expected,(label,p.returncode);return log
run('data-check',['check-data.py','--data','data-v2','--out','portable-data-check'])
run('protocol',['check-protocol.py','--out','portable-protocol'])
run('scoring',['check-scoring.py','--data','data-v2','--out','portable-scoring'])
run('frozen-score',['evaluate.py','--data','data-v2','--samples','generate-full-v2/samples.json','--out','portable-frozen-score'])
run('frozen-split-score',['evaluate.py','--data','data-v2','--samples','generate-split-v2/samples.json','--out','portable-split-score'])
run('estimate',['estimate.py','--out','portable-estimate'])
run('data-build',['build-data.py','--out','portable-data'])
comparisons=[('data-check-v3/results.json','portable-data-check/results.json'),('protocol-check-v2/results.json','portable-protocol/results.json'),('scoring-check-v2/results.json','portable-scoring/results.json'),('score-v2/results.json','portable-frozen-score/results.json'),('score-split-v2/results.json','portable-split-score/results.json'),('estimate-v1/estimates.json','portable-estimate/estimates.json')]+[('data-v2/'+p.name,'portable-data/'+p.name) for p in sorted((L/'data-v2').iterdir())]
for original,new in comparisons:assert (L/original).read_bytes()==(root/new).read_bytes(),(original,new);report['same_byte_files'].append({'original':original,'portable':new,'sha256':sha(root/new)})
before={p.name:sha(p) for p in (root/'portable-data').iterdir()};log=run('overwrite-refusal',['build-data.py','--out','portable-data'],expected=1);assert 'Output exists' in log.read_text(encoding='utf8') and before=={p.name:sha(p) for p in (root/'portable-data').iterdir()};report['overwrite_refusal_preserved_bytes']=True;persist()
run('train',['train.py','--data','data-v2','--out','portable-train','--updates','6','--batch-questions','2','--validate-every','3','--validation-questions','2','--stop-after','2'],stdlib=False)
run('generate',['generate.py','--data','data-v2','--checkpoint','portable-train/checkpoint.pt','--out','portable-generated','--limit','1','--max-new','4','--short-max','4'],stdlib=False)
run('neural-score',['evaluate.py','--data','data-v2','--samples','portable-generated/samples.json','--out','portable-neural-score'])
sys.path.insert(0,str(L));import checkpoint
original=checkpoint.load(L/'train-paused-v2/checkpoint.pt','training147-v1');portable=checkpoint.load(root/'portable-train/checkpoint.pt','training147-v1');assert original['payload_sha256']==portable['payload_sha256'];assert (L/'train-paused-v2/metrics.jsonl').read_bytes()==(root/'portable-train/metrics.jsonl').read_bytes();report['training_payload_exact']=True;report['training_payload_sha256']=portable['payload_sha256'];report['same_byte_files'].append({'original':'train-paused-v2/metrics.jsonl','portable':'portable-train/metrics.jsonl','sha256':sha(root/'portable-train/metrics.jsonl')})
a=read(L/'generate-portable-reference-v2/samples.json');b=read(root/'portable-generated/samples.json');assert a['training_checkpoint_sha256']==sha(L/'train-paused-v2/checkpoint.pt') and b['training_checkpoint_sha256']==sha(root/'portable-train/checkpoint.pt');aa={k:v for k,v in a.items() if k!='training_checkpoint_sha256'};bb={k:v for k,v in b.items() if k!='training_checkpoint_sha256'};assert aa==bb;report['generated_content_exact_except_actual_container_sha']=True;report['generation_rows_same_bytes']=json.dumps(a['rows'],sort_keys=True)==json.dumps(b['rows'],sort_keys=True)
report['neural_runs']={'training':read(root/'portable-train/summary.json'),'generation':read(root/'portable-generated/summary.json'),'scoring':read(root/'portable-neural-score/results.json')};report['passed']=True;persist();print({'passed':True,'members':len(all_rows),'zip_bytes':archive.stat().st_size,'outside_commands':len(report['commands']),'same_byte_files':len(report['same_byte_files']),'training_payload_exact':True,'generated_content_exact':True,'root':str(root)})
