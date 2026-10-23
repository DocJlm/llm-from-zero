from pathlib import Path,PurePosixPath
import json,hashlib,zipfile,tempfile,subprocess,sys,time,ast
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/148-rule-drafts';PY=Path(sys.executable).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
excluded={'model-v1','model-v2','model-v3','data-v1','data-check-v1','protocol-v1','runtime-source-v3.json','runtime-source-v4.json','isolation-v1'}
files=sorted(p for p in L.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(L).parts) and p.suffix not in ['.pt','.tmp','.pyc'] and '__pycache__' not in p.parts)
for p in files:
 assert p.suffix in ['.py','.json','.jsonl','.md','.log'],p
 if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'))
rows=[{'name':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
embedded={'kind':'lab148-reproducible-CPU-workflow-v1','current_data':'data-v2','runtime':read(L/'runtime-source-v5.json'),'source_files':rows,'excluded_history':sorted(excluded),'checkpoints':'Local .pt excluded; rebuild with exact saved plan. Compare tensor payload identity, not container SHA.','learning_and_GPU':'Complete extension designs; no claim these were executed.'}
raw=(json.dumps(embedded,ensure_ascii=False,indent=2)+'\n').encode();all_rows=rows+[{'name':'PACKAGE-MANIFEST.json','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}];archive=D/'lab148-rule-drafts-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in [(p.relative_to(L).as_posix(),p.read_bytes()) for p in files]+[('PACKAGE-MANIFEST.json',raw)]:
  info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,data,compresslevel=9)
put(D/'package-manifest.json',{'members':all_rows,'member_count':len(all_rows),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'upstream_dependencies_weights_included':False,'source_timing_files_retained':True})
root=Path(tempfile.mkdtemp(prefix='lab148-portable-')).resolve();assert R.resolve()!=root and R.resolve() not in root.parents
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
run('data-build',['build-data.py','--out','portable-data']);run('data-check',['check-data.py','--data','portable-data','--out','portable-data-check']);run('protocol',['check-protocol.py','--data','portable-data','--out','portable-protocol']);run('scoring-controls',['check-scoring.py','--data','portable-data','--out','portable-scoring-controls'])
for k in ['base','single','double']:run('frozen-'+k,['evaluate.py','--data','portable-data','--samples',f'generate-greedy-{k}-v1/samples.json','--out','portable-score-'+k,'--limit','6'])
run('estimate',['estimate.py','--out','portable-estimates'])
comparisons=[('data-check-v2/results.json','portable-data-check/results.json'),('protocol-v2/results.json','portable-protocol/results.json'),('scoring-controls-v1/results.json','portable-scoring-controls/results.json'),('estimates-v3/estimates.json','portable-estimates/estimates.json')]+[(f'score-greedy-{k}-v1/scores.json',f'portable-score-{k}/scores.json') for k in ['base','single','double']]+[('data-v2/'+p.name,'portable-data/'+p.name) for p in sorted((L/'data-v2').iterdir())]
def same(original,new):
 assert (L/original).read_bytes()==(root/new).read_bytes(),(original,new);report['same_byte_files'].append({'original':original,'portable':new,'sha256':sha(root/new)})
for original,new in comparisons:same(original,new)
before={p.name:sha(p) for p in (root/'portable-data').iterdir()};log=run('overwrite-refusal',['build-data.py','--out','portable-data'],expected=1);assert 'Output exists' in log.read_text(encoding='utf8') and before=={p.name:sha(p) for p in (root/'portable-data').iterdir()};report['overwrite_refusal_preserved_bytes']=True
train=['train.py','--data','portable-data','--updates','6','--batch-questions','2','--validate-every','3','--validation-questions','2']
run('train-paused',train+['--out','portable-train-paused','--stop-after','2'],False);run('train-resumed',train+['--out','portable-train-resumed','--resume','portable-train-paused/checkpoint.pt'],False)
gen=['generate.py','--data','portable-data','--checkpoint','portable-train-resumed/checkpoint.pt','--limit','1','--max-new','8','--depth','2','--temperature','0.9']
run('random-full',gen+['--out','portable-random-full'],False);run('random-paused',gen+['--out','portable-random-paused','--pause-on-pending-after','8'],False);run('random-resumed',gen+['--out','portable-random-resumed','--resume','portable-random-paused/generation.pt'],False);run('neural-score',['evaluate.py','--data','portable-data','--samples','portable-random-resumed/samples.json','--out','portable-neural-score','--limit','1'])
sys.path.insert(0,str(L));import checkpoint
for original,new,kind in [('train-paused-v1','portable-train-paused','training'),('train-full-v1','portable-train-resumed','training'),('generate-random-smoke-full-v1','portable-random-full','generation'),('generate-random-mid-pause-v1','portable-random-paused','generation'),('generate-random-mid-resume-v1','portable-random-resumed','generation')]:
 filename='checkpoint.pt' if kind=='training' else 'generation.pt';a=checkpoint.load(L/original/filename,kind+'148-v1');b=checkpoint.load(root/new/filename,kind+'148-v1');assert a['payload_sha256']==b['payload_sha256'];report.setdefault('equal_payloads',[]).append({'original':original,'portable':new,'payload_sha256':a['payload_sha256']})
for original,new in [('train-paused-v1/metrics.jsonl','portable-train-paused/metrics.jsonl'),('train-resumed-v1/metrics.jsonl','portable-train-resumed/metrics.jsonl'),('generate-random-smoke-full-v1/samples.json','portable-random-full/samples.json'),('generate-random-mid-pause-v1/samples.json','portable-random-paused/samples.json'),('generate-random-mid-resume-v1/samples.json','portable-random-resumed/samples.json')]:same(original,new)
report['neural_runs']={n:read(root/n/'summary.json') for n in ['portable-train-paused','portable-train-resumed','portable-random-full','portable-random-paused','portable-random-resumed']};report['neural_score']=read(root/'portable-neural-score/scores.json');report['local_tensors']=[{'absolute_path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(root.rglob('*.pt'))];report['passed']=True;persist();print({'passed':True,'members':len(all_rows),'zip_bytes':archive.stat().st_size,'outside_commands':len(report['commands']),'same_byte_files':len(report['same_byte_files']),'equal_payloads':len(report['equal_payloads']),'root':str(root)})
